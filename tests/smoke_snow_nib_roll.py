"""Nib and the rolling snow, and when the falling flakes show (plans/SNOW-ROLLING-PLAN.md, R4, R5).

His side of it (``behavior.Behavior``, Qt-free): the jump, the football and the kick when a ball
rolls into him, the ball he rolls himself now and then, the wave at a new snowman - each through
the shared moment cooldown, never when he cannot be reached, and without drawing a random number
until there is snow under his feet. Then the wiring in ``main``, on a stand-in for the app: which
ball he kicks, which pile he stands on, and what puts the flakes away. No window is opened: the
flake layers here are recorders, and the snow overlay is one too.
"""

import datetime
import inspect
import os
import random
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _helpers import scratch as _scratch  # noqa: E402

os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "0")
SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])

import behavior as B  # noqa: E402
import main as M  # noqa: E402
import settings as ST  # noqa: E402
import snow as S  # noqa: E402
import snow_flakes as F  # noqa: E402
import snow_overlay as SO  # noqa: E402
import world as W  # noqa: E402
from animator import SpriteSheet  # noqa: E402
from behavior import Behavior, State  # noqa: E402
from config import DEFAULTS, Config  # noqa: E402

SCRATCH = _scratch()
fails = []


def check(label, cond, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (f"  [{detail}]" if detail else ""))
    if not cond:
        fails.append(label)


SHEET = SpriteSheet(SRC / "assets" / "nib_sheet.png", SRC / "assets" / "frames.json", 2)
WINDOW = (400, 300, 900, 700)


def fresh(tag, **overrides):
    path = SCRATCH / f"snow_nib_roll_{tag}.json"
    path.unlink(missing_ok=True)
    cfg = Config(path)
    cfg["last_seen_date"] = "2026-07-31"
    cfg["seasonal_enabled"] = False
    cfg["quirks_enabled"] = False
    for k, v in overrides.items():
        cfg[k] = v
    b = Behavior(cfg, SHEET)
    b.set_strip(1392, 0, 2560)
    b.place_at(1200)
    b.set_world(W.WorldState(hour=14.0, weekday=2, date_key="2026-07-31", week_key="2026-W31",
                             part_of_day=W.PART_DAY, season=W.SEASON_WINTER,
                             cpu_percent=8.0, cpu_busy=False))
    b._enter(State.IDLE)
    return cfg, b


def run(b, ms, step=50.0, until=None):
    t = 0.0
    while t < ms:
        b.update(step, None)
        t += step
        if until is not None and until():
            return True
    return until() if until is not None else None


UNREACHABLE = (
    ("paused", lambda b: setattr(b, "paused", True)),
    ("asleep", lambda b: b._enter(State.SLEEP)),
    ("in your hand", lambda b: b.drag_start()),
    ("hidden", lambda b: b.set_hidden(True)),
    ("focusing", lambda b: b.set_focus(True)),
    ("you away", lambda b: b.set_away(True)),
    ("just had a moment", lambda b: setattr(b, "_reaction_cooldown_ms", 9000.0)),
    ("antics switched off", lambda b: b._config.__setitem__("antics_enabled", False)))

print("--- a ball rolls into him ---")
_cfg, b = fresh("kick")
mid = b._x + b.sprite_w / 2.0
check("he jumps", b.snow_rolled_in(7, mid - 30) and b._antic == B.SNOW_HIT_ANIM)
check("...no hat: it was a ball at his feet, not snow on his head", b.persona_costume == "")
check("...and does not kick yet", b.take_snow_kick() is None)
kick = []
run(b, 6000, until=lambda: kick.append(b.take_snow_kick()) or kick[-1] is not None)
check("then football, and on the kick the ball goes back the way it came",
      kick[-1] == (7, -1) and b._antic == B.SNOWBALL_ANIM
      and b.animator.frame_index >= B.SNOW_KICK_FRAME, f"{kick[-1]} {b._antic}")
check("...once", not run(b, 4000, until=lambda: b.take_snow_kick() is not None))
check("through the shared moment cooldown: the next ball just lies there",
      b._reaction_cooldown_ms > 0 and not b.snow_rolled_in(8, mid + 30))
_cfg, b = fresh("kick_right")
b.snow_rolled_in(3, mid + 30)
kick = []
run(b, 6000, until=lambda: kick.append(b.take_snow_kick()) or kick[-1] is not None)
check("a ball from his right goes back to the right", kick[-1] == (3, 1), str(kick[-1]))
_cfg, b = fresh("kick_held")
b.snow_rolled_in(3, mid + 30)
b.drag_start()
check("picked up before he got to it: no kick", b.take_snow_kick() is None
      and b._snow_kick is None)
for label, setup in UNREACHABLE:
    _cfg, b = fresh("kick_" + label.split()[0])
    setup(b)
    check(f"{label}: nothing", not b.snow_rolled_in(1, mid) and b._snow_kick is None)

print("\n--- the ball he rolls himself ---")
_cfg, b = fresh("push")
b.set_on_snow(False)
check("no snow under him: no clock, nothing drawn", b._snow_push_due_ms is None)
b.set_on_snow(True)
low, high = B.SNOW_PUSH_EVERY_MS
check("the clock is drawn on the first snow", low <= b._snow_push_due_ms <= high)
due = b._snow_push_due_ms
b.set_on_snow(False)
run(b, 1000)
check("...and stands still off it", b._snow_push_due_ms == due)
b.set_on_snow(True)
b._snow_push_due_ms = 100.0
ways = []
b._enter(State.IDLE)
b._idle_timer_ms, b._facing = 5000.0, "right"
b._reaction_cooldown_ms = 0.0                    # whatever he got up to in that second
run(b, 2000, until=lambda: ways.append(b.take_snow_push()) or ways[-1] != 0)
check("when it comes round he asks for a ball, the way he faces", ways[-1] == 1, str(ways[-1]))
check("...once, with the clock set again",
      b.take_snow_push() == 0 and low <= b._snow_push_due_ms <= high)
check("...and does nothing until there is one", b.state == State.IDLE
      and b._reaction_cooldown_ms == 0)
b.snow_push_started()
check("the ball rolls: his foot sends it, through the shared cooldown",
      b._antic == B.SNOW_PUSH_ANIM and b._reaction_cooldown_ms > 0)
_cfg, b = fresh("push_perch")
b.place_at(600)
b.perch_on(WINDOW)
b.set_on_snow(True)
b._snow_push_due_ms = 0.0
run(b, 100)
way = b.take_snow_push()
b.snow_push_started()
states = []
run(b, 4000, until=lambda: states.append(b.state) or b.state == State.PERCH)
check("on a window too, and straight back to standing there",
      way != 0 and b.state == State.PERCH and State.IDLE not in states)
for label, setup in UNREACHABLE:
    _cfg, b = fresh("push_" + label.split()[0])
    b.set_on_snow(True)
    b._snow_push_due_ms = 0.0
    setup(b)
    run(b, 1000)
    check(f"{label}: he asks for none", b.take_snow_push() == 0)
pool = {a[0]: a[1:] for a in B.ANTICS}
check("football and the foot tap are no commoner in the pool than they were",
      pool["football"][0] == 1.1 and len([a for a in B.ANTICS if a[0] == "foot_tap"]) == 1)

print("\n--- a snowman ---")
_cfg, b = fresh("snowman")
b.snowman_built()
check("he waves", run(b, 500, until=lambda: b._antic == B.SNOWMAN_WAVE_ANIM))
check("...with one event for the voice to answer or not",
      [k for k, _d in b.take_events()] == ["snowman"] and b._reaction_cooldown_ms > 0)
_cfg, b = fresh("snowman_busy")
b._begin_antic("dance", 3000.0)
b.snowman_built()
run(b, 1000)
check("in the middle of something: he finishes it", b._antic == "dance")
check("...and waves then", run(b, 6000, until=lambda: b._antic == B.SNOWMAN_WAVE_ANIM))
_cfg, b = fresh("snowman_late")
b._reaction_cooldown_ms = 2 * B.SNOWMAN_WAVE_WINDOW_MS
b.snowman_built()
run(b, B.SNOWMAN_WAVE_WINDOW_MS + 1000)
b._reaction_cooldown_ms = 0.0
check("no moment for it within the window: it lapses",
      b._snowman_ms == 0 and not b._maybe_snow_scene())

print("\n--- nothing is drawn until there is snow under him ---")


def day(touch):
    random.seed(4242)
    _cfg, b = fresh("same_" + str(touch), quirks_enabled=True, seasonal_enabled=True)
    seen = []
    for _k in range(int(20 * 60_000 / 50)):
        b.update(50.0, None)
        if touch:
            b.set_on_snow(False)
            b.take_snow_push()
            b.take_snow_kick()
        if b._antic and (not seen or seen[-1] != b._antic):
            seen.append(b._antic)
    return seen, random.random()


check("twenty minutes of him: the same antics and the same random numbers", day(False) == day(True))

# --- the wiring in main ---------------------------------------------------------------------

print("\n--- the wiring in main ---")


class Snow:
    """The overlay as main sees it, recorded."""

    def __init__(self):
        self.showing, self.frozen, self.on_battery = True, False, False
        self.monitors = [types.SimpleNamespace(rect=(0, 0, 2560, 1440), scale=1.0, info=None),
                         types.SimpleNamespace(rect=(2560, 0, 5120, 1440), scale=1.5, info=None)]
        self.fullscreen = set()
        self.landed, self.calls, self.full = [], [], {}
        self.snowman, self.room = False, True

    def set_state(self, *, active, hidden, frozen, growing, on_battery):
        self.showing, self.frozen, self.on_battery = active and not hidden, frozen, on_battery

    def take_landed(self):
        out, self.landed = self.landed, []
        return out

    def take_gestures(self):
        return []

    def set_perch(self, hwnd, span):
        pass

    def fullness(self, key):
        return self.full.get(key, 0.0)

    def kick(self, ball, way):
        self.calls.append(("kick", ball, way))
        return True

    def nib_push(self, key, x, way):
        self.calls.append(("push", key, way))
        return self.room is True or self.room == way

    def take_snowman(self):
        out, self.snowman = self.snowman, False
        return out


class Holder:
    """Just enough of NibApp for the snow's methods, which are the real ones."""


for name in ("_update_snow", "_update_flakes", "_tick_snow", "_tick_rolling_snow",
             "_pile_underfoot", "_on_creature_event"):
    setattr(Holder, name, getattr(M.NibApp, name))


def holder(tag, **overrides):
    h = Holder()
    h.config, h.behavior = fresh("app_" + tag, snow="always", **overrides)
    h.snow = Snow()
    h.tray = types.SimpleNamespace(set_snow_available=lambda on: None)
    h.world = types.SimpleNamespace(state=types.SimpleNamespace(hour=14.0))
    h.memory = types.SimpleNamespace(usual_hour=lambda: None)
    h.said = []
    h._say = lambda category, **fmt: h.said.append(category) or category
    h.battery = False
    h._on_battery = lambda: h.battery
    h._guard_busy = lambda: h.guard_up
    h.guard_up = h._snoozed = h._quitting = h._snow_hint_due = False
    h._snow_off_day, h._perched_hwnd = "", 0
    h._flakes, h._flakes_front = {}, 0
    return h


h = holder("kick")
mid = h.behavior._x + h.behavior.sprite_w / 2.0
h.snow.landed = [S.Landing("nib", mid + 38, 1380.0, 400.0, "ball", mode="roll", ball=5)]
h._tick_snow()
check("a ball rolling into him makes him jump, and it is not a hit: no snowcap",
      h.behavior._antic == B.SNOW_HIT_ANIM and h.behavior._snow_hat_ms == 0)
for _k in range(200):
    h.behavior.update(50.0, None)
    h._tick_snow()
check("...and he kicks that very ball, once",
      [c for c in h.snow.calls if c[0] == "kick"] == [("kick", 5, 1)], str(h.snow.calls))
h = holder("tipped")
h.snow.landed = [S.Landing("nib", 10.0, 10.0, 400.0, "ball", mode="push")]
h._tick_snow()
check("a ball you pushed off a window onto his head is a hit, with the snowcap",
      h.behavior._snow_hat_ms > 0)

h = holder("push")
h._tick_snow()
check("no snow on the taskbar: he is not on snow", h._pile_underfoot() == 0
      and h.behavior._snow_push_due_ms is None)
h.snow.full = {-1: 0.9}
h._tick_snow()
check("standing on the taskbar's pile: he is", h._pile_underfoot() == -1
      and h.behavior._snow_push_due_ms is not None)
h.behavior._snow_push_ask = 1
h.snow.room = False
h._tick_snow()
check("no room for a ball either way: both tried, and he does nothing",
      h.snow.calls == [("push", -1, 1), ("push", -1, -1)]
      and h.behavior._antic != B.SNOW_PUSH_ANIM, str(h.snow.calls))
h.snow.calls.clear()
h.behavior._snow_push_ask, h.snow.room = 1, -1
h._tick_snow()
check("room on the other side: that way", h.snow.calls[-1] == ("push", -1, -1)
      and h.behavior._antic == B.SNOW_PUSH_ANIM)
h.behavior.place_at(600)
h.behavior.perch_on(WINDOW)
h._perched_hwnd = 77
h.snow.full = {-1: 0.9, 77: 0.8}
check("on a window: its pile", h._pile_underfoot() == 77)
h.snow.frozen = True
check("the snow frozen (ghost mode, focus): none", h._pile_underfoot() == 0)
h = holder("snowman")
h.snow.snowman = True
h._tick_snow()
check("a new snowman reaches him", h.behavior._snowman_ms > 0)
h._on_creature_event("snowman", {})
check("...and asks the voice for one line", h.said == ["fond"], str(h.said))
for hook in [name for name in vars(Snow) if not name.startswith("_")]:
    mine, theirs = getattr(Snow, hook), getattr(SO.SnowOverlay, hook, None)
    check(f"the real overlay has the stand-in's {hook}, and takes as much", theirs is not None
          and len(inspect.signature(mine).parameters) == len(inspect.signature(theirs).parameters))

print("\n--- the falling flakes ---")


class Layer:
    made = []

    def __init__(self, rect, scale, level):
        self.key, self.calls = (rect, scale, level), []
        Layer.made.append(self)

    def __getattr__(self, name):
        return lambda: self.calls.append(name) or True


real = (M.snow_flakes.FlakeLayer, M.snow_flakes.available, M.win.foreground_glance)
front = [11]
asked = []
M.snow_flakes.FlakeLayer = Layer
M.snow_flakes.available = lambda: asked.append(1) or True
M.win.foreground_glance = lambda: (front[0], None)

check("the levels are the engine's, plus off, and settings offers them",
      ST.CHOICES["snow_flakes"] == ("off",) + F.LEVELS and "snow_flakes" in ST.HELP
      and any(tab == "World" and "snow_flakes" in keys for tab, keys in ST.GROUPS))
cfg, _b = fresh("coerce")
cfg["snow_flakes"] = " FULL "
check("a hand-typed level is tidied", cfg["snow_flakes"] == "full")
cfg["snow_flakes"] = "blizzard"
check("...and nonsense is the default", cfg["snow_flakes"] == DEFAULTS["snow_flakes"])

h = holder("flakes_off", snow_flakes="off")
h._update_snow()
check("off: no layer, and the graphics card is not even asked", not Layer.made and not asked)
h = holder("flakes", snow_flakes="light")
h._update_snow()
check("light: a layer on each monitor, at its scale",
      [layer.key for layer in Layer.made] == [((0, 0, 2560, 1440), 1.0, "light"),
                                              ((2560, 0, 5120, 1440), 1.5, "light")])
first = list(Layer.made)
h._update_snow()
check("...kept from poll to poll, looked at each time, raised by nothing",
      Layer.made == first and all(layer.calls == ["show", "check"] for layer in first),
      str(first[0].calls))
front[0] = 22
h._update_snow()
check("another window clicked to the front: back above it", first[0].calls[-1] == "raise_")
front[0] = 0
h._update_snow()
check("...but not for the moment with no window in front", first[0].calls[-1] == "check")
h.snow.fullscreen = {1}
h._update_snow()
check("a fullscreen app: off on its monitor, still falling on the other",
      first[1].calls[-1] == "close" and list(h._flakes.values()) == [first[0]])
h.snow.fullscreen = set()
h._update_snow()
check("...and back after it", len(h._flakes) == 2)


def switch(label, on, off):
    on()
    h._update_snow()
    gone = not h._flakes
    off()
    h._update_snow()
    check(f"{label}: none, and back after", gone and len(h._flakes) == 2)


switch("snoozed", lambda: setattr(h, "_snoozed", True), lambda: setattr(h, "_snoozed", False))
switch("a guard", lambda: setattr(h, "guard_up", True), lambda: setattr(h, "guard_up", False))
switch("on battery", lambda: setattr(h, "battery", True), lambda: setattr(h, "battery", False))
switch("paused", lambda: setattr(h.behavior, "paused", True),
       lambda: setattr(h.behavior, "paused", False))
switch("focusing", lambda: setattr(h.behavior, "_focus_active", True),
       lambda: setattr(h.behavior, "_focus_active", False))
switch("ghost mode", lambda: h.config.__setitem__("ghost_mode", True),
       lambda: h.config.__setitem__("ghost_mode", False))
switch("snow off for today",
       lambda: setattr(h, "_snow_off_day", datetime.date.today().isoformat()),
       lambda: setattr(h, "_snow_off_day", ""))
h.config["snow_flakes"] = "full"
h._update_snow()
check("another level: new layers", {k[2] for k in h._flakes} == {"full"} and len(h._flakes) == 2)
h._quitting = True
h._update_flakes()
check("quitting: gone", not h._flakes)
shown = [layer for layer in Layer.made if "show" in layer.calls]
check("every layer ever shown was closed", all(layer.calls[-1] == "close" for layer in shown))
M.snow_flakes.FlakeLayer, M.snow_flakes.available, M.win.foreground_glance = real

print("\n" + "=" * 60)
print("FAILURES: " + ", ".join(fails) if fails else "Nib and the rolling snow OK")
sys.exit(1 if fails else 0)
