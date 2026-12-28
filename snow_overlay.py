"""Christmas snow on screen: the piles on your windows, and the snow you knock off them.

:mod:`snow` is the model; this is the view, and the only part of the snow that knows about Qt or
Win32. It owns two kinds of window (decided by the WP0 measurements in
``plans/CHRISTMAS-SNOW-PLAN.md`` 1.6), every one of them translucent, frameless, tool-type,
unfocusable, excluded from capture and **created** click-through:

*   **Cap strips**: one small window per visible pile, sized to :meth:`snow.Cap.extent` (fixed for a
    window's rectangle, so a pile that grows never resizes its strip), from a pool of at most
    ``snow.MAX_CAPS``. Each paints one pre-rendered picture of its pile and the balls lying on it,
    clipped to what the windows in front leave showing (:func:`snow.clip`). A strip repaints only
    when its pile changes shape, a ball on it moves or its clip changes, and moves only when the
    2 Hz stack poll sees its window move: at rest, balls and all, it costs nothing.
*   **Flight layers**: one full-monitor window per monitor, created only when snow is knocked or
    thrown into the air there, repainted at 30 FPS in the model's grouped dirty boxes (never the
    whole window: that flush is 4-9 ms), and destroyed ``FLIGHT_LINGER_MS`` after the last chunk
    lands - a visible full-screen layered window can cost a game its direct path to the display.

Why the windows are **not** topmost, unlike every other overlay in Nib (measured here, with
``EnumWindows``): a window shown with ``WindowStaysOnTopHint`` lands at the very top of the topmost
band, over Nib, his bubble, the wheel and the focus timer, and keeping it under them would mean
re-raising all of those after every show. A non-topmost tool window lands at the top of the
*normal* band instead - over every application window, the foreground one included, and under
everything topmost by construction, Nib's windows, the taskbar, the Start menu and context menus
among them. The cost is drift: clicking a window brings it above the strips, so a pile on a window
behind it disappears under it, and once that window is clicked to the front its pile stays under
the window that used to be in front. The stack poll sees the front window change and raises the
strips back to the top of the normal band (``QWidget.raise_``, our own windows only; nothing of
anyone else's is ever restacked). Anything in front of a pile is then hidden by the clip, as it
is anyway: the clip comes from the same stack pass. The flight layer is non-topmost too, so
falling snow passes behind Nib rather than over him.

The pile along a taskbar (``snow.ground_key``) is a strip like the others, kept in front of them. It
ends exactly at the taskbar's top edge, and the taskbar is topmost, so neither can ever be over the
other. It must stay above maximised windows, or there would be no snow on a desktop of them, and
every one clicked to the front goes over it: half a second of bare taskbar until the poll would be
seen each time. So while such a strip shows, Windows tells the overlay of a new front window
(:func:`win_integration.watch_foreground`) and those strips go back up at once. An auto-hiding
taskbar takes its snow with it, and brings it back.

Nib's own ordinary windows (Settings, a message box) share that band, and ``list_window_stack``
leaves this process out, so the overlay puts them at the front of the stack it hands the model
itself: they hide the piles under them like any window in front (:meth:`SnowOverlay._own_windows`).

Click-through, twice over (plan section 0 rule 1): a painted pixel of a translucent window takes
the click under it, and soft snow has nothing but partly transparent pixels. Every window carries
``Qt.WindowTransparentForInput`` from its creation, which makes Qt set ``WS_EX_TRANSPARENT`` and
keep it across native re-creation, and :func:`win_integration.set_click_through` plus the capture
exclusion are re-applied on every show and on ``QEvent.WinIdChange`` (the affinity does not
survive a re-creation). ``setWindowFlags`` is never called on a shown snow window.

The look is realistic and matt, and cheap because nothing is drawn live: :func:`render_cap` draws a
pile once per shape (``Cap.version``) - wide soft mounds, pale on top and cool blue-grey
underneath, a fine grain that stays put while the snow moves through it, a curl over each corner of
the window, translucent icicles with a highlight streak - and :func:`update_cap` redraws only the
columns that changed, to the very same pixels. :func:`render_roller` draws a ball, its grain turned
with it and its light not, from a small cache; :func:`render_lump` and :func:`render_shard` draw the
rest of what flies, once per size. All softness is baked into those pictures; there is no blur, live
or otherwise.

Ticks, all stopped while the snow is not showing:

*   ``STACK_POLL_MS`` (2 Hz): one ``list_window_stack`` pass and :meth:`snow.SnowField.sync`, the
    growth step, and the check whether the pointer is near a pile. At rest it backs off to a full
    pass every 2 s, with a glance at the foreground window and the pointer in between that snaps
    it back (``STACK_SETTLE_PASSES``).
*   ``POINTER_POLL_MS`` (~60 Hz), only while the pointer is near a pile and the snow is not
    frozen: the cursor sampled for the brush and flick gestures.
*   ``1000 / snow.FPS`` while anything is airborne, or snow is being pushed or a ball rolls, and
    stopped the moment nothing is. A push redraws only the part of the pile it changed and the
    boxes its balls left and came to (:meth:`SnowOverlay._update`). A ball that tips off the end
    goes over to the flight layer in the same tick, the same picture in the same place, drawn there
    before it is wiped from the strip.

**Play mode** (WP6, "Play in the snow" on his wheel) is the one time the snow takes clicks, and it
is time-boxed: :meth:`SnowOverlay.start_play` puts a flight layer on every monitor as the input
surface, filled with alpha 1 (``ruler.py``'s trick: a layered window takes a click only where it
has painted), for ``PLAY_MS``. Press on a pile to scoop a snowball, drag, let go to throw; move
slowly along one to push it, as outside play mode, or press on a ball to roll it either way, or to
lift it off. Set down gently on another ball it stays there, and they are a snowman
(:func:`render_snowman` draws what makes him one). The
real cursor can say so here: an open hand, closed while it pushes or holds something. A
right-click, the time running out, the snow hiding or freezing (a snooze, a guard, focus, pause,
ghost mode), a fullscreen app, a monitor change or quitting all end it, and ending it *destroys*
those layers: a window that is gone cannot take a click.

The play layers are the only snow windows created *without* ``WindowTransparentForInput``.
Measured (WP6, a real ``QApplication``, messages posted straight to the HWND): with the Qt flag
set, clearing ``WS_EX_TRANSPARENT`` by hand makes ``WindowFromPoint`` find the window, but Qt
delivers it no mouse event at all - the press is simply lost, on our window, which is the worst
of both. With the flag off the presses arrive. So a play layer never has it, never has it toggled
(no ``setWindowFlags`` on any snow window, shown or hidden), and is never anything but a play
layer: snow still in the air when play ends goes on flying on a fresh, ordinary, click-through
layer.
"""

from __future__ import annotations

import logging
import math
import random
import time
from collections import OrderedDict, deque
from collections.abc import Callable, Iterable
from functools import lru_cache

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QRegion,
)
from PySide6.QtWidgets import QApplication, QWidget

import snow
import win_integration as win

log = logging.getLogger(__name__)

Rect = tuple[int, int, int, int]

# --- timing --------------------------------------------------------------------------------------

#: The window stack poll, the growth step and the near-a-pile check (plan 1.2: ``list_window_stack``
#: measured 0.6-2.2 ms median, so twice a second and never per frame).
STACK_POLL_MS = 500

#: At rest the poll backs off. After ``STACK_SETTLE_PASSES`` full passes in a row that found nothing
#: changed (no window moved, opened or closed, the same window at the front, nothing in the air, the
#: pointer nowhere near a pile), a tick only glances at the foreground window, its rectangle and the
#: pointer (:func:`win_integration.foreground_glance`, a few us), and walks the whole stack only if
#: one of them changed or every ``STACK_IDLE_EVERY``-th tick regardless (every 2 s). Any change
#: snaps it straight back to every tick. ``list_window_stack`` is ~2 ms at ~400 top-level windows,
#: nearly all of it the Python callback per window, so this is where the idle cost was (WP4).
STACK_SETTLE_PASSES = 4
STACK_IDLE_EVERY = 4

#: The cursor while it is near a pile: fast enough that a swipe at a few px/ms gives the gesture
#: detector samples a stroke apart (``snow.VELOCITY_WINDOW_MS`` is 16).
POINTER_POLL_MS = 16

#: How far from a pile the pointer may be and still be sampled quickly, at 96 DPI. Generous, so a
#: swipe that starts some way off is already being watched when it arrives; the 2 Hz check is what
#: notices the pointer coming.
NEAR_MARGIN_PX = 120.0

#: How long the pointer may be away from every pile before the fast sampling stops again.
NEAR_LINGER_MS = 1000

#: ...and how long a hand may rest in the middle of a push. Longer, because the 2 Hz check would
#: notice it moving again up to half a second late, by when it is past the ball it was rolling.
PUSH_REST_MS = 5000

#: How long after a new front window the taskbar's snow is raised a second time.
FRONT_AGAIN_MS = 80
#: How long a flight layer outlives the last chunk on it (plan 1.2: "about 2 s").
FLIGHT_LINGER_MS = 2000

#: How many landings are kept for Nib (WP5) if nobody collects them.
LANDINGS_KEPT = 64

#: While snow flies, a pile is re-rendered at most this often, however often it changes (every
#: frame, during a brush): a swipe changes most of a pile at once, a whole render is ~7 ms for a
#: 700 px pile and ~15-23 ms for the widest, against a 33 ms frame, and the piles' own changes are
#: steps you never see as motion, the chunks in the air are what move.
RENDER_GAP_MS = 100

#: The exception is a pile being pushed, or with a ball rolling on it: there the snow itself is
#: what moves, so it is redrawn on every frame, as long as no more than this much of it changed
#: (96-DPI px; a push changes about 150, ~2-4 ms).
LIVE_SPAN_PX = 360.0

#: The animation keeps going this long after the hand last moved any snow: ploughing with no ball
#: yet leaves nothing in the model that moves by itself, and a timer stopped and started again on
#: every pointer sample would run at two thirds of its rate.
PUSH_LINGER_MS = 150

#: How long play mode lasts (plan 1.1: "time-boxed, about 30 s"). The single-shot timer ends it;
#: the stack poll ends it too once ``PLAY_GRACE_MS`` past that, in case the timer never fired.
PLAY_MS = 30_000
PLAY_GRACE_MS = 1000

#: The alpha a play layer fills itself with: invisible, but a painted pixel, so the press lands
#: on the layer rather than the window under it (``ruler.py``'s ``_HITTEST_ALPHA``).
PLAY_FILL_ALPHA = 1

# --- the look -------------------------------------------------------------------------------------
#
# The palette is the ``snowcap`` costume's (tools/gen_sprites.py): its white and its silver shade,
# taken towards a cool sky blue for the parts of a pile that face away from the light. Matt: snow
# has no highlights, only a light side, a shaded side and a fine blue-grey grain.

SNOW_WHITE = QColor(255, 255, 255)          # the costume's white: a slope in the light
SNOW_CREST = QColor(251, 253, 255)          # the surface: a breath off white, so it has an edge
SNOW_FACE = QColor(212, 223, 239)           # the front of a pile where it meets the window
SNOW_SHADE = QColor(206, 217, 235)          # the costume's silver, cooled: the top of the lip
SNOW_COOL = QColor(184, 200, 224)           # the underside, in its own shadow
SNOW_DEEP = QColor(150, 171, 205)           # the darkest crease under an overhang
SNOW_RELIEF = QColor(126, 152, 194)         # a mound's side that faces away from the light
SNOW_GRAIN = QColor(112, 140, 188)          # the grain's specks
SNOW_EDGE = QColor(84, 110, 154)            # the thin cool line that parts snow from white
ICE_EDGE = QColor(170, 198, 232)
ICE_BODY = QColor(214, 230, 248)

#: How far the snow curls down over each top corner of the window, at full height (96-DPI px).
CURL_PX = 9.0

#: The lip runs out over this much, rather than ending in a step, before the caption buttons.
LIP_FADE_PX = 24.0

#: The faint shadow a pile casts on the window under it, and how far down it reaches.
CONTACT_SHADOW_PX = 6.0
CONTACT_SHADOW_ALPHA = 46

#: The drawn surface is the model's heights with wide, soft mounds on top, as a fraction of the
#: local depth: a pile reads as settled snow rather than icing piped along a line. Drawing only -
#: the model's heights are what brushing, balls and landings go by, and they differ by a px or two.
LUMPINESS = ((0.065, 190.0), (0.035, 87.0))   # (amplitude, wavelength at 96 DPI)

#: Sparkles: at most one per this many px of pile, only where it is ``SPARKLE_MIN_PX`` deep.
SPARKLE_EVERY_PX = 110.0
SPARKLE_MIN_PX = 9.0

#: A pile is drawn in upright tiles this wide, each from nothing but the columns near it. That is
#: what makes :func:`update_cap` exact: it draws the same tiles :func:`render_cap` would.
TILE_PX = 64

#: Passes of :func:`_smooth` over the heights and over the slopes, and how many columns past a
#: tile's edge its drawing looks (the outline's curve, a slice's neighbours, an icicle's width).
SHAPE_PASSES = 6
SLOPE_PASSES = 4
TILE_PAD_COLS = 6

#: The grain is one seamless texture this wide, repeated along a pile.
GRAIN_W = 512

#: A roller's angle is drawn in steps of about ``ROLL_STEP_PX`` of its rim (at least
#: ``ROLL_MIN_STEPS`` to a turn), and its seed picks one of ``ROLL_LOOKS`` looks, so the cache of
#: ``ROLL_CACHE`` pixmaps (about 5 MB if every one were the largest) is hit again on every turn.
ROLL_STEP_PX = 1.5
ROLL_MIN_STEPS = 24
ROLL_LOOKS = 8
ROLL_CACHE = 160


def _seeded(hwnd: int, salt: int) -> random.Random:
    """The pile's own look, seeded from its window like :class:`snow.Cap`'s shape, but never from
    the cap's ``rng``: that one drives growth, and a repaint must not change how a pile grows."""
    return random.Random((int(hwnd) * 1_000_003) ^ salt)


def _smooth(values: list[float], passes: int = 2) -> list[float]:
    """A 1-2-1 smoothing of a height profile, for drawing only: a brushed edge is a step in the
    model, and a step drawn as one reads as a cut, not as snow."""
    out = list(values)
    for _ in range(passes):
        if len(out) < 3:
            return out
        out = [out[0]] + [(a + 2 * b + c) / 4.0
                          for a, b, c in zip(out, out[1:], out[2:])] + [out[-1]]
    return out


def _smooth_part(values: list[float], a: int, b: int, passes: int) -> list[float]:
    """``_smooth(values, passes)[a:b]``, exactly, from only the values that reach that far."""
    lo, hi = max(0, a - passes), min(len(values), b + passes)
    return _smooth(values[lo:hi], passes)[a - lo:b - lo]


def _curve(path: QPainterPath, points: list[tuple[float, float]], start: bool) -> None:
    """Append a smooth curve through ``points``: quadratic segments between the midpoints, so
    every column top is a control point and the curve has no corners. Plain floats, not
    ``QPointF``s: a pile is a few hundred points, and the wrappers were a third of the render."""
    if not points:
        return
    x, y = points[0]
    if start:
        path.moveTo(x, y)
    else:
        path.lineTo(x, y)
    for (ax, ay), (bx, by) in zip(points[1:-1], points[2:]):
        path.quadTo(ax, ay, (ax + bx) / 2.0, (ay + by) / 2.0)
    if len(points) > 1:
        path.lineTo(*points[-1])


def _underside(cap: snow.Cap, i: int, h: float) -> float:
    """How far below the window's top edge column ``i``'s snow reaches: the lip inside the window,
    and outside it the curl - the overhang draping down over the corner and back up to its tip.
    Both scale with how much snow is there, so a thin layer does not hang."""
    s = cap.scale
    left, _top, right, _bottom = cap.rect
    cx = cap.column_center(i)
    if left <= cx < right:
        room = right - snow.CAPTION_ZONE_PX * s - cx
        return cap.lip(i) * max(0.0, min(1.0, room / (LIP_FADE_PX * s)))
    over = cap.overhang[0] if cx < left else cap.overhang[1]
    d = (left - cx) if cx < left else (cx - right)
    t = min(1.0, max(0.0, d / max(1.0, over)))
    depth = min(CURL_PX * s, 0.45 * h)
    return depth * math.sqrt(max(0.0, 1.0 - t * t)) * (1.0 - 0.45 * t)


def _shape(cap: snow.Cap, a: int = 0, b: int | None = None) -> tuple[list[float], list[float]]:
    """The drawn outline of a pile's columns ``a`` to ``b`` (all of them): how far its surface
    stands above the window's top edge, and how far its underside hangs below it."""
    b = cap.n if b is None else b
    s = cap.scale
    rng = _seeded(cap.hwnd, 0x1A4B)
    # Measured from the pile's own left end, not the screen's: the strip keeps its picture while
    # its window is dragged, and a part drawn afterwards has to meet it.
    waves = [(amp, math.tau * cap.col / (lam * s), rng.uniform(0.0, math.tau))
             for amp, lam in LUMPINESS]
    tallest = cap.max_px + 1.0
    ups, downs = [], []
    # Smoothed hard (about 6 px either way), so a brushed span ends in a slope, not a cliff.
    for i, h in enumerate(_smooth_part(cap.heights, a, b, SHAPE_PASSES), a):
        h = max(0.0, h)
        bump = sum(amp * math.sin(i * k + ph) for amp, k, ph in waves)
        ups.append(min(tallest, h * (1.0 + bump)))
        downs.append(_underside(cap, i, h))
    return ups, downs


def _shading_strip(stops: Iterable[tuple[float, QColor]], n: int = 128) -> QImage:
    """A 1-px-wide vertical gradient, stretched over each column so the shading follows the
    column's own depth (a thin layer is not grey just because a full pile would be there)."""
    img = QImage(1, n, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    g = QLinearGradient(0, 0, 0, n)
    for at, color in stops:
        g.setColorAt(at, color)
    p.fillRect(0, 0, 1, n, g)
    p.end()
    return img


def _faded(color: QColor, alpha: int) -> QColor:
    out = QColor(color)
    out.setAlpha(alpha)
    return out


_STRIPS: dict[str, QImage] = {}


def _strips() -> dict[str, QImage]:
    if not _STRIPS:
        # Above the window's edge: palest where the sky lights it, greying down the front.
        _STRIPS["face"] = _shading_strip((
            (0.0, SNOW_CREST), (0.35, QColor(246, 249, 254)),
            (0.72, QColor(232, 239, 248)), (1.0, SNOW_FACE)))
        # Below it, the lip and the curl: in their own shadow, cool blue-grey, darkest underneath.
        _STRIPS["under"] = _shading_strip(((0.0, SNOW_SHADE), (0.55, SNOW_COOL),
                                           (1.0, SNOW_DEEP)))
        # Laid over the face by how steeply it slopes: towards the light, and away from it.
        _STRIPS["lit"] = _shading_strip(((0.0, _faded(SNOW_WHITE, 255)),
                                         (1.0, _faded(SNOW_WHITE, 0))))
        _STRIPS["shaded"] = _shading_strip(((0.0, _faded(SNOW_RELIEF, 255)),
                                            (0.5, _faded(SNOW_RELIEF, 120)),
                                            (1.0, _faded(SNOW_RELIEF, 0))))
    return _STRIPS


def _grain(w: int, h: int, seed: int, patch: float, strongest: int) -> QImage:
    """A seamless ``w`` x ``h`` sheet of fine specks, thicker in some soft patches (about
    ``patch`` px across) than in others: what makes a white shape read as snow without a shine.
    One byte of noise per pixel through a lookup table, so it costs no per-pixel Python."""
    rng = random.Random(seed)
    # Under half of the pixels carry a speck, most of those a faint one.
    table = bytes(0 if v < 140 else int(strongest * ((v - 140) / 115.0) ** 1.5)
                  for v in range(256))
    stride = (w + 3) & ~3                       # QImage rows are whole 32-bit words
    noise = rng.randbytes(stride * h).translate(table)
    specks = QImage(noise, w, h, stride, QImage.Format_Alpha8)
    out = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    out.fill(SNOW_GRAIN)
    # The patches: a few px of noise, stretched. Its rim repeats the far side, so it wraps.
    cw, ch = max(3, round(w / patch)), max(3, round(h / patch))
    cells = [[rng.randrange(60, 256) for _ in range(cw)] for _ in range(ch)]
    small = QImage(cw + 2, ch + 2, QImage.Format_ARGB32_Premultiplied)
    for y in range(ch + 2):
        for x in range(cw + 2):
            small.setPixelColor(x, y, QColor(0, 0, 0, cells[(y - 1) % ch][(x - 1) % cw]))
    p = QPainter(out)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    p.drawImage(0, 0, specks)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.drawImage(QRectF(0, 0, w, h), small, QRectF(1, 1, cw, ch))
    p.end()
    return out


_PILE_GRAIN: dict[float, tuple[QImage, int]] = {}


def _pile_grain(scale: float) -> tuple[QImage, int]:
    """The piles' grain at this scale and the row of it that lies on the window's edge: sparse at
    the crest, thicker towards the foot. Fixed to the pile's place and never to its surface, so
    snow pushed along or growing moves through it and the grain itself never crawls."""
    key = round(scale, 2)
    got = _PILE_GRAIN.get(key)
    if got is None:
        up = math.ceil(snow.CAP_MAX_PX * scale) + 4
        down = math.ceil((CURL_PX + 4.0) * scale)
        img = _grain(GRAIN_W, up + down, 0x6A11, 46.0 * scale, 104)
        p = QPainter(img)
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        g = QLinearGradient(0, up - snow.CAP_PX * scale, 0, up)
        g.setColorAt(0.0, QColor(0, 0, 0, 90))
        g.setColorAt(1.0, QColor(0, 0, 0, 255))
        p.fillRect(img.rect(), g)
        p.end()
        if len(_PILE_GRAIN) >= 4:               # a scale per monitor; never more in practice
            _PILE_GRAIN.clear()
        got = _PILE_GRAIN[key] = (img, up)
    return got


def render_cap(cap: snow.Cap) -> QImage:
    """One pile, drawn once for its shape, the size of :meth:`snow.Cap.extent` (its top-left is
    the extent's). Premultiplied ARGB with soft, anti-aliased edges; the view blits it."""
    left, top, right, bottom = cap.extent()
    img = QImage(max(1, right - left), max(1, bottom - top), QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    if cap.mass > 0.0:
        _draw_tiles(img, cap, 0, (img.width() - 1) // TILE_PX)
    return img


def update_cap(image: QImage, cap: snow.Cap, span: tuple[int, int] | None) -> QImage:
    """``image`` (an earlier :func:`render_cap` of this pile) brought up to date where columns
    ``span[0]`` to ``span[1]`` changed, an icicle counting as its own column. Drawn into ``image``
    itself, which is also returned.

    The result is the full render, pixel for pixel, not an approximation with a seam: a pile is
    drawn in fixed tiles, each depending only on the columns near it, and this redraws every tile
    those columns reach. An image of another size (the window was resized) is drawn afresh."""
    left, top, right, bottom = cap.extent()
    if image.isNull() or image.width() != right - left or image.height() != bottom - top:
        return render_cap(cap)
    tiles = _tiles_for(cap, span)
    if tiles is not None:
        _draw_tiles(image, cap, *tiles)
    return image


def _tiles_for(cap: snow.Cap, span: tuple[int, int] | None) -> tuple[int, int] | None:
    """The first and last tile that columns ``span`` have a say in, or ``None`` for none."""
    if span is None:
        return None
    left, _top, right, _bottom = cap.extent()
    reach = SHAPE_PASSES + SLOPE_PASSES + TILE_PAD_COLS + 2
    x0 = cap.x0 - left + (min(span) - reach) * cap.col
    x1 = cap.x0 - left + (max(span) + 1 + reach) * cap.col
    last = (right - left - 1) // TILE_PX
    first = max(0, math.floor(x0 / TILE_PX))
    if first > last or x1 <= 0:
        return None
    return first, min(last, math.floor(x1 / TILE_PX))


def _pile_top(cap: snow.Cap) -> int:
    """How far down a pile's picture its own snow can start: above that there is only the room
    for the balls on it, which the pile's drawing need not touch."""
    return math.floor(cap.top - cap.max_px) - 2 - cap.extent()[1]


def _draw_tiles(img: QImage, cap: snow.Cap, first: int, last: int) -> None:
    """Draw tiles ``first`` to ``last`` of a pile over whatever ``img`` had there.

    Composed rather than stroked or clipped (a wide pen along a pile, or a path clip, costs a few
    ms each): the shading is laid down column by column on a layer, the grain goes on top of it,
    and the anti-aliased outline cuts the whole layer once (``DestinationIn``). Nothing a tile
    draws may depend on which other tiles are drawn with it."""
    left, top, _right, _bottom = cap.extent()
    y0 = _pile_top(cap)                        # everything below is drawn from here down
    top += y0
    w, h, s, col, n = img.width(), img.height() - y0, cap.scale, cap.col, cap.n
    line = cap.top - top                       # the window's top edge, in the tiles' y
    x_l, x_r = cap.x0 - left, cap.x1 - left    # the pile's ends, in pixmap x

    def columns(tile: int) -> tuple[int, int]:
        """The columns a tile looks at, from an even one: slices are pairs of them."""
        a = math.floor((tile * TILE_PX - x_l) / col) - TILE_PAD_COLS
        b = math.ceil(((tile + 1) * TILE_PX - x_l) / col) + TILE_PAD_COLS
        return min(n - 1, max(0, a)) & ~1, max(1, min(n, b))

    # Everything per column, once for the whole run of tiles.
    c0, c1 = columns(first)[0], columns(last)[1]
    e0, e1 = max(0, c0 - SLOPE_PASSES - 1), min(n, c1 + SLOPE_PASSES + 1)
    ups, downs = _shape(cap, e0, e1)
    m = e1 - e0
    # + rises to the right, so it faces left, into the light.
    slopes = _smooth([(ups[min(m - 1, i + 1)] - ups[max(0, i - 1)]) / (2.0 * col)
                      for i in range(m)], passes=SLOPE_PASSES)

    # The body's shading, two columns (6 px at 96 DPI) to a pixel on a narrow image that is then
    # stretched over the pile with smooth filtering: the shading changes far more slowly than
    # that, the stretch blends neighbouring slices instead of leaving 6 px bands, and this loop is
    # most of the render's Python. The outline's cut gives the edge its detail.
    strips = _strips()
    face, under, lit, shaded = (strips[k] for k in ("face", "under", "lit", "shaded"))
    k0, k1 = c0 // 2, (c1 + 1) // 2
    shading = QImage(max(1, k1 - k0), h, QImage.Format_ARGB32_Premultiplied)
    shading.fill(Qt.transparent)
    p = QPainter(shading)
    for k in range(k0, k1):
        i, j = 2 * k - e0, min(n, 2 * k + 2) - e0
        # A slice reaches past its neighbours' tops, so the curve between two slices is always
        # inside some slice's shading; the outline trims it.
        reach = max(ups[max(0, i - 1):j + 1]) + 1.5
        hang = max(downs[max(0, i - 1):j + 1]) + 1.5
        if reach <= 1.6 and hang <= 1.6:
            continue
        x = k - k0
        p.drawImage(QRectF(x, line - reach, 1.0, reach), face)
        p.drawImage(QRectF(x, line, 1.0, hang), under)
        # Relief: light comes from the upper left, so a slope that faces right is in a little
        # shade and one that faces left catches a little more light. On mounds this wide it is
        # what turns a white band into snow.
        u, slope = ups[i], slopes[i]
        alpha = min(0.34, -slope * 0.8) if slope < 0 else min(0.5, slope * 1.2)
        if u < 3.0 * s or alpha < 0.01:
            continue
        p.setOpacity(alpha)
        p.drawImage(QRectF(x, line - u - 1.0, 1.0, min(u, 20.0 * s) + 1.0),
                    shaded if slope < 0 else lit)
        p.setOpacity(1.0)
    p.end()

    grain, grain_line = _pile_grain(s)
    grain_at = QPointF(-(cap.hwnd * 37 % GRAIN_W), line - grain_line)
    sparkles = _sparkles(cap, x_l, first * TILE_PX, (last + 1) * TILE_PX)
    out = QPainter(img)
    out.setCompositionMode(QPainter.CompositionMode_Source)
    for tile in range(first, last + 1):
        x0 = tile * TILE_PX
        a, b = columns(tile)
        flat = (max(cap.heights[max(0, a - SHAPE_PASSES):b + SHAPE_PASSES]) <= 0.0
                and not any(ic.length > 0.5 and a <= ic.column < b for ic in cap.icicles))
        size = QRect(x0, 0, min(TILE_PX, w - x0), h)
        if flat:
            out.fillRect(size.translated(0, y0), Qt.transparent)
            continue
        # The outline through every other column: 6 px apart at 96 DPI is still far finer than
        # any mound, and every fill of the outline costs in proportion to its segments.
        keep = [i for i in range(a, b) if i % 2 == 0 or i == n - 1]
        ends = (x_l if a == 0 else x_l + (a + 0.5) * col,
                x_r if b == n else x_l + (b - 0.5) * col)
        xs = [x_l + (i + 0.5) * col for i in keep]
        bot_pts = ([(ends[0], line)] + [(x, line + downs[i - e0]) for x, i in zip(xs, keep)]
                   + [(ends[1], line)])
        body = QPainterPath()
        crest = [(x, line - ups[i - e0]) for x, i in zip(xs, keep)]
        if cap.ground:         # cut off by the sides of the screen, not rounded off to them
            crest = [(ends[0], crest[0][1])] + crest + [(ends[1], crest[-1][1])]
        _curve(body, [(ends[0], line)] + crest + [(ends[1], line)], True)
        _curve(body, bot_pts[::-1], False)
        body.closeSubpath()

        # The body, on its own layer: the shading, the grain, then the outline's cut.
        layer = QImage(TILE_PX, h, QImage.Format_ARGB32_Premultiplied)
        layer.fill(Qt.transparent)
        p = QPainter(layer)
        p.translate(-x0, 0)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        ka, kb = a // 2, (b + 1) // 2
        p.drawImage(QRectF(x_l + ka * 2 * col, 0, (kb - ka) * 2 * col, h),
                    shading.copy(ka - k0, 0, kb - ka, h))
        p.setBrushOrigin(grain_at)
        p.fillRect(QRectF(x0, 0, TILE_PX, line + (CURL_PX + 2.0) * s), QBrush(grain))
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for cx, i, u, r in sparkles:
            if not (a <= i < b) or ups[i - e0] < SPARKLE_MIN_PX * s:
                continue
            cy = line - ups[i - e0] * u
            g = QRadialGradient(QPointF(cx, cy), r)
            g.setColorAt(0.0, QColor(255, 255, 255, 255))
            g.setColorAt(0.5, QColor(255, 255, 255, 200))
            g.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(g)
            p.drawEllipse(QPointF(cx, cy), r, r)
        # The cut: a mask of the outline over the whole layer. Filling the outline itself with
        # ``DestinationIn`` would leave every pixel outside it untouched, column tops and all.
        mask = QImage(TILE_PX, h, QImage.Format_ARGB32_Premultiplied)
        mask.fill(Qt.transparent)
        q = QPainter(mask)
        q.setRenderHint(QPainter.Antialiasing)
        q.translate(-x0, 0)
        q.fillPath(body, QColor(0, 0, 0, 255))
        q.end()
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        p.drawImage(x0, 0, mask)
        p.end()

        whole = QImage(TILE_PX, h, QImage.Format_ARGB32_Premultiplied)
        whole.fill(Qt.transparent)
        p = QPainter(whole)
        p.translate(-x0, 0)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        # 1. The shadow the pile casts on the window under it, inside the window only.
        wl, wr = cap.rect[0] - left, cap.rect[2] - left
        if wl < x0 + TILE_PX and wr > x0:
            shade = QPainterPath()
            lo = [(x, y + CONTACT_SHADOW_PX * s * min(1.0, ups[i - e0] / (10.0 * s)))
                  for (x, y), i in zip(bot_pts[1:-1], keep)]
            _curve(shade, bot_pts, True)
            _curve(shade, [bot_pts[-1]] + lo[::-1] + [bot_pts[0]], False)
            shade.closeSubpath()
            depth = (snow.LIP_PX + CONTACT_SHADOW_PX) * s
            g = QLinearGradient(0, line, 0, line + depth)
            g.setColorAt(0.0, QColor(16, 28, 52, CONTACT_SHADOW_ALPHA))
            g.setColorAt(1.0, QColor(16, 28, 52, 0))
            p.save()
            p.setClipRect(QRectF(wl, line, max(0.0, wr - wl), depth + 2.0))
            p.fillPath(shade, g)
            p.restore()
        # 2. Icicles, before the body so their roots disappear into it.
        for ic in cap.icicles:
            if ic.length > 0.5 and a <= ic.column < b:
                _draw_icicle(p, cap, ic, (left, top), downs[ic.column - e0])
        # 3. A thin cool edge just above the outline (the outline filled once more, nudged up,
        #    under the body), so a pile still reads against something white behind it.
        p.fillPath(body.translated(0.0, -0.9 * s), _faded(SNOW_EDGE, 72))
        p.drawImage(x0, 0, layer)
        p.end()
        out.drawImage(QPoint(x0, y0), whole, QRect(0, 0, size.width(), h))
    out.end()


def _sparkles(cap: snow.Cap, x_l: float, x0: float, x1: float
              ) -> list[tuple[float, int, float, float]]:
    """The few glints between pixmap x ``x0`` and ``x1``, as ``(x, column, how far up the face,
    radius)``: one to each stretch of the pile, whose place depends on that stretch alone, so
    drawing part of a pile draws the ones it always had."""
    s = cap.scale
    step = SPARKLE_EVERY_PX * s
    out = []
    for k in range(max(0, int((x0 - x_l) / step) - 1), int((x1 - x_l) / step) + 2):
        rng = _seeded(cap.hwnd, 0x5A4C + k * 7919)
        x = (k + rng.uniform(0.1, 0.9)) * step
        i = int(x / cap.col)
        if i < cap.n:
            out.append((x_l + x, i, rng.uniform(0.2, 0.6), rng.uniform(0.9, 1.3) * s))
    return out


def _draw_icicle(p: QPainter, cap: snow.Cap, ic: snow.Icicle, origin: tuple[int, int],
                 down: float) -> None:
    """A translucent tapered icicle with a highlight streak and a bright drop at the tip.
    ``down`` is how far the snow it hangs from reaches below the window's top edge."""
    s = cap.scale
    ox, oy = origin
    cx = ic.x - ox
    root = cap.top - oy + down * 0.5 - 1.5 * s
    tip = cap.top - oy + max(ic.length, down + 2.0 * s)
    if tip <= root + 2.0:
        return
    half = ic.width / 2.0
    rng = _seeded(cap.hwnd, int((ic.x - cap.x0) * 7) & 0xFFFF)
    lean = rng.uniform(-0.12, 0.12) * ic.width
    length = tip - root
    shape = QPainterPath()
    shape.moveTo(cx - half, root)
    shape.cubicTo(QPointF(cx - half * 0.9, root + length * 0.35),
                  QPointF(cx - half * 0.3 + lean, root + length * 0.8),
                  QPointF(cx + lean, tip))
    shape.cubicTo(QPointF(cx + half * 0.3 + lean, root + length * 0.8),
                  QPointF(cx + half * 0.95, root + length * 0.3),
                  QPointF(cx + half, root))
    shape.closeSubpath()
    across = QLinearGradient(cx - half, 0, cx + half, 0)
    across.setColorAt(0.0, QColor(ICE_EDGE.red(), ICE_EDGE.green(), ICE_EDGE.blue(), 215))
    across.setColorAt(0.28, QColor(248, 251, 255, 230))
    across.setColorAt(0.5, QColor(ICE_BODY.red(), ICE_BODY.green(), ICE_BODY.blue(), 150))
    across.setColorAt(1.0, QColor(128, 160, 206, 200))
    p.fillPath(shape, across)
    p.setPen(QPen(QColor(255, 255, 255, 220), max(0.7, 0.8 * s), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(cx - half * 0.4, root + 1.5 * s),
               QPointF(cx - half * 0.12 + lean * 0.7, root + length * 0.7))
    p.setPen(Qt.NoPen)
    drop = QRadialGradient(QPointF(cx + lean, tip - 0.9 * s), 1.5 * s)
    drop.setColorAt(0.0, QColor(255, 255, 255, 235))
    drop.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(drop)
    p.drawEllipse(QPointF(cx + lean, tip - 0.9 * s), 1.5 * s, 1.5 * s)
    p.setBrush(Qt.NoBrush)


def render_lump(d: int, seed: int = 0) -> QPixmap:
    """A soft lump of snow ``d`` px across: three overlapping rounded blobs lit from the top left,
    so a flying chunk is not a perfect disc. Matt and grained like the pile it came off."""
    size = d + 2
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    rng = random.Random(seed * 131 + d)
    c = size / 2.0
    blobs = [(c, c, d * 0.42)] + [(c + rng.uniform(-0.18, 0.18) * d,
                                   c + rng.uniform(-0.15, 0.2) * d,
                                   d * rng.uniform(0.24, 0.32)) for _ in range(2)]
    for bx, by, r in blobs:
        g = QRadialGradient(QPointF(bx - 0.35 * r, by - 0.4 * r), r * 1.35)
        g.setColorAt(0.0, SNOW_CREST)
        g.setColorAt(0.45, QColor(240, 245, 252, 250))
        g.setColorAt(0.8, QColor(204, 217, 236, 238))
        g.setColorAt(1.0, QColor(168, 188, 218, 0))
        p.setBrush(g)
        p.drawEllipse(QPointF(bx, by), r, r)
    if d >= 8:
        p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        p.setBrushOrigin(rng.randrange(ROLL_GRAIN_PX), rng.randrange(ROLL_GRAIN_PX))
        p.fillRect(img.rect(), QBrush(_roll_grain()))
    p.end()
    return QPixmap.fromImage(img)


#: The side of the seamless grain sheet the balls are cut from.
ROLL_GRAIN_PX = 192

_ROLL_GRAIN: list[QImage] = []


def _roll_grain() -> QImage:
    if not _ROLL_GRAIN:
        n = ROLL_GRAIN_PX
        sharp = _grain(n, n, 0x0BA1, 13.0, 190)
        # Softened once, here: turning a sheet of single pixels blurs them at every angle but the
        # upright ones, and the grain would flash sharp four times in each turn.
        soft = QImage(n, n, QImage.Format_ARGB32_Premultiplied)
        soft.fill(Qt.transparent)
        p = QPainter(soft)
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setOpacity(0.25)
        for at in ((0, 0), (1, 0), (0, 1), (1, 1)):
            p.setBrushOrigin(*at)
            p.fillRect(soft.rect(), QBrush(sharp))
        p.end()
        _ROLL_GRAIN.append(soft)
    return _ROLL_GRAIN[0]


def _draw_roller(d: int, angle: float, look: int) -> QImage:
    """A ball of packed snow ``d`` px across, turned clockwise by ``angle``, on ``d + 2`` px.

    What belongs to the snow turns with it: the slightly uneven outline, the grain, the scuffed
    patches. What belongs to the light does not: palest at the top left, in shade at the bottom
    right. That difference is all it takes to see it roll."""
    size = d + 2
    c, r = size / 2.0, d / 2.0
    rng = random.Random(0x0BA11 + look * 7919)
    # Low waves only: a hand-packed ball is a little out of round, not knobbly.
    waves = [(k, rng.uniform(0.5, 1.0) * 0.016 / (k - 1) ** 0.5, rng.uniform(0.0, math.tau))
             for k in (2, 3, 5)]
    room = sum(amp for _k, amp, _ph in waves)
    points = max(16, min(40, d))
    rim = []
    for i in range(points):
        a = math.tau * i / points
        rr = r * (1.0 - room + sum(amp * math.sin(k * a + ph) for k, amp, ph in waves))
        rim.append((c + rr * math.cos(a + angle), c + rr * math.sin(a + angle)))
    outline = QPainterPath()
    (ax, ay), (bx, by) = rim[-1], rim[0]
    outline.moveTo((ax + bx) / 2.0, (ay + by) / 2.0)
    for (ax, ay), (bx, by) in zip(rim, rim[1:] + rim[:1]):
        outline.quadTo(ax, ay, (ax + bx) / 2.0, (ay + by) / 2.0)
    outline.closeSubpath()

    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    light = QRadialGradient(QPointF(c - 0.38 * r, c - 0.45 * r), r * 1.55)
    light.setColorAt(0.0, SNOW_CREST)
    light.setColorAt(0.4, QColor(241, 246, 253))
    light.setColorAt(0.72, QColor(214, 225, 241))
    light.setColorAt(1.0, QColor(168, 188, 219))
    p.fillPath(outline, light)
    p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
    # The snow itself, in the ball's own frame.
    p.save()
    p.translate(c, c)
    p.rotate(math.degrees(angle))
    p.setPen(Qt.NoPen)
    # Broad, faint patches where it picked up looser snow, squashed and blurred so that none of
    # them is a round mark: at 90 px a ball with round marks is a moon.
    for _ in range(5):
        a, rr = rng.uniform(0.0, math.tau), rng.uniform(0.25, 0.8) * r
        g = QRadialGradient(QPointF(0, 0), 1.0)
        white = rng.random() < 0.4
        tint = SNOW_WHITE if white else SNOW_RELIEF
        g.setColorAt(0.0, _faded(tint, 130 if white else 30))
        g.setColorAt(0.5, _faded(tint, 65 if white else 16))
        g.setColorAt(1.0, _faded(tint, 0))
        p.save()
        p.translate(rr * math.cos(a), rr * math.sin(a))
        p.rotate(math.degrees(a) + 90.0 + rng.uniform(-25.0, 25.0))
        p.scale(rng.uniform(0.5, 0.8) * r, rng.uniform(0.2, 0.34) * r)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()
    p.setBrushOrigin(look * 61 % ROLL_GRAIN_PX, look * 97 % ROLL_GRAIN_PX)
    p.fillRect(QRectF(-1.5 * r, -1.5 * r, 3.0 * r, 3.0 * r), QBrush(_roll_grain()))
    p.restore()
    # A thin cool rim, so the lit side does not melt into a white page.
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_faded(SNOW_EDGE, 72), 1.0))
    p.drawPath(outline)
    p.end()
    return img


_ROLLERS: OrderedDict[tuple[int, int, int], QPixmap] = OrderedDict()


def _roller(d: int, angle: float, seed: int) -> QPixmap:
    steps = max(ROLL_MIN_STEPS, round(math.pi * d / ROLL_STEP_PX))
    key = (d, round(angle / math.tau * steps) % steps, int(seed) % ROLL_LOOKS)
    pm = _ROLLERS.get(key)
    if pm is None:
        pm = QPixmap.fromImage(_draw_roller(d, math.tau * key[1] / steps, key[2]))
        _ROLLERS[key] = pm
        if len(_ROLLERS) > ROLL_CACHE:
            _ROLLERS.popitem(last=False)
    else:
        _ROLLERS.move_to_end(key)
    return pm


def render_roller(r_px: int, angle: float, seed: int) -> QPixmap:
    """A ball of radius ``r_px`` that has turned ``angle`` radians, clockwise on screen (rolling
    right turns it forwards), ``2 * r_px + 2`` px square with the ball in the middle. From a small
    cache, so ask again on every frame; the angle is rounded to a step nobody can see."""
    return _roller(max(2, 2 * int(r_px)), float(angle), seed)


@lru_cache(maxsize=32)
def render_roller_shadow(r_px: int) -> QPixmap:
    """The soft shadow a ball of radius ``r_px`` lays on the snow it touches. Draw it before the
    ball, centred on the point where the two meet (``ball.x``, ``ball.y + ball.r``): the ball
    covers the upper half, and what is left leans away from the light."""
    r = max(2, int(r_px))
    w, h = 2 * round(1.25 * r) + 2, 2 * round(0.42 * r) + 2
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.translate(w / 2.0 + 0.12 * r, h / 2.0)
    p.scale(1.1 * r, h / 2.0)
    g = QRadialGradient(QPointF(0, 0), 1.0)
    for at, alpha in ((0.0, 96), (0.35, 66), (0.7, 20), (1.0, 0)):
        g.setColorAt(at, QColor(62, 88, 134, alpha))
    p.setBrush(g)
    p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
    p.end()
    return QPixmap.fromImage(img)


COAL = QColor(42, 46, 58)
TWIG = QColor(98, 72, 54)
CARROT = QColor(238, 128, 44)
SCARF = QColor(206, 58, 62)
SCARF_SHADE = QColor(164, 40, 50)


@lru_cache(maxsize=24)
def render_snowman(body: int, head: int, seed: int) -> QPixmap:
    """Everything a snowman has that his lower ball does not: his head with its face, a scarf over
    the join, coal buttons and two twigs. ``body`` and ``head`` are radii; the picture's middle
    belongs on the middle of the lower ball, which is drawn under it as any other ball is."""
    body, head = max(4, int(body)), max(3, int(head))
    up = head * (1.0 - snow.HEAD_SINK)           # the head's middle above the body's top
    half_w, half_h = math.ceil(1.75 * body) + 2, math.ceil(body + up + head) + 2
    img = QImage(2 * half_w, 2 * half_h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    rng = random.Random(0x5E0 + int(seed))
    way = rng.choice((-1.0, 1.0))                # which way he looks
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.translate(half_w, half_h)
    # Two twigs, each with a fork near the end.
    p.setPen(QPen(TWIG, max(1.2, body * 0.09), Qt.SolidLine, Qt.RoundCap))
    for side in (-1.0, 1.0):
        lift = rng.uniform(0.45, 0.75)
        a = QPointF(side * 0.82 * body, -0.38 * body)
        b = QPointF(side * 1.62 * body, -(0.38 + lift) * body)
        m = a + (b - a) * 0.62
        p.drawLine(a, b)
        p.drawLine(m, m + QPointF(side * 0.34 * body, -0.02 * body))
    p.setPen(Qt.NoPen)
    p.setBrush(COAL)
    dot = max(0.9, body * 0.075)
    for y in (-0.25, 0.12):
        p.drawEllipse(QPointF(way * 0.1 * body, y * body), dot, dot)
    top = -body - up                             # the head's middle
    ball = _roller(2 * head, rng.uniform(-0.5, 0.5), seed)
    p.drawPixmap(QPointF(-ball.width() / 2.0, top - ball.height() / 2.0), ball)
    # The scarf: a band round the neck, bulging down in front, and one end hanging.
    neck, wide = -body + 0.12 * head, 0.72 * head
    tall = max(2.0, 0.34 * head)
    p.setBrush(SCARF_SHADE)
    p.save()
    p.translate(-way * 0.42 * head, neck)
    p.rotate(way * 10.0)
    p.drawRoundedRect(QRectF(-0.17 * head, 0.0, 0.34 * head, 0.8 * head), 1.2, 1.2)
    p.restore()
    p.setBrush(SCARF)
    band = QPainterPath()
    band.moveTo(-wide, neck - 0.6 * tall)
    band.quadTo(0.0, neck + 0.1 * tall, wide, neck - 0.6 * tall)
    band.quadTo(wide * 1.12, neck, wide * 0.96, neck + 0.4 * tall)
    band.quadTo(0.0, neck + 1.2 * tall, -wide * 0.96, neck + 0.4 * tall)
    band.quadTo(-wide * 1.12, neck, -wide, neck - 0.6 * tall)
    p.drawPath(band)
    # His face: two coals, a carrot, and a smile of smaller ones once there is room for it.
    p.setBrush(COAL)
    eye = max(0.9, 0.12 * head)
    for x in (-0.3, 0.3):
        p.drawEllipse(QPointF((x + way * 0.12) * head, top - 0.24 * head), eye, eye)
    if head >= 11:
        for x in (-0.3, -0.1, 0.1, 0.3):
            p.drawEllipse(QPointF((x + way * 0.12) * head, top + (0.46 - 1.4 * x * x) * head),
                          0.5 * eye, 0.5 * eye)
    p.setBrush(CARROT)
    nose = QPainterPath()
    nose.moveTo(way * 0.06 * head, top - 0.1 * head)
    nose.lineTo(way * 0.95 * head, top + 0.1 * head)
    nose.lineTo(way * 0.06 * head, top + 0.18 * head)
    nose.closeSubpath()
    p.drawPath(nose)
    p.end()
    return QPixmap.fromImage(img)


def render_shard(d: int) -> QPixmap:
    """A broken-off icicle, ``d`` px long: a translucent sliver of ice."""
    w = max(3, int(d * 0.35))
    img = QImage(w + 2, d + 2, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    path = QPainterPath()
    cx = (w + 2) / 2.0
    path.moveTo(cx - w / 2.0, 1)
    path.lineTo(cx + w / 2.0, 1)
    path.quadTo(QPointF(cx + w * 0.3, d * 0.6), QPointF(cx, d + 1))
    path.quadTo(QPointF(cx - w * 0.3, d * 0.6), QPointF(cx - w / 2.0, 1))
    g = QLinearGradient(cx - w / 2.0, 0, cx + w / 2.0, 0)
    g.setColorAt(0.0, QColor(ICE_EDGE.red(), ICE_EDGE.green(), ICE_EDGE.blue(), 200))
    g.setColorAt(0.35, QColor(255, 255, 255, 230))
    g.setColorAt(1.0, QColor(150, 180, 220, 170))
    p.fillPath(path, g)
    p.end()
    return QPixmap.fromImage(img)


# --- the windows ---------------------------------------------------------------------------------


class _SnowWindow(QWidget):
    """What every snow window is: click-through from its creation, never focused or activated,
    out of the taskbar and Alt+Tab (``Tool``), not topmost (see the module docstring), and hidden
    from screenshots and screen shares."""

    FLAGS = (Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
             | Qt.WindowTransparentForInput | Qt.NoDropShadowWindowHint)
    #: A play layer's (``takes_input``): the same, but for the one flag Qt would drop its presses
    #: for (see the module docstring).
    PLAY_FLAGS = (Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
                  | Qt.NoDropShadowWindowHint)

    def __init__(self, takes_input: bool = False) -> None:
        self.takes_input = bool(takes_input)
        super().__init__(None, self.PLAY_FLAGS if self.takes_input else self.FLAGS)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.NoFocus)

    def hwnd(self) -> int:
        return int(self.winId())

    def protect(self) -> None:
        """Click-through and capture exclusion, belt and braces: the Qt flag already makes the
        window ``WS_EX_TRANSPARENT``, but a bit set only by hand would be lost when Qt re-creates
        the HWND, and the capture affinity is lost then whatever we do (WP0, plan 1.6). A play
        layer is the exception that takes input, for as long as it exists."""
        # Imported here rather than at the top: guard_overlay is the guard's, and the app only
        # loads it once a guard starts. The snow needs one small function of it, once it shows.
        from guard_overlay import WDA_EXCLUDEFROMCAPTURE, set_display_affinity

        hwnd = self.hwnd()
        win.set_click_through(hwnd, not self.takes_input)
        set_display_affinity(hwnd, WDA_EXCLUDEFROMCAPTURE)

    def showEvent(self, event) -> None:  # noqa: N802
        self.protect()
        super().showEvent(event)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.WinIdChange and self.testAttribute(Qt.WA_WState_Created):
            self.protect()
        return super().event(event)


class DrawnBall:
    """A ball as a strip draws it: its picture and its contact shadow's, and where they go
    (strip-local). Equal to another one if it would paint the same pixels."""

    __slots__ = ("picture", "at", "shadow", "shadow_at")

    def __init__(self, ball: snow.Ball, origin: tuple[int, int]) -> None:
        self.picture = _roller(max(4, round(2.0 * ball.r)), ball.angle, ball.seed)
        self.at = _centred(self.picture, ball.x, ball.y, origin)
        self.shadow = render_roller_shadow(round(ball.r))
        self.shadow_at = _centred(self.shadow, ball.x, ball.y + ball.r, origin)

    def key(self) -> tuple:
        return (self.picture.cacheKey(), self.at.x(), self.at.y(), self.shadow.cacheKey(),
                self.shadow_at.x(), self.shadow_at.y())

    def box(self) -> QRect:
        return QRect(self.at, self.picture.size()) | QRect(self.shadow_at, self.shadow.size())


class DrawnMan(DrawnBall):
    """The rest of a snowman, over the ball he stands on. He casts no shadow of his own."""

    __slots__ = ()

    def __init__(self, man: snow.Snowman, origin: tuple[int, int]) -> None:
        self.picture = render_snowman(round(man.body.r), round(man.r), man.seed)
        self.at = _centred(self.picture, man.x, man.body.y, origin)
        self.shadow, self.shadow_at = QPixmap(), self.at


def _centred(pm: QPixmap, x: float, y: float, origin: tuple[int, int]) -> QPoint:
    """The top-left that puts a picture's middle at ``(x, y)`` on screen. One rule for the strips
    and the flight layers, so a ball does not jump a pixel as it goes from one to the other."""
    return QPoint(round(x - pm.width() / 2.0) - origin[0], round(y - pm.height() / 2.0) - origin[1])


class CapStrip(_SnowWindow):
    """One pile's window: its pre-rendered picture and the balls lying on it, drawn only where
    nothing hides them."""

    def __init__(self) -> None:
        super().__init__()
        self.cap_hwnd = 0
        self.image: QImage | None = None      # an image: update_cap draws into it
        self.balls: list[DrawnBall] = []
        self.region = QRegion()
        self.version = -1

    def set_balls(self, balls: list[DrawnBall]) -> QRect:
        """The balls to draw from now on; returns the box that differs from what is on screen."""
        old, new = {b.key(): b for b in self.balls}, {b.key(): b for b in balls}
        box = QRect()
        for key in old.keys() ^ new.keys():
            box |= (old.get(key) or new[key]).box()
        self.balls = balls
        return box

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.image is None or self.region.isEmpty():
            return
        area = event.rect()
        p = QPainter(self)
        p.setClipRegion(self.region & QRegion(area))
        p.drawImage(area, self.image, area)
        near = [b for b in self.balls if b.box().intersects(area)]
        if near:
            # A shadow falls on the snow only, never on the desktop beside it: onto what is
            # already painted, in proportion to how solid it is.
            p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            for b in near:
                if not b.shadow.isNull():
                    p.drawPixmap(b.shadow_at, b.shadow)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            for b in near:
                p.drawPixmap(b.at, b.picture)
        p.end()


class FlightLayer(_SnowWindow):
    """One monitor's airborne snow, for as long as there is any. Painted only in the boxes the
    model reports; after its first paint it never asks for the whole window.

    With ``on_input`` it is a play layer instead (play mode, see the module docstring): created
    without ``WindowTransparentForInput``, every pixel it paints filled with alpha 1 first so
    every press on its monitor lands on it, and each press, move and release handed to
    ``on_input(kind, button, x, y)`` in screen px. It lives exactly as long as play mode does."""

    def __init__(self, index: int, rect: Rect, chunks: Callable[[], Iterable[snow.Chunk]],
                 sprite: Callable[[snow.Chunk], QPixmap],
                 on_input: Callable[[str, object, float, float], None] | None = None) -> None:
        super().__init__(takes_input=on_input is not None)
        self.index = index
        self.origin = (rect[0], rect[1])
        self._chunks = chunks
        self._sprite = sprite
        self._on_input = on_input
        if on_input is not None:
            self.setCursor(Qt.OpenHandCursor)
            self.setMouseTracking(True)      # an open hand pushes snow with no button held
        self.setGeometry(QRect(rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1]))

    def _pass(self, kind: str, event) -> None:
        if self._on_input is not None:
            # From the layer's own origin rather than globalPosition(): the layer is placed in
            # physical px from the monitor's rectangle, the same frame the chunks are drawn in.
            pos = event.position()
            self._on_input(kind, event.button(), self.origin[0] + pos.x(),
                           self.origin[1] + pos.y())

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._pass("press", event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        self._pass("move", event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._pass("release", event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._on_input is not None:
            self._on_input("leave", Qt.NoButton, 0.0, 0.0)

    def paintEvent(self, event) -> None:  # noqa: N802
        area = event.rect()
        p = QPainter(self)
        if self.takes_input:
            # Only the repainted area: the first paint fills the whole layer, later ones only
            # their box, which the translucent background has just cleared to alpha 0.
            p.fillRect(area, QColor(0, 0, 0, PLAY_FILL_ALPHA))
        for c in self._chunks():
            pm = self._sprite(c)
            at = _centred(pm, c.x, c.y, self.origin)
            if area.intersects(QRect(at, pm.size())):
                p.drawPixmap(at, pm)
        p.end()


# --- the controller ------------------------------------------------------------------------------


class Monitor:
    """What the overlay needs of a monitor: its rectangle, where falling snow stops (the work
    area's bottom, so it lands on the taskbar), its DPI scale, and the ``win_integration``
    record the fullscreen test asks about."""

    __slots__ = ("rect", "floor", "scale", "info")

    def __init__(self, rect: Rect, floor: float, scale: float = 1.0, info=None) -> None:
        self.rect = tuple(int(v) for v in rect)
        self.floor = float(floor)
        self.scale = float(scale)
        self.info = info

    def key(self) -> tuple:
        return (self.rect, self.floor, self.scale)


def desktop_monitors() -> list[Monitor]:
    """The real monitors, from ``win_integration``."""
    out = []
    for m in win.list_monitors():
        scale = win.get_dpi_for_monitor(m) / float(win.DEFAULT_DPI)
        out.append(Monitor(m.rect, m.work_rect[3], scale, m))
    return out


def taskbar_ground(monitor: Rect, bars: Iterable[tuple[Rect, bool]]) -> tuple[Rect, bool] | None:
    """The taskbar along the bottom of a monitor, for snow to lie on: its rectangle as it is when
    out, and whether it is slid away (or on its way) right now. ``None`` with no bar there: one
    down a side or along the top carries no snow. ``bars`` is ``win_integration.list_taskbars``."""
    left, top, right, bottom = monitor
    for (b_left, b_top, b_right, b_bottom), shown in bars:
        tall = b_bottom - b_top
        if (b_left < left - 2 or b_right > right + 2 or b_right - b_left < (right - left) / 2
                or not (top + bottom) / 2 < b_top < bottom or not 0 < tall < (bottom - top) / 3):
            continue
        out = bottom - tall
        return ((b_left, out, b_right, bottom), not shown or b_top > out + 2)
    return None


def foreground_fullscreen(monitor: Monitor) -> bool:
    """``win_integration.is_fullscreen_on_monitor``: the foreground window covers it. The stack
    pass has its own test for any other window that does (``StackSync.fullscreen``)."""
    return monitor.info is not None and win.is_fullscreen_on_monitor(monitor.info)


class SnowOverlay(QObject):
    """The snow on screen: one :class:`snow.SnowField`, its strips and its flight layers, and the
    timers that drive them. ``main`` decides *whether* there is snow and in what state
    (:meth:`set_state`); this decides everything else.

    Every outside source is injectable, for ``tests/smoke_snow_overlay.py``: the window stack,
    the monitors, the taskbars, the fullscreen test, the cursor and the clock. With monitors of
    its own but no ``taskbars`` there are none: a made-up desktop has only what it is given."""

    #: Emitted once, the first time a pile is actually on screen (for the one-time toast).
    appeared = Signal()
    #: Play mode ended, for whatever reason (a word or two, for the log).
    play_ended = Signal(str)

    def __init__(self, *, stack: Callable[[], list | None] = win.list_window_stack,
                 monitors: Callable[[], list[Monitor]] = desktop_monitors,
                 fullscreen: Callable[[Monitor], bool] = foreground_fullscreen,
                 cursor: Callable[[], tuple[int, int]] = win.get_cursor_pos,
                 glance: Callable[[], object] = win.foreground_glance,
                 taskbars: Callable[[], list] | None = None,
                 watch: Callable = win.watch_foreground,
                 clock: Callable[[], float] = time.monotonic,
                 rng: random.Random | None = None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._stack_source = stack
        self._monitor_source = monitors
        self._fullscreen_test = fullscreen
        self._cursor = cursor
        self._glance = glance
        if taskbars is None:
            taskbars = win.list_taskbars if monitors is desktop_monitors else list
        self._taskbar_source = taskbars
        self._watch = watch
        self._unwatch: Callable[[], None] | None = None   # while a taskbar's snow shows
        self._clock = clock
        self._rng = rng
        self.field: snow.SnowField | None = None
        self.monitors: list[Monitor] = []
        self.strips: dict[int, CapStrip] = {}
        self._spare: list[CapStrip] = []
        self.flights: dict[int, FlightLayer] = {}
        self._sprites: dict[tuple[str, int], QPixmap] = {}
        self.fullscreen: set[int] = set()
        self._front: tuple | None = None
        self._order: dict[int, int] = {}
        self._near_until = 0.0
        self._snowman_due = False
        self._seen_pointer: tuple | None = None   # where the pointer was at the last look
        self._appeared = False
        #: The poll's back-off (``STACK_SETTLE_PASSES``): full passes in a row that changed
        #: nothing, ticks skipped since the last full pass, and what the last one glanced at.
        self._quiet_passes = 0
        self._skipped = 0
        self._last_glance: tuple | None = None
        #: Counters for tests/snow_rate.py and the suite: ticks of the poll, and full passes.
        self.ticks = 0
        self.passes = 0
        #: Piles changed mid-flight but not re-rendered yet (``RENDER_GAP_MS``), and when each
        #: pile was last rendered.
        self._stale: set[int] = set()
        self._rendered_at: dict[int, float] = {}
        #: The animation stays on at least until then (``PUSH_LINGER_MS``).
        self._push_until = 0.0
        #: Piles a ball just left for a flight layer made that very tick: wiped on the next one.
        self._wipe_next: set[int] = set()
        #: Every strip to be re-fitted on the next pass: the snow is coming back from hidden.
        self._refit_all = False
        #: What Nib will react to (WP5): where snow landed (``where == "nib"`` on him) and the
        #: brushes and flicks, newest last. Bounded, in case nothing collects them.
        self.landed: deque[snow.Landing] = deque(maxlen=LANDINGS_KEPT)
        self.gestures: deque[snow.Gesture] = deque(maxlen=LANDINGS_KEPT)
        # The state main hands in (set_state).
        self.active = False
        self.hidden = False
        self.frozen = False
        self.growing = True
        self.on_battery = False
        #: Play mode (WP6): on while the play layers are up, and when it has to be over by.
        self.playing = False
        self._play_deadline = 0.0

        self.play_timer = QTimer(self)
        self.play_timer.setSingleShot(True)
        self.play_timer.setInterval(PLAY_MS)
        self.play_timer.timeout.connect(lambda: self.end_play("time's up"))
        self.stack_timer = QTimer(self)
        self.stack_timer.setInterval(STACK_POLL_MS)
        self.stack_timer.timeout.connect(self._on_stack_timer)
        self.anim_timer = QTimer(self)
        self.anim_timer.setTimerType(Qt.PreciseTimer)
        self.anim_timer.setInterval(snow.SnowField.frame_ms(False))
        self.anim_timer.timeout.connect(self._tick_anim)
        self.pointer_timer = QTimer(self)
        self.pointer_timer.setTimerType(Qt.PreciseTimer)
        self.pointer_timer.setInterval(POINTER_POLL_MS)
        self.pointer_timer.timeout.connect(self._tick_pointer)
        self.linger_timer = QTimer(self)
        self.linger_timer.setSingleShot(True)
        self.linger_timer.setInterval(FLIGHT_LINGER_MS)
        self.linger_timer.timeout.connect(self._close_flights)

    # --- state -----------------------------------------------------------------------------

    @property
    def showing(self) -> bool:
        return self.active and not self.hidden

    def _now_ms(self) -> float:
        return self._clock() * 1000.0

    def set_state(self, *, active: bool, hidden: bool = False, frozen: bool = False,
                  growing: bool = True, on_battery: bool = False) -> None:
        """``active``: snow at all (the setting, the date, not switched off for today).
        ``hidden``: every window off the screen and every timer stopped (snoozed, a guard).
        ``frozen``: piles shown, but no growth and no brushing (focus, paused, ghost mode).
        ``growing``: the piles may grow (not on battery). ``on_battery``: animate at
        ``snow.FPS_BATTERY``. Cheap to call with nothing changed: ``main`` calls it on its
        700 ms poll."""
        was_showing = self.showing
        self.active, self.hidden = bool(active), bool(hidden)
        self.frozen, self.on_battery = bool(frozen), bool(on_battery)
        self.growing = bool(growing) and not self.frozen
        if self.playing and (not self.showing or self.frozen):
            # A snooze, a guard, "off for today", focus, pause, ghost mode: none of them leave
            # the screen taking clicks for the rest of the half minute.
            self.end_play("snow hidden" if not self.showing else "snow frozen")
        frame = snow.SnowField.frame_ms(self.on_battery)
        if self.anim_timer.interval() != frame:
            self.anim_timer.setInterval(frame)
        if not self.active:
            if self.field is not None or self.strips or self._spare:
                self._teardown()
            return
        if self.field is None:
            self.field = snow.SnowField(rng=self._rng)
        if self.frozen or not self.showing:
            self.pointer_timer.stop()
            self.field.lift()       # whatever the hand was pushing, it no longer is
        if not self.showing:
            if was_showing:
                self._hide_all()
            return
        if not was_showing:
            self._refit_all = True
            self._quiet_passes = 0
            self.stack_timer.start()
            self._tick_stack()
            if self.field is not None and self._moving():
                self._start_anim()

    def set_nib(self, rect: Rect | None) -> None:
        """Nib's rectangle (or ``None`` while he is hidden): snow falling through it lands on him
        (:attr:`landed`, ``where == "nib"``), and balls stop at his feet."""
        field = self.field
        if field is None:
            return
        field.set_nib(rect)

    def set_perch(self, hwnd: int, span: tuple[float, float] | None) -> None:
        """Nib stands on window ``hwnd`` with his feet between ``span``'s two x, or on none
        (``hwnd`` 0): balls on that pile stop there. The snow under him stays as it is, behind
        him (:meth:`snow.SnowField.set_dent`), so this redraws nothing. Called on every tick of
        his. Only for windows: where he is on a taskbar comes from :meth:`set_nib`."""
        if self.field is not None:
            self.field.set_dent(*((hwnd, span) if hwnd > 0 else (0, None)))

    def fullness(self, hwnd: int) -> float:
        """How full window ``hwnd``'s pile is, 0..1 (more with snow thrown on): is he standing
        on a snowy window?"""
        return self.field.fullness(hwnd) if self.field is not None else 0.0

    def _playable(self) -> bool:
        """May Nib do anything with the snow: it shows, and is not frozen."""
        return self.field is not None and self.showing and not self.frozen

    def nib_push(self, hwnd: int, x: float, direction: int) -> bool:
        """Nib starts a small ball rolling from his feet along pile ``hwnd`` (a window, or
        ``snow.ground_key(monitor)``), ``x`` his middle: :meth:`snow.SnowField.nib_push`."""
        if not self._playable() or not self.field.nib_push(hwnd, x, direction, self._now_ms()):
            return False
        self._quiet_passes = 0
        self._start_anim()
        return True

    def kick(self, ball_id: int, direction: int) -> bool:
        """Nib kicks the ball that rolled up to him (``Landing.ball``) off to the right (above 0)
        or the left: :meth:`snow.SnowField.kick`."""
        if not self._playable() or not self.field.kick(ball_id, direction, self._now_ms()):
            return False
        self._quiet_passes = 0
        self._start_anim()
        return True

    def take_snowman(self) -> bool:
        """Has a snowman been built since the last call? Where: the last of ``field.snowmen``."""
        due, self._snowman_due = self._snowman_due, False
        return due

    def puff(self, x: float, y: float, half_width: float = 0.0) -> bool:
        """A little snow kicked up from his feet (``(x, y)`` his middle on the line his soles
        stand on, the lumps starting ``half_width`` either side), sized for that monitor's DPI.
        Only while the snow shows, is not frozen, and not on a monitor whose snow a fullscreen app
        hides."""
        if self.field is None or not self.showing or self.frozen:
            return False
        if self._blocked_monitor(x, y):
            return False
        scale = next((m.scale for m in self.monitors
                      if m.rect[0] <= x < m.rect[2] and m.rect[1] <= y < m.rect[3]), 1.0)
        self.field.puff(x, y, self._now_ms(), scale, half_width)
        self._quiet_passes = 0
        self._start_anim()
        return True

    def take_landed(self) -> list[snow.Landing]:
        out = list(self.landed)
        self.landed.clear()
        return out

    def take_gestures(self) -> list[snow.Gesture]:
        out = list(self.gestures)
        self.gestures.clear()
        return out

    def shutdown(self) -> None:
        self.active = False
        self._teardown()

    def _teardown(self) -> None:
        """No snow at all: every timer stopped and every window gone, so it costs nothing."""
        self.end_play("snow off")
        for t in (self.stack_timer, self.anim_timer, self.pointer_timer, self.linger_timer):
            t.stop()
        self._close_flights()
        self._watch_front(False)
        for strip in list(self.strips.values()) + self._spare:
            strip.hide()
            strip.deleteLater()
        self.strips.clear()
        self._spare.clear()
        self._wipe_next.clear()
        self.field = None
        self.monitors = []
        self._snowman_due = False
        self._front = None
        self.fullscreen = set()

    def _hide_all(self) -> None:
        """Hidden, not empty (plan section 0 rule 5): the piles keep their snow, every window
        is off the screen and every timer is stopped."""
        self.end_play("snow hidden")
        self._push_until = 0.0
        for t in (self.stack_timer, self.anim_timer, self.pointer_timer, self.linger_timer):
            t.stop()
        self._close_flights()
        for strip in self.strips.values():
            strip.hide()
        self._watch_front(False)
        self._front = None

    # --- the 2 Hz tick ---------------------------------------------------------------------

    def _refresh_monitors(self) -> None:
        mons = self._monitor_source()
        if not mons:
            return
        if [m.key() for m in mons] != [m.key() for m in self.monitors]:
            self.field.set_monitors([m.rect for m in mons], [m.floor for m in mons],
                                    [m.scale for m in mons])
            self.end_play("monitors changed")
            self._close_flights()   # a layer is the size of its monitor
        self.monitors = mons
        bars = self._taskbar_source()
        grounds = [taskbar_ground(m.rect, bars) for m in mons]
        self.field.set_ground([g and g[0] for g in grounds], self._now_ms(),
                              away=[idx for idx, g in enumerate(grounds) if g and g[1]])

    def _look(self) -> tuple:
        """What a backed-off tick glances at: the foreground window and its rectangle, and the
        pointer. A window clicked to the front, opened, closed, dragged, snapped or made
        fullscreen changes the first; the pointer catches a drag of a background window; and the
        taskbars slide in and out."""
        return (self._glance(), tuple(self._cursor()), tuple(self._taskbar_source()))

    def _on_stack_timer(self) -> None:
        """The poll's tick: a full pass, unless it has backed off (``STACK_SETTLE_PASSES``) and
        neither the glance nor the clock says it is time for one."""
        self.ticks += 1
        if self.playing and self._now_ms() >= self._play_deadline + PLAY_GRACE_MS:
            # The single-shot timer should have ended it already; this is in case it never did.
            self.end_play("time's up")
        if (self._quiet_passes >= STACK_SETTLE_PASSES and self._skipped < STACK_IDLE_EVERY - 1
                and self.field is not None and self.showing):
            if self._look() == self._last_glance:
                self._skipped += 1
                return
        self._tick_stack()

    def _tick_stack(self) -> None:
        """One full pass: the window stack, the model's sync, growth, the strips, the near check.
        Called directly, it always runs; the timer goes through :meth:`_on_stack_timer`."""
        field = self.field
        if field is None or not self.showing:
            self.stack_timer.stop()
            return
        self.passes += 1
        self._skipped = 0
        self._last_glance = self._look()
        now = self._now_ms()
        self._refresh_monitors()
        stack = self._stack_source()
        front, own = None, []
        if stack is not None:
            own = self._own_windows()
            # What is at the front comes from the real stack: an own window always heads the one
            # handed to sync, so with Settings open the front would never change again. Our own
            # windows coming or going counts as a change too: they start above the strips.
            front = (next((int(entry[0]) for entry in stack if not entry[3]), 0),
                     tuple(int(entry[0]) for entry in own))
            stack = own + list(stack)
        sync = field.sync(stack, now, over=[entry[0] for entry in own])
        fullscreen = set(sync.fullscreen)
        fullscreen.update(idx for idx, mon in enumerate(self.monitors)
                          if self._fullscreen_test(mon))
        refit = fullscreen != self.fullscreen or self._refit_all
        self._refit_all = False
        self.fullscreen = fullscreen
        if self.playing and any(self._is_play_layer(idx) for idx in fullscreen):
            # A game or a video went fullscreen over a play layer: play is over everywhere.
            self.end_play("fullscreen")
        for idx in fullscreen:
            self._close_flight(idx)
        if stack is not None:
            self._order = {int(entry[0]): k for k, entry in enumerate(stack)}
        for cap in field.caps.values() if fullscreen else ():
            if self.monitor_of(cap) in fullscreen:
                # Behind a fullscreen app it is hidden entirely (plan 1.4), growth included:
                # its schedule is held a period ahead, so it carries on from there afterwards.
                cap.next_grow_ms = max(cap.next_grow_ms, now + snow.GROWTH_STEP_MS)
                cap.next_icicle_ms = max(cap.next_icicle_ms, now + snow.ICICLE_STEP_MS)
        grown = field.grow(now) if self.growing else set()

        for hwnd in sync.removed:
            self._release(hwnd)
        render = sync.caps | grown | (self._stale & field.caps.keys())
        self._stale.clear()
        placed = sync.caps | sync.moved | sync.clipped
        for hwnd in list(field.caps):
            if (hwnd in render | sync.melted and hwnd not in placed and not refit
                    and hwnd in self.strips):
                self._update(hwnd, pile=hwnd in render)      # it only grew: redraw what did
            elif (hwnd in render or hwnd in sync.moved or hwnd in sync.clipped or refit
                    or hwnd not in self.strips):
                self._refresh(hwnd, render=hwnd in render)
        raised = False
        if front is not None:
            if front != self._front:
                # The window at the front changed: something was clicked to the front, and it
                # may have risen over strips it used to be under. They go back to the top of the
                # normal band, back-most first, so the front window's pile ends up on top.
                self._front = front
                self._raise_strips()
                raised = True
        self._watch_front(any(hwnd < 0 and strip.isVisible()
                              for hwnd, strip in self.strips.items()))
        if sync.chunks or self._moving():
            self._start_anim()
        self._check_near(now)
        # Growth is not a change for the back-off: it is the snow's own, on its own schedule,
        # and thirty growing piles would otherwise keep the poll at full rate for 20 minutes.
        settled = (stack is not None and not sync and not refit and not raised
                   and not self._moving() and not self.pointer_timer.isActive())
        self._quiet_passes = self._quiet_passes + 1 if settled else 0

    def _watch_front(self, on: bool) -> None:
        """Hear of every new front window while a taskbar's snow shows (the module docstring)."""
        if on and self._unwatch is None:
            self._unwatch = self._watch(self._on_front) or (lambda: None)
        elif not on and self._unwatch is not None:
            self._unwatch()
            self._unwatch = None

    def _on_front(self) -> None:
        # Not here: this comes in the middle of whatever Qt was doing.
        self._quiet_passes = 0
        QTimer.singleShot(0, self, self._raise_ground)
        # Some windows raise themselves once more just after they were made the front one.
        QTimer.singleShot(FRONT_AGAIN_MS, self, self._raise_ground)

    def _raise_ground(self) -> None:
        for hwnd, strip in self.strips.items():
            if hwnd < 0 and strip.isVisible():
                strip.raise_()
        for layer in self.flights.values():
            layer.raise_()

    def _raise_strips(self) -> None:
        # The taskbar's (keys below 0) last, in front of the others: it lies in front of them all.
        shown = [(self._order.get(h, 1 << 30) if h > 0 else -1, strip)
                 for h, strip in self.strips.items() if strip.isVisible()]
        for _k, strip in sorted(shown, key=lambda kv: -kv[0]):
            strip.raise_()
        # Snow in the air passes in front of every pile, not behind the ones just raised.
        for layer in self.flights.values():
            layer.raise_()

    @staticmethod
    def _own_windows() -> list[tuple[int, Rect, bool, bool]]:
        """Nib's own ordinary windows (Settings, a file dialog, a message box), as stack entries
        in front of everything. ``list_window_stack`` leaves this process out, but these sit in
        the same band as the strips, so a strip raised to the top of it would paint snow over
        them. Marked maximised, so they hide the piles under them but never carry one; his
        topmost windows (the mascot, the bubble, the wheel) are above every strip anyway."""
        out = []
        for widget in QApplication.topLevelWidgets():
            if (not widget.isVisible() or isinstance(widget, _SnowWindow)
                    or widget.windowFlags() & Qt.WindowStaysOnTopHint
                    or widget.windowType() in (Qt.Popup, Qt.ToolTip)):
                continue
            g = widget.frameGeometry()
            if g.width() > 0 and g.height() > 0:
                out.append((int(widget.winId()), (g.left(), g.top(), g.left() + g.width(),
                                                  g.top() + g.height()), True, False))
        return out

    # --- strips ----------------------------------------------------------------------------

    def monitor_of(self, cap: snow.Cap) -> int:
        """The monitor a pile is on: the one holding most of its window's top edge (the model's
        rule), or -1."""
        left, top, right, _bottom = cap.rect
        best, best_w = -1, 0
        for idx, mon in enumerate(self.monitors):
            m_left, m_top, m_right, m_bottom = mon.rect
            if m_top <= top < m_bottom:
                width = min(right, m_right) - max(left, m_left)
                if width > best_w:
                    best, best_w = idx, width
        return best

    def _release(self, hwnd: int) -> None:
        self._stale.discard(hwnd)
        self._rendered_at.pop(hwnd, None)
        strip = self.strips.pop(hwnd, None)
        if strip is not None:
            strip.hide()
            strip.image, strip.version, strip.cap_hwnd = None, -1, 0
            strip.balls = []
            self._spare.append(strip)

    def _refresh(self, hwnd: int, render: bool) -> None:
        """Bring one pile's strip up to date: its picture (redrawn when ``render`` or when its
        version moved on), its balls, its place and size, its clip, and whether it shows at
        all."""
        cap = self.field.caps[hwnd]
        strip = self.strips.get(hwnd)
        if strip is None:
            strip = self._spare.pop() if self._spare else CapStrip()
            strip.cap_hwnd = hwnd
            self.strips[hwnd] = strip
        ext = cap.extent()
        region = QRegion()
        for left, top, right, bottom in snow.clip(ext, cap.occluders):
            region += QRect(left - ext[0], top - ext[1], right - left, bottom - top)
        strip.region = region
        if not self._shows(cap, strip):
            strip.hide()
            strip.balls = []
            return
        if render or strip.image is None or strip.version != cap.version:
            self._render(strip, cap)
        strip.set_balls(self._lying(cap))
        geometry = QRect(ext[0], ext[1], ext[2] - ext[0], ext[3] - ext[1])
        if strip.geometry() != geometry:
            strip.setGeometry(geometry)
        if strip.isVisible():
            # Synchronous (~0.5 ms, plan 1.6), so a strip the same pass then raises never shows
            # its old clip over the window that came to the front.
            strip.repaint()
        else:
            strip.show()
            if not self._appeared:
                self._appeared = True
                self.appeared.emit()

    def _shows(self, cap: snow.Cap, strip: CapStrip) -> bool:
        """Is there anything of this pile to see: snow or a ball, not all behind other windows,
        and not on a monitor a fullscreen app has?"""
        return (self.showing and (cap.mass > 0.0 or bool(self.field.balls_on(cap.hwnd)))
                and not strip.region.isEmpty() and self.monitor_of(cap) not in self.fullscreen)

    def _lying(self, cap: snow.Cap) -> list[DrawnBall]:
        """The balls on a pile, as its strip draws them, and what makes some of them snowmen."""
        origin = cap.extent()[:2]
        return ([DrawnBall(ball, origin) for ball in self.field.balls_on(cap.hwnd)]
                + [DrawnMan(man, origin) for man in self.field.snowmen if man.key == cap.hwnd])

    def _render(self, strip: CapStrip, cap: snow.Cap) -> QRect:
        """Redraw what changed of a pile's picture; returns the box of it, strip-local."""
        left, top, right, bottom = cap.extent()
        span, whole = cap.take_dirty(), QRect(0, 0, right - left, bottom - top)
        if strip.image is None or strip.image.size() != whole.size():
            strip.image, box = render_cap(cap), whole
        else:
            tiles = _tiles_for(cap, span)
            box = QRect()
            if tiles is not None:
                strip.image = update_cap(strip.image, cap, span)
                box = whole & QRect(tiles[0] * TILE_PX, _pile_top(cap),
                                    (tiles[1] - tiles[0] + 1) * TILE_PX, whole.height())
        strip.version = cap.version
        self._rendered_at[cap.hwnd] = self._now_ms()
        self._stale.discard(cap.hwnd)
        return box

    def _update(self, hwnd: int, pile: bool = True) -> None:
        """The snow or a ball on a pile changed, and nothing else (its window is where it was, and
        so is everything in front of it): repaint just the box that did. ``pile`` false: only the
        balls, over the pile's last picture."""
        cap, strip = self.field.caps[hwnd], self.strips.get(hwnd)
        if (strip is None or strip.image is None or not strip.isVisible()
                or not self._shows(cap, strip)):
            self._refresh(hwnd, render=pile)
            return
        box = strip.set_balls(self._lying(cap))
        if pile:
            box |= self._render(strip, cap)
        if not box.isEmpty():
            strip.repaint(box)

    # --- the pointer -----------------------------------------------------------------------

    def _near(self, x: float, y: float) -> bool:
        """Near a pile that is on screen: not one behind a fullscreen app (plan 1.4, hidden
        entirely), and not with the pointer where it cannot brush (:meth:`_blocked`)."""
        if self._blocked(x, y):
            return False
        margin = NEAR_MARGIN_PX * max([m.scale for m in self.monitors] or [1.0])
        for cap in self.field.caps.values():
            left, top, right, bottom = cap.extent()
            if (left - margin <= x < right + margin and top - margin <= y < bottom + margin
                    and self.monitor_of(cap) not in self.fullscreen):
                return True
        return False

    def _blocked(self, x: float, y: float) -> bool:
        """The pointer cannot brush here: it is over a window of Nib's, or on a monitor whose
        snow a fullscreen app hides."""
        return self._blocked_monitor(x, y) or self._over_own(x, y)

    def _blocked_monitor(self, x: float, y: float) -> bool:
        """On a monitor whose snow a fullscreen app hides."""
        for idx in self.fullscreen:
            if 0 <= idx < len(self.monitors):
                left, top, right, bottom = self.monitors[idx].rect
                if left <= x < right and top <= y < bottom:
                    return True
        return False

    @staticmethod
    def _over_own(x: float, y: float) -> bool:
        """Over one of Nib's topmost windows (the mascot, his bubble, the wheel, a toast, the
        focus timer): above every strip, so the snow under them is not there to brush. The
        sync stack never has them (``list_window_stack`` leaves this process out, and
        :meth:`_own_windows` only adds his ordinary ones)."""
        point = QPoint(int(x), int(y))
        for widget in QApplication.topLevelWidgets():
            if (widget.isVisible() and not isinstance(widget, _SnowWindow)
                    and (widget.windowFlags() & Qt.WindowStaysOnTopHint
                         or widget.windowType() in (Qt.Popup, Qt.ToolTip))
                    and widget.frameGeometry().contains(point)):
                return True
        return False

    def _check_near(self, now: float) -> None:
        """From the 2 Hz tick: sample the cursor quickly only while it is near a pile and has
        moved since the last look. A pointer resting near a window's top edge would otherwise be
        sampled at 60 Hz for as long as it rests there, and keep the poll from backing off; one
        that starts moving is picked up on the next tick, as one arriving from afar always was."""
        if self.frozen or self.playing or self.field is None or not self.field.caps:
            # In play mode the press, drag and let go are the gesture: no brushing on top.
            return
        x, y = self._cursor()
        moved, self._seen_pointer = (x, y) != self._seen_pointer, (x, y)
        if moved and self._near(x, y):
            self._near_until = now + NEAR_LINGER_MS
            if not self.pointer_timer.isActive():
                self.pointer_timer.start()

    def _tick_pointer(self) -> None:
        field = self.field
        if field is None or not self.showing or self.frozen or self.playing:
            self.pointer_timer.stop()
            return
        now = self._now_ms()
        x, y = self._cursor()
        if self._blocked(x, y):
            # Not fed while over hidden or covered snow, and the movement broken there, so a
            # fast pass across Nib or a game's monitor never brushes what nobody can see.
            field.lift()
        elif field.pointer(x, y, now):
            self._push_until = now + PUSH_LINGER_MS
            self._start_anim()
        moved, self._seen_pointer = (x, y) != self._seen_pointer, (x, y)
        if moved and self._near(x, y):
            self._near_until = now + (PUSH_REST_MS if field.pushing else NEAR_LINGER_MS)
        elif now >= self._near_until:
            # Gone from every pile, or resting near one, for NEAR_LINGER_MS (PUSH_REST_MS).
            self.pointer_timer.stop()

    # --- the flight ------------------------------------------------------------------------

    def _moving(self) -> bool:
        """Does any snow move by itself: in the air, or a ball on a pile?"""
        return self.field.airborne or self.field.rolling

    def _start_anim(self) -> None:
        self.linger_timer.stop()
        if not self.anim_timer.isActive():
            self.anim_timer.start()

    def _tick_anim(self) -> None:
        field = self.field
        if field is None or not self.showing:
            self.anim_timer.stop()
            return
        now = self._now_ms()
        changes = field.step(now)
        for hwnd in changes.removed:
            self._release(hwnd)
        self._stale |= changes.caps
        self._stale &= field.caps.keys()
        for hwnd in changes.moved & field.caps.keys():
            self._refresh(hwnd, render=True)
        # A ball changing hands between a strip and the flight layer is drawn where it goes before
        # it is wiped where it was, so no frame can catch it in neither: the piles one came down
        # on first, then the flight, then the piles they left.
        rolled = (changes.balls_moved - changes.moved) & field.caps.keys()
        caught = {hit.hwnd for hit in changes.landed
                  if hit.kind == "ball" and hit.where == "cap"} & rolled
        for hwnd in caught:
            self._update(hwnd, pile=self._due(hwnd, now, live=True))
        wipe, self._wipe_next = self._wipe_next & field.caps.keys(), set()
        layers = len(self.flights)
        for idx, boxes in changes.boxes.items():
            layer = self._flight(idx)
            if layer is None:
                continue
            ox, oy = layer.origin
            # One synchronous repaint per box, deliberately not update(): Qt would merge the boxes
            # into one region, and Windows flushes a region's whole bounding box - two bursts at
            # opposite ends of a monitor would cost a full-monitor flush (as in guard_overlay).
            for left, top, right, bottom in boxes:
                layer.repaint(QRect(left - ox, top - oy, right - left, bottom - top))
        if len(self.flights) > layers:
            # A layer made just now is not on the desktop until Windows has composed it once (seen
            # on screen: the ball was gone for a frame), so the strip keeps its picture of the ball
            # for that one frame.
            self._wipe_next = {hwnd for hwnd in rolled - caught if hwnd in self.strips
                               and len(field.balls_on(hwnd)) < len(self.strips[hwnd].balls)}
        rolled |= wipe
        live = rolled | ({field.pushing} & field.caps.keys())
        for hwnd in (live | self._stale) - caught - self._wipe_next:
            pile = self._due(hwnd, now, live=hwnd in live)
            if pile or hwnd in rolled:
                self._update(hwnd, pile)
        self._snowman_due |= changes.snowman
        self.landed.extend(changes.landed)
        self.gestures.extend(changes.gestures)
        if not self._moving() and now >= self._push_until and not self._wipe_next:
            for hwnd in list(self._stale):     # the last change of the flight, drawn now
                self._update(hwnd)
            self.anim_timer.stop()
            if self.flights and not self.playing:
                # Not in play mode: the play layers are the input surface, and live exactly as
                # long as it does (end_play closes them).
                self.linger_timer.start()

    def _due(self, hwnd: int, now: float, live: bool) -> bool:
        """Should a pile's picture be redrawn on this frame? Only if it changed; then at once if it
        is ``live`` and little of it did (``LIVE_SPAN_PX``), else every ``RENDER_GAP_MS``."""
        if hwnd not in self._stale:
            return False
        cap = self.field.caps[hwnd]
        if live and cap.dirty is not None:
            if (cap.dirty[1] - cap.dirty[0]) * cap.col <= LIVE_SPAN_PX * cap.scale:
                return True
        return now - self._rendered_at.get(hwnd, -RENDER_GAP_MS) >= RENDER_GAP_MS

    def _flight(self, idx: int) -> FlightLayer | None:
        """Monitor ``idx``'s flight layer, created now if it is not there - but never on a monitor
        a fullscreen app has (plan section 5: it could cost the game its direct path to the
        display). Chunks over such a monitor still fly and land; they are just not drawn."""
        layer = self.flights.get(idx)
        if layer is not None:
            return layer
        if idx in self.fullscreen or not 0 <= idx < len(self.monitors) or not self.showing:
            return None
        layer = FlightLayer(idx, self.monitors[idx].rect, self._chunks_on, self._sprite)
        self.flights[idx] = layer
        layer.show()
        return layer

    def _chunks_on(self) -> list[snow.Chunk]:
        if self.field is None:
            return []
        out = list(self.field.chunks)
        if self.field.ball is not None:
            out.append(self.field.ball)     # the snowball in your hand, drawn last: on top
        return out

    def _sprite(self, chunk: snow.Chunk) -> QPixmap:
        if chunk.kind == "ball":
            # The same picture a strip draws it with, turning as it falls.
            return _roller(max(4, round(chunk.size)), chunk.angle, chunk.seed)
        d = max(3, int(round(chunk.size)))
        key = (chunk.kind, d)
        pm = self._sprites.get(key)
        if pm is None:
            if chunk.kind == "shard":
                pm = render_shard(d)
            else:
                pm = render_lump(d, seed=d)
            self._sprites[key] = pm
        return pm

    def _close_flight(self, idx: int) -> None:
        layer = self.flights.pop(idx, None)
        if layer is not None:
            if layer.takes_input:
                # Belt and braces: hiding it is what stops it taking clicks, but it goes back
                # to click-through first, so not even the moment before the hide takes one.
                win.set_click_through(layer.hwnd(), True)
            layer.hide()
            layer.deleteLater()

    def _is_play_layer(self, idx: int) -> bool:
        layer = self.flights.get(idx)
        return layer is not None and layer.takes_input

    # --- play mode (WP6) -------------------------------------------------------------------

    def play_blocker(self) -> str:
        """Why play mode cannot start right now, or "": ``"off"`` (no snow at all),
        ``"hidden"`` (snoozed, a guard), ``"frozen"`` (focus, paused, ghost mode), ``"empty"``
        (no pile on screen to scoop from) or ``"fullscreen"`` (every monitor has a fullscreen
        app, or the only piles are behind one)."""
        if not self.active or self.field is None:
            return "off"
        if not self.showing:
            return "hidden"
        if self.frozen:
            return "frozen"
        if not self.monitors or all(idx in self.fullscreen for idx in range(len(self.monitors))):
            return "fullscreen"
        if not any(strip.isVisible() for strip in self.strips.values()):
            covered = any(cap.mass > 0.0 and self.monitor_of(cap) in self.fullscreen
                          for cap in self.field.caps.values())
            return "fullscreen" if covered else "empty"
        if not self.field.can_scoop():
            return "empty"          # only a dusting so far: nothing a press could scoop
        return ""

    def start_play(self) -> bool:
        """Play in the snow for ``PLAY_MS``: a play layer on every monitor without a fullscreen
        app, taking the presses (see the module docstring). Returns whether it started; already
        playing counts. Every way out goes through :meth:`end_play`."""
        if self.playing:
            return True
        if self.play_blocker():
            return False
        self.pointer_timer.stop()
        self.field.lift()
        # Any ordinary flight layer makes way: the play layer draws the same snow, and two
        # layers on one monitor would draw it twice.
        self._close_flights()
        self.playing = True
        self._play_deadline = self._now_ms() + PLAY_MS
        for idx, mon in enumerate(self.monitors):
            if idx in self.fullscreen:
                continue
            layer = FlightLayer(idx, mon.rect, self._chunks_on, self._sprite,
                                on_input=self._play_input)
            self.flights[idx] = layer
            layer.show()
        if not self.flights:
            self.playing = False
            return False
        self.play_timer.start()
        if self._moving():
            self._start_anim()
        return True

    def end_play(self, reason: str = "stopped") -> bool:
        """Play mode is over: the timer stopped, a snowball still in your hand dropped where it
        is, and every play layer gone - so nothing of the snow's takes a click any more. Snow
        still in the air flies on, on a fresh click-through layer. Safe to call at any time;
        returns whether it was playing."""
        if not self.playing:
            return False
        self.playing = False
        self.play_timer.stop()
        for idx in [i for i in self.flights if self._is_play_layer(i)]:
            self._close_flight(idx)
        if self.field is not None:
            self.field.drop_ball(self._now_ms())
            self.field.lift()
            if self._moving() and self.showing:
                self._start_anim()
        log.info("play in the snow over: %s", reason)
        self.play_ended.emit(reason)
        return True

    def _play_input(self, kind: str, button, x: float, y: float) -> None:
        """A press, move, release or "leave" on a play layer, in screen px. Right-click ends play;
        a left press on a pile scoops a snowball, a drag carries it, letting go throws it. A press
        on a ball lying there takes hold of that instead - and lifts it, if the hand goes up; let go
        gently on top of another it makes a snowman - and a hand with nothing in it pushes the
        snow it moves slowly through, button or no button."""
        field = self.field
        if not self.playing or field is None:
            return
        if kind == "press" and button == Qt.RightButton:
            self.end_play("right-click")
            return
        now = self._now_ms()
        if kind == "press" and button == Qt.LeftButton:
            if self._blocked_monitor(x, y):
                return
            if field.grab(x, y, now):
                if field.ball is not None:           # a snowman's head
                    self._took_up()
                self._play_cursor()
                return
            if not field.scoop(x, y, now):
                return
            field.lift()
            self._play_cursor()
            hwnd = field.ball.source
            if hwnd in field.caps:
                self._update(hwnd)                   # the pile is smaller now, at once
            self._repaint_box(field.ball_rect())
            if field.airborne:                       # an icicle that lost its hold
                self._start_anim()
        elif kind == "move":
            if field.ball is None:
                if self._blocked(x, y):
                    field.lift()
                elif field.pointer(x, y, now, swipe=False):
                    self._quiet_passes = 0
                    self._push_until = now + PUSH_LINGER_MS
                    self._start_anim()
                    if field.ball is not None:       # it lifted the ball it had hold of
                        self._took_up()
                self._play_cursor()
                return
            before = field.ball_rect()
            field.carry(x, y, now)
            self._repaint_box(before)
            self._repaint_box(field.ball_rect())
        elif kind == "leave":
            field.lift()                             # onto Nib, or another monitor's layer
            self._play_cursor()
        elif kind == "release" and button == Qt.LeftButton:
            if field.ball is None:
                field.lift()                         # a ball it held rolls on by itself
                self._play_cursor()
                return
            before = field.ball_rect()
            field.throw(x, y, now)
            if field.snowmen and field.snowmen[-1].born_ms == now:
                self._refresh(field.snowmen[-1].key, render=False)   # there before it leaves here
            self._play_cursor()
            self._repaint_box(before)
            self._quiet_passes = 0
            self._start_anim()

    def _took_up(self) -> None:
        """A ball just came off its pile into the hand: drawn there, then wiped where it was."""
        self._repaint_box(self.field.ball_rect())
        if self.field.ball.source in self.field.caps:
            self._refresh(self.field.ball.source, render=False)
        self._quiet_passes = 0
        self._start_anim()

    def _play_cursor(self) -> None:
        """The hand on the play layers: closed while it pushes or holds snow, else open."""
        busy = self.field.ball is not None or self.field.pushing
        shape = Qt.ClosedHandCursor if busy else Qt.OpenHandCursor
        for layer in self.flights.values():
            if layer.takes_input and layer.cursor().shape() != shape:
                layer.setCursor(shape)

    def _repaint_box(self, box: Rect | None) -> None:
        """Repaint one screen box on every layer it touches (the ball can cross a monitor)."""
        if box is None:
            return
        left, top, right, bottom = box
        for layer in self.flights.values():
            ox, oy = layer.origin
            area = QRect(int(left) - ox - 1, int(top) - oy - 1, int(right - left) + 3,
                         int(bottom - top) + 3).intersected(layer.rect())
            if not area.isEmpty():
                layer.repaint(area)

    def _close_flights(self) -> None:
        self.linger_timer.stop()
        for idx in list(self.flights):
            self._close_flight(idx)
