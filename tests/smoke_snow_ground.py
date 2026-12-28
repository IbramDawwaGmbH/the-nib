"""Snow along the taskbar, Nib and the balls, and snowmen: the ground stays low and out of the way,
his feet stop a ball and he can kick it or roll one of his own, and one ball set gently on another
stands there for an hour.

The model first, with no Qt at all; then the overlay, like ``smoke_snow_overlay``: a real
``QApplication`` over a made-up window stack, made-up taskbars and a made-up pointer.
"""

import os
import random
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "0")
SRC = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, SRC)
os.chdir(SRC)

import snow as S  # noqa: E402

fails = []


def check(label, cond, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (f"  [{detail}]" if detail else ""))
    if not cond:
        fails.append(label)


SCREENS = [(0, 0, 1920, 1080), (1920, 0, 3840, 1080)]
BAR = (0, 1040, 1920, 1080)
BAR2 = (1920, 1040, 3840, 1080)
NIB = (900, 950, 996, 1048)                    # his window reaches a little below his soles
G = S.ground_key(0)


def ground(fill=True, seed=1, grounds=(BAR, BAR2)):
    """A field with snow along both taskbars, grown or bare, and the time it is there."""
    f = S.SnowField(random.Random(seed))
    f.set_monitors(SCREENS, [1040, 1040])
    f.set_ground(list(grounds), 0)
    f.sync([], 0)
    t = 0
    for _ in range(70 if fill else 0):
        t += S.GROWTH_STEP_MS
        f.grow(t)
    f.step(t)
    return f, t


def rest(f, t, limit=2000):
    """Step until nothing moves; the time then and everything that landed on the way."""
    landed = []
    while (f.airborne or f.rolling) and limit:
        t += 33
        landed += f.step(t).landed
        limit -= 1
    return t, landed


def balanced(f):
    there = f.mass_in_caps + f.mass_in_air + sum(v for k, v in f.ledger.items() if k != "grown")
    return abs(there - f.ledger["grown"]) < 1e-6 * max(1.0, f.ledger["grown"])


def lay(f, x, r, t, key=G):
    """A ball at rest on a pile, booked as grown."""
    cap = f.caps[key]
    ball = S.Ball(float(x), 0.0, float(r), 0.0, 0.0, key, S.ball_mass(r, cap.scale), 5, cap.scale,
                  id=f._next_id, t=t)
    f._next_id += 1
    f.balls.append(ball)
    f.ledger["grown"] += ball.mass
    f._place(cap, ball, 1.0)
    return ball


print("--- the ground: low, level to the sides of the screen, never over the taskbar ---")
f, t = ground()
cap = f.caps[G]
check("one pile per taskbar, under negative keys", set(f.caps) == {-1, -2})
check("grown, it is about 12 px deep", 7 <= min(cap.heights) and max(cap.heights) <= 17,
      f"{min(cap.heights):.1f}-{max(cap.heights):.1f}")
ext = cap.extent()
check("its strip ends exactly at the taskbar's top edge and the screen's sides",
      ext[3] == BAR[1] and ext[0] == BAR[0] and ext[2] == BAR[2], str(ext))
check("no icicles, no lip", not cap.icicles and not any(cap.lip_max))
cap.take_dirty()
check("full, a growth step changes nothing", f.grow(t + S.GROWTH_STEP_MS) == set())
f.set_ground([BAR, None], t)
check("a taskbar that went takes its pile with it", set(f.caps) == {-1} and balanced(f))
f.set_ground([(0, 1032, 1920, 1080), None], t)
check("one of another size starts again, as full as it was",
      f.caps[G].top == 1032 and f.fullness(G) > 0.95 and balanced(f), f"{f.fullness(G):.2f}")

print("\n--- what hides it ---")
f, t = ground()
cap = f.caps[G]
big = (0, 0, 1920, 1040)
f.sync([(11, big, True, False), (12, (100, 900, 700, 1080), False, False)], t)
check("ordinary windows never do, maximised or not", cap.covered == [] and cap.occluders == [])
f.sync([(13, (300, 700, 900, 1060), False, True), (11, big, True, False)], t)
check("an always-on-top window does", cap.covered == [(300.0, 900.0)], str(cap.covered))
f.sync([(14, (300, 700, 900, 1060), True, False)], t, over=[14])
check("...and so does one named in over (his own Settings)", cap.covered == [(300.0, 900.0)])
mass = cap.mass
f.set_ground([BAR, BAR2], t, away=[0])
f.sync([], t)
check("a taskbar that slid away: all covered, the snow kept",
      S.clip(cap.extent(), cap.occluders) == [] and cap.hidden() and f.caps[G].mass == mass)
f.set_ground([BAR, BAR2], t)
f.sync([], t)
check("...and back with it", cap.covered == [] and cap.occluders == [] and cap.mass == mass)
f.sync([(20 + k, (100 * k, 200, 100 * k + 700, 600), False, False) for k in range(4)], t)
f.sync([], t)
check("closing every window leaves the ground alone", set(f.caps) == {-1, -2})

print("\n--- snow and balls come down on it, and it stays low ---")
f, t = ground()
f.sync([(1, (400, 500, 1000, 900), False, False)], t)
f.caps[1].heights = list(f.caps[1].target)
f.ledger["grown"] += f.caps[1].mass
f.sync([], t)                                  # the window closed: its pile falls
t, landed = rest(f, t)
on_ground = [hit for hit in landed if hit.where == "cap" and hit.hwnd == G]
check("a whole pile falls and lands on it", len(on_ground) > 10, f"{len(on_ground)} lumps")
check("...no higher than it may be heaped",
      max(f.caps[G].heights) <= S.GROUND_MAX_PX + 1e-6, f"{max(f.caps[G].heights):.1f}")
check("...with every bit of snow accounted for", balanced(f))
for _ in range(120):
    t += S.GROWTH_STEP_MS
    f.grow(t)
check("...and settles back to its own depth", max(f.caps[G].heights) <= 17.0 and balanced(f),
      f"{max(f.caps[G].heights):.1f}")
f._air(S.Chunk(900, 600.0, 700.0, 60.0, 0.0, S.ball_mass(20), 40.0, 1.0, t, 0, False, "ball", 1,
               mode="push", r=20.0, seed=3, roller=True), t)
f.ledger["grown"] += S.ball_mass(20)
t, landed = rest(f, t)
check("a rolled ball lands on it a ball still", len(f.balls) == 1 and f.balls[0].hwnd == G
      and balanced(f), str([hit.where for hit in landed]))

print("\n--- the pointer: down to the taskbar and back is not a gesture, along the snow is ---")
f, t = ground()
before = f.mass_in_caps
for v in (300, 1200, 4000):                    # px/s
    for slope in (0.0, 0.5, 1.5):
        for way in (1, -1):
            for k in range(-20, 20):
                t += 16
                y = 1040 + way * k * v * 0.016
                f.pointer(700 + slope * k * v * 0.016, y, t)
            t += 500
check("crossing it, up or down, at any speed, moves nothing",
      f.mass_in_caps == before and not f.balls and not f.airborne)
x = 300
while x < 700:
    x += 5
    t += 16
    f.pointer(x, 1036, t)
    f.step(t)
check("a slow push along it rolls a ball", len(f.balls) == 1 and f.balls[0].r > 9.0,
      str([round(b.r, 1) for b in f.balls]))
while x < 1915:
    x += 5
    t += 16
    f.pointer(x, 1036, t)
    f.step(t)
t, _ = rest(f, t)
ball = f.balls[0]
check("...as far as the side of the screen, where it stops", f.balls == [ball]
      and ball.x + ball.r <= 1920.0 + 1e-6 and ball.x > 1850 and balanced(f), f"x {ball.x:.0f}")
f, t = ground()
for k in range(12):
    t += 16
    f.pointer(400 + 30 * k, 1034, t)
check("a fast flat swipe knocks snow off it", f.airborne)

print("\n--- a ball rolling into Nib ---")
f, t = ground()
f.set_nib(NIB)
ball = lay(f, 800, 14, t)
ball.vx = 400.0
t, landed = rest(f, t)
hits = [hit for hit in landed if hit.mode == "roll"]
feet = NIB[0] + S.NIB_FEET[0] * 96
check("it stops at his feet", abs(ball.x + ball.r - feet) < 1.0, f"{ball.x + ball.r:.1f} {feet}")
check("...and is reported once", len(hits) == 1 and hits[0].where == "nib"
      and hits[0].kind == "ball" and hits[0].ball == ball.id and hits[0].hwnd == G, str(hits))
check("...with nothing lost", balanced(f) and f.balls == [ball])
ball.vx = 200.0
t, landed = rest(f, t)
check("pushed against him again, still the same contact", not landed)
at = ball.x
check("he kicks it back", f.kick(ball.id, -1, t) and f.rolling)
t, landed = rest(f, t)
check("...a fair way", 80 < at - ball.x < 200, f"{at - ball.x:.0f} px")
ball.vx = 450.0
t, landed = rest(f, t)
check("rolled into him once more, it is news again", [hit.mode for hit in landed] == ["roll"])
check("no such ball, no kick", not f.kick(987654, 1, t))
f.fullscreen = {0}
check("...nor behind a fullscreen app", not f.kick(ball.id, -1, t))

print("\n--- he rolls one himself ---")
f, t = ground()
f.set_nib(NIB)
check("a small ball starts at his feet", f.nib_push(G, 948, 1, t) and len(f.balls) == 1
      and f.balls[0].x > NIB[0] + 0.7 * 96 and abs(2 * f.balls[0].r - S.NIB_BALL_PX) < 0.1)
at = f.balls[0].x
t, landed = rest(f, t)
check("...rolls a short way, growing", 50 < f.balls[0].x - at < 150
      and 2 * f.balls[0].r > S.NIB_BALL_PX and not landed, f"{f.balls[0].x - at:.0f} px")
check("...made of the snow there", balanced(f))
small = f.balls[0].r
f.sync([], t + S.NIB_BALL_MS + S.MELT_MS // 2)
check("...left alone it shrinks after a while", len(f.balls) == 1 and f.balls[0].r < 0.9 * small)
sync = f.sync([], t + S.NIB_BALL_MS + S.MELT_MS + 1000)
check("...and is gone, so his never fill the taskbar", not f.balls and sync.melted == {G}
      and balanced(f))
f, t = ground()
f.set_nib(NIB)
f.nib_push(G, 948, 1, t)
t, _ = rest(f, t)
kept = f.balls[0]
x, y = kept.x, kept.y
f.grab(x, y, t)
for k in range(1, 12):
    t += 16
    f.pointer(x + 4 * k, y, t, swipe=False)
f.lift()
t, _ = rest(f, t)
f.sync([], t + 2 * S.NIB_BALL_MS)
check("one you rolled on yourself is yours, and stays", f.balls == [kept] and balanced(f))
f2, t2 = ground()
f2.set_nib((0, 950, 96, 1048))
check("no room at the side of the screen: none", not f2.nib_push(G, 48, -1, t2) and not f2.balls)
f2, t2 = ground(fill=False)
check("no snow: none", not f2.nib_push(G, 948, 1, t2) and not f2.balls)
check("no such pile: none", not f2.nib_push(4242, 948, 1, t2))

print("\n--- snowmen ---")


def build(f, t, head=12, body=20, x=600):
    """Two balls on the ground, one lifted in play mode and set down on the other."""
    low, high = lay(f, x, body, t), lay(f, x + 200, head, t)
    f.grab(high.x, high.y, t)
    lifted = False
    for k in range(1, 12):
        t += 16
        f.pointer(high.x, high.y - 5 * k, t, swipe=False)
        lifted = lifted or f.ball is not None
    over = low.y - low.r - head - 4
    hold = f._ball_hold
    f.carry(low.x - hold[0], over - hold[1], t + 200)
    f.carry(low.x - hold[0], over - hold[1], t + 400)
    t += 600
    f.throw(low.x - hold[0], over - hold[1], t)
    return low, t, lifted


f, t = ground()
low, t, lifted = build(f, t)
check("a ball held by its press comes up with the hand", lifted)
man = f.snowmen[0] if f.snowmen else None
check("set gently on another, it stays: a snowman", man is not None and len(f.snowmen) == 1
      and f.balls == [low] and f.ball is None)
check("...reported once", f.step(t).snowman and not f.step(t + 33).snowman)
check("...with where he is, and when", man.key == G and man.x == low.x
      and low.y - low.r - 24 < man.y < low.y and man.born_ms == t)
ext = f.caps[G].extent()
check("...inside the pile's strip, which grew to fit him",
      ext[1] <= man.head_y - man.r and f.caps[G].headroom > 0)
check("...at rest, with every bit of snow there", not f.rolling and not f.airborne and balanced(f))
mass = man.mass + low.mass
f.sync([], t + S.SNOWMAN_MS - S.MELT_MS - 1000)
check("he stands", man.mass + low.mass == mass)
f.sync([], t + S.SNOWMAN_MS - 20_000)
check("...shrinks towards the end of his hour", man.mass + low.mass < 0.5 * mass and f.snowmen,
      f"{(man.mass + low.mass) / mass:.2f}")
sync = f.sync([], t + S.SNOWMAN_MS + 1000)
check("...and is gone after it", not f.snowmen and not f.balls and sync.melted == {G}
      and f.caps[G].headroom == 0 and balanced(f))

f, t = ground()
low, t, _ = build(f, t)
f.step(t)
at = low.x
f.kick(low.id, 1, t)
t, landed = rest(f, t)
check("kicked, he loses his head and the rest rolls on", not f.snowmen
      and any(b is low for b in f.balls) and low.x > at + 50, f"{low.x - at:.0f} px")
check("...nothing lost", balanced(f) and f.caps[G].headroom == 0)
f, t = ground()
low, t, _ = build(f, t)
man = f.snowmen[0]
f._air(S.Chunk(901, man.x - 200, man.head_y, 1200.0, -80.0, S.SNOWBALL_MASS, 16.0, 1.0, t, 0,
               False, "ball", 1, mode="throw", r=8.0, seed=2), t)
f.ledger["grown"] += S.SNOWBALL_MASS
t, landed = rest(f, t)
check("a snowball thrown at him knocks him over", not f.snowmen and balanced(f))
f, t = ground()
low = lay(f, 600, 14, t)
f.ball = S.Chunk(902, 600.0, low.y - 40, 0, 0, S.ball_mass(20), 40.0, 1.0, t, G, True, "ball", 1,
                 mode="throw", r=20.0, seed=2, roller=True)
f.ledger["grown"] += f.ball.mass
f._ball_samples = [(600.0, low.y - 40, t)]
f.throw(600.0, low.y - 40, t + 300)
check("a head bigger than the body does not stay on it", not f.snowmen and f.airborne)
f.remove_cap(G)
t, _ = rest(f, t + 300)
check("...and a pile that goes takes its balls", not f.balls and balanced(f))

# --- on screen -----------------------------------------------------------------------------------

print("\n--- on screen ---")
import win_integration as win  # noqa: E402

win.enable_dpi_awareness()

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import snow_overlay as SO  # noqa: E402

app = QApplication(sys.argv)


def pump_until(cond, ms):
    deadline = time.monotonic() + ms / 1000.0
    while time.monotonic() < deadline:
        if cond():
            return True
        app.processEvents()
        time.sleep(0.003)
    return cond()


MON = next((m for m in SO.desktop_monitors() if m.info is not None and m.info.primary),
           SO.desktop_monitors()[0])
SC = MON.scale
left, top, right, bottom = MON.rect
TALL = int(48 * SC)
UP = ((left, bottom - TALL, right, bottom), True)
DOWN = ((left, bottom - 2, right, bottom - 2 + TALL), True)

check("a taskbar along the bottom carries snow", SO.taskbar_ground(MON.rect, [UP])
      == (UP[0], False))
check("...slid away, the same place, but away", SO.taskbar_ground(MON.rect, [DOWN])
      == (UP[0], True))
half = ((left, bottom - TALL // 2, right, bottom + TALL - TALL // 2), True)
check("...and half way out too", SO.taskbar_ground(MON.rect, [half]) == (UP[0], True))
check("one down a side, along the top or on another screen does not",
      SO.taskbar_ground(MON.rect, [((left, top, left + TALL, bottom), True),
                                   ((left, top, right, top + TALL), True),
                                   ((right, bottom - TALL, right + 1920, bottom), True)]) is None)

BARS = [UP]
WATCH = {"on": False, "call": None}
STATE = {"fullscreen": False, "now": 1000.0}


def watch(callback):
    WATCH.update(on=True, call=callback)
    return lambda: WATCH.update(on=False)


ov = SO.SnowOverlay(stack=lambda: [(0x7FFF0071, (left, top, right, UP[0][1]), True, False)],
                    monitors=lambda: [MON], fullscreen=lambda m: STATE["fullscreen"],
                    cursor=lambda: (left + 5, top + 5), glance=lambda: 1,
                    taskbars=lambda: list(BARS), watch=watch, clock=lambda: STATE["now"],
                    rng=random.Random(4))
ov.set_state(active=True)
ov.stack_timer.stop()                          # every pass below is called for


def passes(n=1, seconds=0.5):
    for _ in range(n):
        STATE["now"] += seconds
        ov._tick_stack()


def settle():
    """Run the animation until everything lies still."""
    for _ in range(600):
        STATE["now"] += 0.033
        ov._tick_anim()
        if not ov._moving() and not ov._wipe_next:
            break
    ov._push_until = 0.0
    STATE["now"] += 0.033
    ov._tick_anim()


passes(70, 4.5)
strip = ov.strips.get(G)
cap = ov.field.caps[G]
check("a desktop of maximised windows has snow all the same", strip is not None
      and strip.isVisible() and set(ov.strips) == {G})
check("...just above the taskbar, not over it", strip.geometry().bottom() + 1 == UP[0][1]
      and strip.geometry().width() == right - left)
check("...click-through and not topmost",
      bool(strip.windowFlags() & Qt.WindowTransparentForInput)
      and not strip.windowFlags() & Qt.WindowStaysOnTopHint)
check("...and Windows tells of a new front window", WATCH["on"])
raised = []
_real = strip.raise_
strip.raise_ = lambda: (raised.append(1), _real())
WATCH["call"]()
check("a window clicked to the front: the snow is back over it at once, on the next event",
      not raised and pump_until(lambda: bool(raised), 500))
del strip.raise_

print("\n--- he walks along it all day ---")
renders = []
_update, _render = SO.update_cap, SO.render_cap
SO.update_cap = lambda i, c, s: (renders.append(s), _update(i, c, s))[1]
SO.render_cap = lambda c: (renders.append("whole"), _render(c))[1]
W, H = int(96 * SC), int(98 * SC)


def nib_at(x):
    return (int(x), UP[0][1] + int(8 * SC) - H, int(x) + W, UP[0][1] + int(8 * SC))


x = left + 200
for _ in range(300):
    x += 2
    STATE["now"] += 0.033
    ov.set_nib(nib_at(x))
    ov.set_perch(0, None)
passes(4)
check("walking redraws nothing and leaves no print", not renders, str(renders[:3]))
tall = list(cap.heights)
for _ in range(100):
    STATE["now"] += 0.033
    ov.set_nib(nib_at(x))
    ov.set_perch(0, None)
check("standing still leaves the snow whole behind him too", not renders and cap.heights == tall,
      str(renders[:3]))
SO.update_cap, SO.render_cap = _update, _render

print("\n--- what he does with it, through the overlay ---")
ov.set_nib(nib_at(x))
middle = x + W / 2
check("he rolls a ball", ov.nib_push(G, middle, 1) and ov.anim_timer.isActive())
settle()
check("...it comes to rest on the strip, and the animation stops",
      len(strip.balls) == 1 and not ov.anim_timer.isActive())
ball = ov.field.balls[0]
ball.vx, ball.t = -500.0 * SC, STATE["now"] * 1000.0
ov._start_anim()
settle()
hits = [hit for hit in ov.take_landed() if hit.where == "nib"]
check("rolled back at him, he hears of it", [hit.mode for hit in hits] == ["roll"]
      and hits[0].ball == ball.id, str(hits))
at = ball.x
check("...and kicks it", ov.kick(hits[0].ball if hits else 0, 1))
settle()
check("......away", ball.x > at + 50 * SC)
ov.set_state(active=True, frozen=True)
check("frozen, he leaves the snow be", not ov.kick(ball.id, 1) and not ov.nib_push(G, middle, -1))
ov.set_state(active=True)

print("\n--- a snowman, by hand ---")
ov.set_nib(None)
low = lay(ov.field, left + int(700 * SC), 22 * SC, STATE["now"] * 1000.0)
high = lay(ov.field, left + int(900 * SC), 14 * SC, STATE["now"] * 1000.0)
ov._refresh(G, render=False)
tall = strip.height()
check("play mode starts", ov.start_play())
ov._play_input("press", Qt.LeftButton, high.x, high.y)
for k in range(1, 10):
    STATE["now"] += 0.016
    ov._play_input("move", Qt.NoButton, high.x, high.y - 5 * SC * k)
check("a ball comes off the pile in the hand", ov.field.ball is not None
      and len(strip.balls) == 2)
hx, hy = ov.field._ball_hold
to = (low.x - hx, low.y - low.r - 14 * SC - 4 - hy)
for _ in range(3):
    STATE["now"] += 0.2
    ov._play_input("move", Qt.NoButton, *to)
STATE["now"] += 0.2
ov._play_input("release", Qt.LeftButton, *to)
check("set down on another: a snowman, on screen before the next frame",
      len(ov.field.snowmen) == 1 and any(isinstance(b, SO.DrawnMan) for b in strip.balls)
      and strip.height() > tall)
settle()
check("...said once", ov.take_snowman() and not ov.take_snowman())
ov.end_play()
passes(3)
check("...and still there after play", any(isinstance(b, SO.DrawnMan) for b in strip.balls))
passes(1, S.SNOWMAN_MS / 1000.0 + 1)
check("an hour later he has melted", not ov.field.snowmen
      and not any(isinstance(b, SO.DrawnMan) for b in strip.balls) and strip.height() == tall)

print("\n--- the taskbar comes and goes ---")
mass = cap.mass
BARS[:] = [DOWN]
passes()
check("an auto-hiding taskbar takes its snow with it", not strip.isVisible())
check("...and the watch with it", not WATCH["on"])
BARS[:] = [UP]
passes()
check("...and brings it back", strip.isVisible() and cap.mass >= mass and WATCH["on"])
STATE["fullscreen"] = True
passes()
check("a fullscreen app hides it", not strip.isVisible())
STATE["fullscreen"] = False
passes()
check("...and it is back after", strip.isVisible())
BARS[:] = []
passes()
check("no taskbar there any more: no pile", G not in ov.field.caps and G not in ov.strips)
BARS[:] = [UP]
passes(2, 4.5)
ov.set_state(active=False)
check("snow off: no strip, no watch", not ov.strips and not WATCH["on"] and ov.field is None)
ov.shutdown()

bars = win.list_taskbars()
check("the real taskbars can be read", isinstance(bars, list)
      and all(len(rect) == 4 and isinstance(shown, bool) for rect, shown in bars), str(bars))

print("\n" + "=" * 60)
print("FAILURES: " + ", ".join(fails) if fails else "snow on the ground OK")
sys.exit(1 if fails else 0)
