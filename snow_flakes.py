"""Falling snowflakes that cost this process nothing: Windows moves them on the graphics card.

Drawing flakes with Qt over two monitors took 45 % of one core (``plans/CHRISTMAS-SNOW-PLAN.md``
1.6), nearly all of it pushing a full-monitor picture to the window every frame. Here nothing is
pushed. A layer is one empty window per monitor carrying a DirectComposition tree: a handful of
tiny pre-drawn flake pictures, shown many times over, each with its own animation - a curve handed
to Windows once. The compositor (``dwm.exe``) evaluates the curves while it puts the desktop
together anyway. After :meth:`FlakeLayer.show` returns, no Python runs and no timer exists.

Why single flakes and not a few big tiled sheets: a sheet has to be blended over the whole
monitor, several times over, on every frame, and everything on it sways as one. A hundred
flakes of a few pixels touch next to nothing, and each one drifts by itself.

What the compositor does is **not free**, and does not show in this process's own CPU: while
flakes fall it composes every frame at the monitor's refresh rate instead of resting. Measured
over two 2560x1440 monitors at 143 Hz (i9-13900H, integrated graphics), in % of one core on top
of a busy desktop's 13-15 %: ``dwm.exe`` +14 for "light" and +27 for "full"; one monitor "light"
+12. The graphics card's own load did not rise measurably. This process: 0.03-0.05 % with or
without flakes, an idle Qt loop. Moving flakes in groups cost no less. That is why
:meth:`FlakeLayer.hide` takes the whole tree down rather than only hiding the window, and why the
owner should hide the layer whenever it is not worth that: on battery, above all.

**Seamless.** A flake falls from just above the monitor to just below it and starts again at the
top, so the jump is never on screen; its sway is an endless sine. Both repeat for ever inside
Windows. The first pass starts part-way down, so the sky is already full when the layer fades in.

**Never in the way.** The window is click-through (``WS_EX_LAYERED | WS_EX_TRANSPARENT``, the pair
that lets clicks reach *other* programs), never activated, not in the taskbar or Alt-Tab, excluded
from screen captures, and not topmost: like the snow strips it sits at the top of the ordinary
windows, under Nib, the taskbar and menus. Clicking a window brings that window above it, so the
owner calls :meth:`FlakeLayer.raise_` when the front window changes. It is one pixel shorter than
the monitor, because a window that covers a monitor exactly is what other programs, and Windows,
take for a fullscreen app.

**Use** (one thread, the GUI thread; physical pixels)::

    if snow_flakes.available():
        layer = snow_flakes.FlakeLayer((left, top, right, bottom), scale, "light")
        layer.show()
    ...
    layer.raise_()   # the front window changed
    layer.check()    # every few seconds: rebuilds after a graphics driver restart
    layer.hide()     # fullscreen app, focus, guard, snooze, battery ...; show() brings it back
    layer.close()    # for good: monitor change, setting off, quitting

Nothing here raises. If any part fails - no graphics card, an old Windows, a driver that says no -
it is logged once, :func:`available` is False from then on, and nothing is shown.

DirectComposition and Direct3D are called through ``ctypes`` by vtable slot; there is no other
dependency, Qt included. The slots are the header's, with one catch: where a method is overloaded
(a value or an animation), the compiler lays the pair out in reverse, the animation first.
"""

from __future__ import annotations

import ctypes
import logging
import math
import random
import sys
import uuid

log = logging.getLogger(__name__)

Rect = tuple[int, int, int, int]

# --- the look -------------------------------------------------------------------------------------

LEVELS = ("light", "full")

#: Flakes in sight on a 1920x1080 monitor at 96 DPI. Other monitors get as many per area, counted
#: in 96-DPI pixels, so the snow is equally dense everywhere.
FLAKES = {"light": 35, "full": 100}
MAX_FLAKES = 400

#: The depths, far to near: size, fall speed (px/s), sway either way (px), strength, share of the
#: flakes. All at 96 DPI. Near flakes are bigger, faster, and few.
DEPTHS = (
    (2.0, 17.0, 5.0, 0.62, 0.34),
    (3.0, 25.0, 9.0, 0.74, 0.32),
    (4.0, 35.0, 13.0, 0.84, 0.22),
    (5.0, 46.0, 18.0, 0.92, 0.12),
)
SPEED_SPREAD = 0.18          # each flake's own speed, either way
SWAY_SECONDS = (6.0, 13.0)   # one sway, there and back

#: A flake is white with a thin cool rim, a little stronger at the lower right, where the piles
#: have their shade too. On a dark window the white shows, on a white page the rim.
CORE_RGB = (255, 255, 255)
RIM_RGB = (112, 138, 182)
RIM_ALPHA = 0.80
RIM_PX = 1.3
LIT_PX = 0.4                 # how far the white sits towards the light, up and left

FADE_IN_S = 1.5

#: How often a lost graphics device is rebuilt without success before the flakes give up.
MAX_REBUILDS = 3


def flake_picture(size: float, strength: float) -> tuple[int, bytes]:
    """One flake as ``(side, premultiplied BGRA bytes)``: a soft white dot ``size`` px across with
    a faint rim. The outermost pixels are empty, so it stays smooth between two pixel positions."""
    radius = size / 2.0
    reach = radius + RIM_PX
    side = 2 * math.ceil(reach) + 2
    mid = side / 2.0
    out = bytearray()
    for y in range(side):
        for x in range(side):
            d = math.hypot(x + 0.5 - mid, y + 0.5 - mid)
            lit = math.hypot(x + 0.5 - mid + LIT_PX, y + 0.5 - mid + LIT_PX)
            core = min(1.0, max(0.0, radius + 0.5 - lit)) * strength
            rim = min(1.0, max(0.0, (reach - d) / (RIM_PX + 0.5))) * RIM_ALPHA * strength
            under = rim * (1.0 - core)
            for c, r in zip(reversed(CORE_RGB), reversed(RIM_RGB)):
                out.append(round(c * core + r * under))
            out.append(round(255 * (core + under)))
    return side, bytes(out)


def flake_count(rect: Rect, scale: float, level: str) -> int:
    """How many flakes a monitor gets at ``level``."""
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    area = w * h / (scale * scale) / (1920.0 * 1080.0)
    return max(1, min(MAX_FLAKES, round(FLAKES[level] * area)))


def plan_flakes(rect: Rect, scale: float, level: str, rng: random.Random) -> list[tuple]:
    """Every flake's path, as ``(depth, x, start, seconds, sway, sway_hz, phase)`` in window px:
    its column, how far down its first fall starts (0-1), how long a whole fall takes, and its
    sine. Columns are dealt out evenly and then jittered: plain random leaves gaps and clumps."""
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    n = flake_count(rect, scale, level)
    columns = [(i + rng.random()) * w / n for i in range(n)]
    starts = [(i + rng.random()) / n for i in range(n)]
    rng.shuffle(columns)
    rng.shuffle(starts)
    out = []
    for i in range(n):
        at, depth, total = (i + 0.5) / n, len(DEPTHS) - 1, 0.0
        for k, d in enumerate(DEPTHS):
            total += d[4]
            if at < total:
                depth = k
                break
        _size, speed, sway, _strength, _share = DEPTHS[depth]
        speed *= scale * rng.uniform(1.0 - SPEED_SPREAD, 1.0 + SPEED_SPREAD)
        out.append((depth, columns[i], starts[i], h / speed, sway * scale * rng.uniform(0.6, 1.2),
                    1.0 / rng.uniform(*SWAY_SECONDS), rng.uniform(0.0, 360.0)))
    return out


# --- COM by hand ----------------------------------------------------------------------------------


class FlakeError(OSError):
    """A Windows call in here failed."""


_ON_WINDOWS = sys.platform == "win32"
_PROTOTYPES: dict[tuple, object] = {}


def _check(hr: int, what: str) -> None:
    if hr < 0:
        raise FlakeError(f"{what} failed: 0x{hr & 0xFFFFFFFF:08X}")


class _Com:
    """One COM reference, released exactly once, by ``with`` or :meth:`release`."""

    def __init__(self, ptr: ctypes.c_void_p, what: str) -> None:
        if not ptr.value:
            raise FlakeError(f"{what} gave no object")
        self._ptr = ptr.value
        self.what = what

    @property
    def ptr(self) -> int:
        if not self._ptr:
            raise FlakeError(f"{self.what} used after release")
        return self._ptr

    def raw(self, slot: int, restype, argtypes: tuple, *args):
        """Call the method in vtable ``slot``."""
        key = (restype, argtypes)
        proto = _PROTOTYPES.get(key)
        if proto is None:
            proto = _PROTOTYPES[key] = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
        table = ctypes.cast(self.ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        return proto(table[slot])(self.ptr, *args)

    def call(self, name: str, slot: int, argtypes: tuple = (), *args) -> None:
        """The same for a method that returns an HRESULT; a failure raises."""
        _check(self.raw(slot, ctypes.c_long, argtypes, *args), f"{self.what}.{name}")

    def make(self, name: str, slot: int, argtypes: tuple = (), *args) -> _Com:
        """The same for a method whose last argument hands back a new object."""
        out = ctypes.c_void_p()
        self.call(name, slot, (*argtypes, _PP), *args, ctypes.byref(out))
        return _Com(out, name.removeprefix("Create"))

    def query(self, iid: str, what: str) -> _Com:
        out = ctypes.c_void_p()
        self.call("QueryInterface", 0, (_P, _PP), _guid(iid), ctypes.byref(out))
        return _Com(out, what)

    def release(self) -> None:
        if self._ptr:
            try:
                self.raw(2, ctypes.c_ulong, ())
            finally:
                self._ptr = None

    def __enter__(self) -> _Com:
        return self

    def __exit__(self, *_exc) -> None:
        self.release()


_P = ctypes.c_void_p
_PP = ctypes.POINTER(ctypes.c_void_p)
_F = ctypes.c_float
_D = ctypes.c_double
_U = ctypes.c_uint
_I = ctypes.c_int

_IID_DXGI_DEVICE = "54ec77fa-1377-44e6-8c32-88fd5f44c84c"
_IID_TEXTURE_2D = "6f15aaf2-d208-4e89-9ab4-489535d34f9c"
_IID_DCOMP_DEVICE = "c37ea93a-e7aa-450d-b16f-9746cb0407f3"


def _guid(text: str):
    return ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Box(ctypes.Structure):
    _fields_ = [(n, _U) for n in ("left", "top", "front", "right", "bottom", "back")]


class _AdapterDesc(ctypes.Structure):
    _fields_ = [("Description", ctypes.c_wchar * 128), ("VendorId", _U), ("DeviceId", _U),
                ("SubSysId", _U), ("Revision", _U), ("DedicatedVideoMemory", ctypes.c_size_t),
                ("DedicatedSystemMemory", ctypes.c_size_t),
                ("SharedSystemMemory", ctypes.c_size_t), ("AdapterLuid", ctypes.c_longlong)]


class _WndClass(ctypes.Structure):
    _fields_ = [("cbSize", _U), ("style", _U), ("lpfnWndProc", _P), ("cbClsExtra", _I),
                ("cbWndExtra", _I), ("hInstance", _P), ("hIcon", _P), ("hCursor", _P),
                ("hbrBackground", _P), ("lpszMenuName", ctypes.c_wchar_p),
                ("lpszClassName", ctypes.c_wchar_p), ("hIconSm", _P)]


# Private DLL handles, so these prototypes cannot clash with the ones other modules set.
if _ON_WINDOWS:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    _kernel32.GetModuleHandleW.restype = _P
    _user32.RegisterClassExW.argtypes = [_P]
    _user32.RegisterClassExW.restype = ctypes.c_ushort
    _user32.CreateWindowExW.argtypes = [
        ctypes.c_ulong, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong, _I, _I, _I, _I,
        _P, _P, _P, _P]
    _user32.CreateWindowExW.restype = _P
    _user32.DestroyWindow.argtypes = [_P]
    _user32.IsWindow.argtypes = [_P]
    _user32.ShowWindow.argtypes = [_P, _I]
    _user32.SetLayeredWindowAttributes.argtypes = [_P, ctypes.c_ulong, ctypes.c_ubyte,
                                                   ctypes.c_ulong]
    _user32.SetWindowDisplayAffinity.argtypes = [_P, ctypes.c_ulong]
    _user32.SetWindowPos.argtypes = [_P, _P, _I, _I, _I, _I, _U]

_CLASS_NAME = "NibSnowFlakes"
_WS_POPUP = 0x80000000
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_LAYERED = 0x00080000
_WS_EX_NOREDIRECTIONBITMAP = 0x00200000    # no picture of its own: 0 bytes instead of w * h * 4
_WS_EX_NOACTIVATE = 0x08000000
_LWA_ALPHA = 0x2
_WDA_EXCLUDEFROMCAPTURE = 0x11
_SW_HIDE, _SW_SHOWNOACTIVATE = 0, 4
_SWP_RAISE = 0x0001 | 0x0002 | 0x0010 | 0x0200      # NOSIZE | NOMOVE | NOACTIVATE | NOOWNERZORDER
_HWND_TOPMOST, _HWND_NOTOPMOST = -1, -2
_PER_MONITOR_AWARE_V2 = -4
_ERROR_CLASS_ALREADY_EXISTS = 1410


def _win_error(what: str) -> FlakeError:
    return FlakeError(f"{what} failed: Windows error {ctypes.get_last_error()}")


def _create_window(rect: Rect) -> int:
    """The empty, hidden, click-through window for one monitor. Its window procedure is Windows'
    own default, so no message ever enters Python."""
    instance = _kernel32.GetModuleHandleW(None)
    cls = _WndClass(cbSize=ctypes.sizeof(_WndClass), hInstance=instance,
                    lpfnWndProc=ctypes.cast(_user32.DefWindowProcW, _P),
                    lpszClassName=_CLASS_NAME)
    if (not _user32.RegisterClassExW(ctypes.byref(cls))
            and ctypes.get_last_error() != _ERROR_CLASS_ALREADY_EXISTS):
        raise _win_error("RegisterClassEx")
    # In physical pixels whatever the thread's setting, so a monitor at another DPI is covered
    # exactly. Missing before Windows 10 1607, where the thread's own setting has to do.
    set_context = getattr(_user32, "SetThreadDpiAwarenessContext", None)
    before = None
    if set_context is not None:
        set_context.argtypes, set_context.restype = [_P], _P
        before = set_context(_PER_MONITOR_AWARE_V2)
    try:
        left, top, right, bottom = rect
        hwnd = _user32.CreateWindowExW(
            _WS_EX_NOREDIRECTIONBITMAP | _WS_EX_LAYERED | _WS_EX_TRANSPARENT | _WS_EX_TOOLWINDOW
            | _WS_EX_NOACTIVATE,
            _CLASS_NAME, "", _WS_POPUP, left, top, right - left, bottom - top - 1,
            None, None, instance, None)
        if not hwnd:
            raise _win_error("CreateWindowEx")
    finally:
        if before:
            set_context(before)
    try:
        if not _user32.SetLayeredWindowAttributes(hwnd, 0, 255, _LWA_ALPHA):
            raise _win_error("SetLayeredWindowAttributes")
        if not _user32.SetWindowDisplayAffinity(hwnd, _WDA_EXCLUDEFROMCAPTURE):
            # Before Windows 10 2004. Flakes in a screenshot are no reason to have none.
            log.debug("the flake window cannot be left out of captures")
    except Exception:
        _user32.DestroyWindow(hwnd)
        raise
    return hwnd


# --- the device and the tree ----------------------------------------------------------------------


class _Device:
    """The graphics device, the DirectComposition device on top of it, and the flake pictures.
    Shared by every layer and dropped with the last one that shows: a driver holds many MB."""

    def __init__(self) -> None:
        self._owned: list[_Com] = []
        self._pictures: dict[tuple[float, float], tuple[int, _Com]] = {}
        try:
            self._open()
        except Exception:
            self.close()
            raise

    def _keep(self, obj: _Com) -> _Com:
        self._owned.append(obj)
        return obj

    def _open(self) -> None:
        d3d11 = ctypes.WinDLL("d3d11")
        dcomp = ctypes.WinDLL("dcomp")
        create = d3d11.D3D11CreateDevice
        create.argtypes = [_P, _I, _P, _U, _P, _U, _U, _PP, _P, _PP]
        create.restype = ctypes.c_long
        device, context = ctypes.c_void_p(), ctypes.c_void_p()
        # Hardware only (1): a software device would mean Windows composes on the CPU, and then
        # flakes are exactly as expensive as this module exists to avoid. 0x20: BGRA pictures.
        _check(create(None, 1, None, 0x20, None, 0, 7, ctypes.byref(device), None,
                      ctypes.byref(context)), "D3D11CreateDevice")
        d3d = self._keep(_Com(device, "D3D11Device"))
        self._context = self._keep(_Com(context, "D3D11DeviceContext"))
        with d3d.query(_IID_DXGI_DEVICE, "DXGIDevice") as dxgi:
            with dxgi.make("GetAdapter", 7) as adapter:
                desc = _AdapterDesc()
                adapter.call("GetDesc", 8, (_P,), ctypes.byref(desc))
                self.adapter = desc.Description
                if (desc.VendorId, desc.DeviceId) == (0x1414, 0x8C):
                    raise FlakeError("only Microsoft's software renderer is there")
            make = dcomp.DCompositionCreateDevice
            make.argtypes, make.restype = [_P, _P, _PP], ctypes.c_long
            out = ctypes.c_void_p()
            _check(make(dxgi.ptr, _guid(_IID_DCOMP_DEVICE), ctypes.byref(out)),
                   "DCompositionCreateDevice")
            self.dcomp = self._keep(_Com(out, "DCompositionDevice"))

    def picture(self, size: float, strength: float) -> tuple[int, _Com]:
        """The surface holding one kind of flake, and its side in px. Drawn once."""
        key = (size, strength)
        if key not in self._pictures:
            side, data = flake_picture(size, strength)
            # 87: B8G8R8A8; 1: premultiplied alpha.
            surface = self.dcomp.make("CreateSurface", 8, (_U, _U, _I, _I), side, side, 87, 1)
            try:
                self._draw(surface, side, data)
            except Exception:
                surface.release()
                raise
            self._pictures[key] = (side, surface)
        return self._pictures[key]

    def _draw(self, surface: _Com, side: int, data: bytes) -> None:
        texture, at = ctypes.c_void_p(), _Point()
        surface.call("BeginDraw", 3, (_P, _P, _PP, _P), None, _guid(_IID_TEXTURE_2D),
                     ctypes.byref(texture), ctypes.byref(at))
        try:
            with _Com(texture, "Texture2D") as target:
                # The surface is a corner of a larger texture that Windows shares out.
                box = _Box(at.x, at.y, 0, at.x + side, at.y + side, 1)
                self._context.raw(48, None, (_P, _U, _P, ctypes.c_char_p, _U, _U),
                                  target.ptr, 0, ctypes.byref(box), data, side * 4, 0)
        finally:
            surface.call("EndDraw", 4)

    def alive(self) -> bool:
        """False once the driver has restarted, the card is gone or the compositor was restarted."""
        valid = ctypes.c_int()
        try:
            self.dcomp.call("CheckDeviceState", 26, (_P,), ctypes.byref(valid))
        except FlakeError:
            return False
        return bool(valid.value)

    def commit(self) -> None:
        self.dcomp.call("Commit", 3)

    def close(self) -> None:
        """Release everything, newest first. The pictures go in a commit of their own: Windows
        lets go of a surface only when it is told of the change, and a surface it still holds
        keeps the whole device with it (measured: 20 MB left behind each time without this)."""
        pictures = [surface for _side, surface in self._pictures.values()]
        self._pictures.clear()
        for surface in pictures:
            surface.release()
        if pictures:
            try:
                self.commit()
            except FlakeError as exc:
                log.debug("the last commit of a lost device: %s", exc)
        while self._owned:
            self._owned.pop().release()


def _animation(dcomp: _Com) -> _Com:
    return dcomp.make("CreateAnimation", 25)


def _cubic(anim: _Com, at: float, start: float, per_second: float) -> None:
    anim.call("AddCubic", 5, (_D, _F, _F, _F, _F), at, start, per_second, 0.0, 0.0)


def _set_moving(target: _Com, name: str, slot: int, anim: _Com) -> None:
    target.call(name, slot, (_P,), anim.ptr)


def _build_tree(device: _Device, rect: Rect, scale: float, level: str,
                rng: random.Random) -> _Com:
    """The root visual with every flake under it, animated. Windows keeps its own references to
    the parts, so ours are let go at once."""
    dcomp = device.dcomp
    root = dcomp.make("CreateVisual", 7)
    try:
        # 1: linear. The default snaps to whole pixels, and a slow flake then visibly jerks.
        root.call("SetBitmapInterpolationMode", 11, (_I,), 1)
        height = float(rect[3] - rect[1])
        # One fade, shared by all the flakes. On the flakes and not on the root, where Windows
        # would need a monitor-sized picture in between for as long as the layer lives.
        with dcomp.make("CreateEffectGroup", 23) as fade:
            with _animation(dcomp) as anim:
                _cubic(anim, 0.0, 0.0, 1.0 / FADE_IN_S)
                anim.call("End", 8, (_D, _F), FADE_IN_S, 1.0)
                _set_moving(fade, "SetOpacity", 3, anim)
            for depth, x, start, seconds, sway, hz, phase in plan_flakes(rect, scale, level, rng):
                size, _speed, _sway, strength, _share = DEPTHS[depth]
                side, surface = device.picture(size * scale, strength)
                with dcomp.make("CreateVisual", 7) as flake:
                    flake.call("SetContent", 15, (_P,), surface.ptr)
                    flake.call("SetEffect", 10, (_P,), fade.ptr)
                    with _animation(dcomp) as anim:
                        anim.call("AddSinusoidal", 6, (_D, _F, _F, _F, _F),
                                  0.0, x - side / 2.0, sway, hz, phase)
                        _set_moving(flake, "SetOffsetX", 3, anim)
                    with _animation(dcomp) as anim:
                        # The rest of the fall it is in the middle of, then whole falls for ever.
                        above, way = -float(side), height + side
                        rest = seconds * (1.0 - start)
                        _cubic(anim, 0.0, above + way * start, way / seconds)
                        _cubic(anim, rest, above, way / seconds)
                        anim.call("AddRepeat", 7, (_D, _D), rest + seconds, seconds)
                        _set_moving(flake, "SetOffsetY", 5, anim)
                    root.call("AddVisual", 16, (_P, _I, _P), flake.ptr, 0, None)
    except Exception:
        root.release()
        raise
    return root


# --- the shared state -----------------------------------------------------------------------------

_works: bool | None = None         # None until tried
_device: _Device | None = None
_showing: set[FlakeLayer] = set()


def _give_up(why: str) -> None:
    """No flakes for the rest of this run, said once."""
    global _works
    if _works is not False:
        log.warning("falling flakes are not available: %s", why)
    _works = False


def available() -> bool:
    """Whether flakes can be shown here. The first call finds out by building a device and a
    flake and letting go of them again; later calls only look the answer up."""
    global _works
    if _works is None:
        if not _ON_WINDOWS:
            _give_up("this is not Windows")
            return False
        probe = None
        try:
            probe = _Device()
            probe.picture(DEPTHS[0][0], DEPTHS[0][3])
            _works = True
        except Exception as exc:
            _give_up(str(exc))
        finally:
            if probe is not None:
                probe.close()
    return _works


def _shared_device() -> _Device:
    global _device
    if _device is not None and not _device.alive():
        _drop_device()
    if _device is None:
        _device = _Device()
    return _device


def _drop_device() -> None:
    global _device
    device, _device = _device, None
    if device is not None:
        device.close()


class FlakeLayer:
    """The falling flakes over one monitor. ``rect`` is the monitor ``(left, top, right, bottom)``
    in physical px (a negative origin is fine), ``scale`` its DPI / 96. Starts hidden."""

    def __init__(self, rect: Rect, scale: float, level: str = "light") -> None:
        if level not in LEVELS:
            raise ValueError(f"level must be one of {LEVELS}, not {level!r}")
        self.rect: Rect = tuple(int(v) for v in rect)
        self.scale = max(0.5, float(scale))
        self.level = level
        self._hwnd = 0
        self._target: _Com | None = None
        self._root: _Com | None = None
        self._device: _Device | None = None
        self._wanted = False
        self._rebuilds = 0
        self._closed = False

    @property
    def hwnd(self) -> int:
        """The window, or 0 while there is none."""
        return self._hwnd

    @property
    def visible(self) -> bool:
        return self._root is not None

    def show(self) -> bool:
        """Let it snow. Returns whether it does; does nothing if it already is."""
        if self._closed or not available():
            return False
        self._wanted = True
        if self._root is not None:
            return True
        try:
            self._build()
        except Exception as exc:
            self._take_down()
            self._failed(exc)
        return self._root is not None

    def hide(self) -> None:
        """Stop, and give the graphics memory back. :meth:`show` starts afresh."""
        self._wanted = False
        self._take_down()

    def close(self) -> None:
        self.hide()
        self._closed = True

    def raise_(self) -> None:
        """Back to the top of the ordinary windows, without activating or moving anything.

        By way of the topmost band. Asked plainly for the top (``HWND_TOP``, which is also what
        Qt's ``raise_`` does), Windows puts a window of a program that is not in front just
        *under* the foreground window (measured), which is the one being looked at. Leaving the
        topmost band puts it over every ordinary window."""
        if self._root is not None:
            for after in (_HWND_TOPMOST, _HWND_NOTOPMOST):
                _user32.SetWindowPos(self._hwnd, after, 0, 0, 0, 0, _SWP_RAISE)

    def check(self) -> bool:
        """Put the flakes back if the graphics driver was restarted under them. A few microseconds
        when all is well. Returns whether flakes are falling."""
        if not self._wanted or self._closed or not available():
            return False
        if (self._root is not None and self._device is _device and self._device.alive()
                and _user32.IsWindow(self._hwnd)):
            self._rebuilds = 0
            return True
        log.info("the flakes' graphics device was lost; building it again")
        self._take_down()
        try:
            self._build()
        except Exception as exc:
            self._take_down()
            self._failed(exc)
        return self._root is not None

    def _failed(self, exc: Exception) -> None:
        """A driver in the middle of a restart fails in all sorts of ways, so the next
        :meth:`check` tries again; after ``MAX_REBUILDS`` failures in a row it is not that."""
        self._rebuilds += 1
        log.debug("building the flakes failed (%d): %s", self._rebuilds, exc)
        if self._rebuilds >= MAX_REBUILDS:
            _give_up(str(exc))
            for layer in list(_showing):
                layer._take_down()

    def _build(self) -> None:
        device = _shared_device()
        self._device = device
        _showing.add(self)
        self._hwnd = _create_window(self.rect)
        # Not topmost within the window either (0): there is nothing else in it.
        self._target = device.dcomp.make("CreateTargetForHwnd", 6, (_P, _I), self._hwnd, 0)
        root = _build_tree(device, self.rect, self.scale, self.level, random.Random())
        try:
            self._target.call("SetRoot", 3, (_P,), root.ptr)
            device.commit()
            _user32.ShowWindow(self._hwnd, _SW_SHOWNOACTIVATE)
        except Exception:
            root.release()
            raise
        self._root = root
        self.raise_()

    def _take_down(self) -> None:
        """Window, tree and, with the last layer, the device. Never raises: a lost device
        refuses the calls that would tidy it, and releasing is enough then."""
        if self._hwnd:
            _user32.ShowWindow(self._hwnd, _SW_HIDE)
        try:
            if self._target is not None:
                self._target.call("SetRoot", 3, (_P,), None)
                self._device.commit()
        except Exception as exc:
            log.debug("taking the flakes down: %s", exc)
        for obj in (self._root, self._target):
            if obj is not None:
                obj.release()
        self._root = self._target = None
        if self._hwnd:
            _user32.DestroyWindow(self._hwnd)
            self._hwnd = 0
        self._device = None
        _showing.discard(self)
        if not _showing:
            _drop_device()
