"""Pushing and rolling snow: crossing a pile never pushes it, ploughing makes a ball, balls grow,
roll, rest, push each other, tip off the ends and land, and no snow is made or lost on the way.

Qt-free, like the module it tests, and with no wall time: every call is handed its ``now_ms``.

The numbers behind the constants, a hand moving along a full 700 px pile at 96 DPI: at 150, 250
and 400 px/s a ball forms 67-77 px after the hand meets the snow, about 21 px across. It is about
31 px across after 170 px, 42 after 370 and 51 at the far end, and leaves 4 px of snow behind.
"""

import math
import random
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC))

import snow as S  # noqa: E402
from snow import SnowField  # noqa: E402

fails = []


def check(label, cond, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (f"  [{detail}]" if detail else ""))
    if not cond:
        fails.append(label)


W = (300, 400, 1000, 900)                # a window 700 px wide, its top edge at y=400
HAND = 392                               # in the snow, 8 px above that edge
FRAME = SnowField.frame_ms()


def field(seed=1):
    f = SnowField(random.Random(seed))
    f.set_monitors([(0, 0, 1920, 1080), (1920, -249, 4480, 1191)], [1040, 1151])
    return f


def push(f, x0, x1, t, speed=250.0, y0=HAND, y1=None, every=16.0):
    """A hand from (x0, y0) to (x1, y1) at ``speed`` px/s, whole px like a real cursor, with a
    step at about the frame rate. Returns the time of the last sample."""
    y1 = y0 if y1 is None else y1
    n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / (speed / 1000.0 * every)))
    for k in range(n + 1):
        t += every
        f.pointer(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), t)
        if k % 2:
            f.step(t)
    return t


def settle(f, t, limit=900):
    """Step until nothing moves; returns (time, [Changes])."""
    seen = []
    while (f.airborne or f.rolling) and len(seen) < limit:
        t += FRAME
        seen.append(f.step(t))
    return t, seen


def ledger_ok(f):
    lhs = (f.mass_in_caps + f.mass_in_air + f.ledger["floor"] + f.ledger["nib"]
           + f.ledger["faded"] + f.ledger["vanished"])
    return abs(lhs - f.ledger["grown"]) <= 1e-6 * max(1.0, f.ledger["grown"])


def lay(f, hwnd, xs, r=14.0):
    """Balls lying ready on a pile, booked as grown."""
    cap = f.caps[hwnd]
    for x in xs:
        mass = S.ball_mass(r, cap.scale)
        ball = S.Ball(float(x), cap.top - r, r, 0.0, 0.0, hwnd, mass, len(f.balls) + 1, cap.scale,
                      id=900 + len(f.balls))
        f.balls.append(ball)
        f.ledger["grown"] += mass
        f._place(cap, ball, 1.0)


print("\n--- crossing is not pushing ---")
moved = []
for speed in (30, 100, 300, 600, 780):
    for degrees in range(15, 166, 5):
        for up in (1, -1):
            f = field()
            cap = f.add_cap(1, W, 0.0, fill=1.0)
            full = cap.mass
            dx = math.cos(math.radians(degrees)) * 125
            dy = -up * math.sin(math.radians(degrees)) * 125
            push(f, 650 - dx, 650 + dx, 0.0, speed, 390 - dy, 390 + dy)
            if cap.mass != full or f.balls or f.airborne:
                moved.append((speed, degrees, up))
check("no straight pass steeper than 15 degrees moves any snow, at any slow speed", not moved,
      str(moved[:5]))
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
full, heights = cap.mass, list(cap.heights)
push(f, 500, 500 + S.PUSH_START_PX - 2, 0.0)
check("nor does a sideways nudge shorter than a push", cap.heights == heights)
r = random.Random(5)
t = 5000.0
for _ in range(400):
    t += 16.0
    f.pointer(600 + r.choice((-2, 0, 2)), HAND + r.choice((-1, 0, 1)), t)
check("nor a shaky hand resting in it", cap.heights == heights)
push(f, 320, 980, t + 500.0, y0=410)
check("nor a hand moving along the title bar", cap.heights == heights)
push(f, 320, 980, t + 9000.0, y0=350)
check("nor one passing above the snow", cap.heights == heights)
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
lay(f, 1, [650])
push(f, 650, 650, 0.0, y0=430, y1=330)
check("going straight up through a ball leaves it where it lies",
      f.balls[0].x == 650.0 and not f.rolling)

moved = []
for degrees in range(15, 166, 5):
    for off in (-9, 0, 9):
        for speed in (60, 300, 700):
            f = field()
            f.add_cap(1, W, 0.0, fill=1.0)
            lay(f, 1, [650], r=20.0)
            dx, dy = (125 * fn(math.radians(degrees)) for fn in (math.cos, math.sin))
            push(f, 650 + off - dx, 650 + off + dx, 0.0, speed, 385 + dy, 385 - dy)
            if f.balls[0].x != 650.0:
                moved.append((degrees, off, speed))
check("nor does any other straight pass steeper than 15 degrees move it", not moved,
      str(moved[:5]))

print("\n--- starting on a ball ---")
missed = []
for r in (9.0, 14.0, 20.0, 28.0):
    for off in range(-60, int(r / 2) + 1, 4):        # where the hand starts, from its middle
        for speed in (80, 250, 600):
            for d in (1, -1):
                f = field()
                f.add_cap(1, W, 0.0, fill=0.25)
                lay(f, 1, [650], r=r)
                push(f, 650 + d * off, 650 + d * (off + 130), 0.0, speed)
                if len(f.balls) != 1 or (f.balls[0].x - 650) * d < 30 or not ledger_ok(f):
                    missed.append((r, off, speed, d))
check("a hand that starts behind or on a ball takes it along, never walks through it", not missed,
      str(missed[:5]))

print("\n--- pushing ploughs, and makes a ball ---")
for speed in (150, 250, 400):
    for d in (1, -1):
        f = field()
        cap = f.add_cap(1, W, 0.0, fill=1.0)
        f.step(0.0)
        x = start = 290 if d > 0 else 1010
        t, formed, first, heaped, sizes, balanced, wrong = 0.0, None, 0.0, 0.0, [], True, False
        while abs(x - start) < 690:
            t += 16.0
            x += d * speed * 0.016
            f.pointer(round(x), HAND, t)
            f.step(t)
            balanced &= ledger_ok(f)
            if f.balls:
                ball = f.balls[0]
                if formed is None:
                    formed, first = abs(x - start), 2 * ball.r
                sizes.append(ball.r)
                wrong |= (ball.x - x) * d < 0.0
            elif formed is None:
                heaped = max(heaped, max(cap.heights))
        name = f"{speed} px/s {'right' if d > 0 else 'left'}"
        check(f"{name}: a ball forms within 60-100 px", formed and 60 <= formed <= 100,
              str(formed))
        check("...about 18-24 px across, from snow heaped up first",
              18 <= first <= 24 and heaped > S.CAP_PX * 1.2, f"{first:.0f}, {heaped:.0f}")
        check("...and is about 50 px across by the far end",
              sizes and 46 <= 2 * sizes[-1] <= S.BALL_MAX_PX, f"{2 * sizes[-1]:.0f}")
        check("...only ever growing, but for the odd crumb",
              all(b >= a - 0.3 for a, b in zip(sizes, sizes[1:])))
        check("...always ahead of the hand", not wrong)
        rest = [h for i, h in enumerate(cap.heights) if 400 < cap.column_center(i) < 900]
        check("...with a thin rest behind", all(3.0 <= h <= 6.0 for h in rest),
              f"{min(rest):.1f}-{max(rest):.1f}")
        check("...and the ledger balanced all the way", balanced)

f = field()
cap = f.add_cap(1, (100, 400, 1800, 900), 0.0, fill=1.0)
push(f, 90, 1700, 0.0)
check("a ball stops growing at its full size", f.balls
      and abs(2 * f.balls[0].r - S.BALL_MAX_PX) < 1.0, f"{2 * f.balls[0].r:.1f}")
f = field()
cap = f.add_cap(1, W, 0.0, scale=1.5, fill=1.0)
push(f, 280, 900, 0.0, y0=388)
check("on a 150 % monitor it is that much bigger", f.balls and 55 <= 2 * f.balls[0].r <= 84)

f = field()
f.add_cap(1, W, 0.0, fill=1.0)
t, kinds, piles, got = 0.0, [], set(), []
for k in range(70):
    t += 16.0
    got.append(f.pointer(310 + 4 * k, HAND, t))
    ch = f.step(t)
    kinds += [g.kind for g in ch.gestures]
    piles |= ch.balls_moved
check("step() names the pile whose ball moved, and one push gesture",
      piles == {1} and kinds == ["push"], f"{piles} {kinds}")
check("pointer() asks for the timer once snow moves, not before", not got[0] and got[-1])

print("\n--- rolling, resting, spinning ---")
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
t = push(f, 310, 500, 0.0)
ball = f.balls[0]
check("a pushed ball is held, and wants the timer", ball.held and f.rolling)
x, before = ball.x, cap.version
t, seen = settle(f, t)
check("let go, it rolls on a little and stops", 5 < ball.x - x < 120 and ball.vx == 0.0
      and not ball.held, f"{ball.x - x:.0f} px in {len(seen)} steps")
check("at rest it needs no timer and step() has nothing to say",
      not f.rolling and not f.airborne and not f.step(t + FRAME) and not f.step(t + 9000.0))
f = field()
cap = f.add_cap(1, W, 0.0)
lay(f, 1, [500], r=20.0)
ball = f.balls[0]
ball.vx, ball.t = 300.0, 0.0
settle(f, 0.0)
gone = ball.x - 500.0
check("it turns by the distance it rolled", gone > 20
      and abs(ball.angle - (gone / 20.0) % math.tau) < 1e-6, f"{gone:.0f} px, {ball.angle:.2f}")

f = field()
cap = f.add_cap(1, W, 0.0, fill=0.2)
lay(f, 1, [600], r=14.0)
ball, t = f.balls[0], 0.0
for _ in range(80):
    t += S.GROWTH_STEP_MS
    f.grow(t)
top = max(h for i, h in enumerate(cap.heights) if abs(cap.column_center(i) - ball.x) < ball.r)
check("a pile growing under a resting ball does not bury it", ball.y - ball.r < cap.top - top - 14,
      f"{cap.top - top - (ball.y - ball.r):.0f} px of it show")
check("...and it still needs no timer", not f.rolling and ledger_ok(f))

print("\n--- a fast swipe still brushes, and sends a ball rolling ---")
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
lay(f, 1, [600], r=20.0)
push(f, 500, 700, 0.0, speed=2000.0, y0=385)
check("the snow flies and the ball rolls", f.airborne and f.balls[0].vx > 200,
      f"{f.balls[0].vx:.0f} px/s")

print("\n--- balls push balls ---")
f = field()
cap = f.add_cap(1, W, 0.0)
lay(f, 1, [450, 500, 560])
t, apart = 0.0, True
for k in range(60):
    t += 16.0
    f.pointer(380 + 4 * k, HAND, t)
    f.step(t)
    row = sorted(f.balls, key=lambda b: b.x)
    apart &= all(b.x - a.x >= S._touching(a, b) - 0.5 for a, b in zip(row, row[1:]))
check("a hand pushes a whole row of them, none through another", len(f.balls) == 3 and apart
      and min(b.x for b in f.balls) > 600, str([round(b.x) for b in row]))
f = field()
cap = f.add_cap(1, W, 0.0)
lay(f, 1, [450, 540])
f.balls[0].vx, f.balls[0].t = 400.0, 0.0
settle(f, 0.0)
a, b = f.balls
check("a rolling one knocks a resting one on", b.x > 545 and b.x > a.x, f"{a.x:.0f} {b.x:.0f}")

f = field()
cap = f.add_cap(1, (100, 400, 1800, 900), 0.0, fill=1.0)
t = 0.0
for k in range(9):
    t = push(f, 130 + 170 * k, 220 + 170 * k, t + 300.0)
    f.lift()
    t, _ = settle(f, t)
check("never more than six on one pile", len(f.balls) == S.MAX_BALLS and ledger_ok(f),
      str(len(f.balls)))

print("\n--- off either end ---")
for d in (1, -1):
    f = field()
    cap = f.add_cap(1, W, 0.0)
    lay(f, 1, [900 if d > 0 else 400], r=20.0)
    seed = f.balls[0].seed
    start = 850 if d > 0 else 450
    push(f, start, start + d * 160, 0.0)
    falling = [c for c in f.chunks if c.kind == "ball"]
    check(f"pushed past the {'right' if d > 0 else 'left'} end it tips off",
          not f.balls and len(falling) == 1)
    c = falling[0]
    check("...the same ball: its size, its texture, turning the way it went",
          abs(c.r - 20.0) < 0.5 and c.seed == seed and c.spin * d > 0 and c.vx * d > 0
          and c.size == 2 * c.r)
    _t, seen = settle(f, 1000.0)
    check("...and it falls to the floor, where it breaks up",
          f.ledger["floor"] > 0 and not f.balls and ledger_ok(f))

for label, crowd, stays in (("with room", [], True),
                            ("full of balls", [660 + 150 * k for k in range(6)], False)):
    f = field()
    f.add_cap(1, (300, 300, 800, 500), 0.0)
    low = f.add_cap(2, (600, 700, 1700, 1000), 0.0, fill=0.5)
    lay(f, 2, crowd)
    lay(f, 1, [740], r=20.0)
    t = push(f, 690, 815, 0.0, y0=292)
    _t, seen = settle(f, t)
    landed = [ld for ch in seen for ld in ch.landed if ld.kind == "ball"]
    burst = [ld for ch in seen for ld in ch.landed if ld.mode == "burst"]
    on = f.balls_on(2)
    if stays:
        check("on a lower pile with room it stays a ball", len(on) == 1 and landed
              and landed[0].where == "cap" and landed[0].hwnd == 2 and not burst)
    else:
        check("on one that is full of them it bursts into lumps",
              len(on) == 6 and not landed and len(burst) > 2, f"{len(burst)} lumps")
    check("...and nothing is lost", ledger_ok(f))

print("\n--- the window goes, and its balls with it ---")


def on_window(seed=3):
    g = field(seed)
    g.sync([(1, W, False, False)], 0.0)
    lay(g, 1, [400, 700])
    return g


f = on_window()
f.sync([(1, (420, 430, 1120, 930), False, False)], 1000.0)
check("moved: they fall", not f.balls and sum(c.roller for c in f.chunks) == 2 and ledger_ok(f))
f = on_window()
f.sync([], 1000.0)
check("closed: they fall", not f.balls and sum(c.roller for c in f.chunks) == 2 and ledger_ok(f))
f = on_window()
f.sync([(1, (0, 0, 1920, 1080), True, False)], 1000.0)
check("maximised: they fall", not f.balls and sum(c.roller for c in f.chunks) == 2
      and ledger_ok(f))
f = on_window()
f.sync([(1, (300, 400, 550, 900), False, False)], 1000.0)
check("resized: only the one past the new edge does", [b.x for b in f.balls] == [400.0]
      and sum(c.roller for c in f.chunks) == 1 and ledger_ok(f))
f = on_window()
f.remove_cap(1)
check("a pile that is simply forgotten takes them along", not f.balls and not f.chunks
      and ledger_ok(f))

print("\n--- behind other windows, and Nib's feet ---")
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
cap.covered = [(500.0, 1000.0)]
heights = list(cap.heights)
push(f, 550, 900, 0.0)
check("snow behind another window cannot be pushed", cap.heights == heights and not f.balls)
f = field()
cap = f.add_cap(1, W, 0.0)
f.set_dent(1, (600.0, 650.0))
lay(f, 1, [450], r=20.0)
push(f, 400, 640, 0.0)
check("a ball stops at Nib's feet", f.balls[0].x + f.balls[0].r <= 601,
      f"{f.balls[0].x + f.balls[0].r:.0f}")

print("\n--- Cap.dirty ---")
f = field()
cap = f.add_cap(1, W, 0.0, fill=1.0)
check("a new pile is dirty all along, once", cap.take_dirty() == (0, cap.n)
      and cap.dirty is None and cap.take_dirty() is None)
t, right_span, widest = 0.0, True, 0
for k in range(120):
    before = list(cap.heights)
    t += 16.0
    f.pointer(310 + 4 * k, HAND, t)
    f.step(t)
    changed = [i for i in range(cap.n) if cap.heights[i] != before[i]]
    span = cap.take_dirty()
    if changed:
        right_span &= span is not None and span[0] <= changed[0] and changed[-1] < span[1]
        widest = max(widest, span[1] - span[0])
check("the span always holds every column that changed", right_span)
check("...and is a small part of the pile", 0 < widest < cap.n / 2, f"{widest} of {cap.n}")

print("\n--- a long random afternoon ---")
broke = high = many = deep = False
for seed in range(12):
    r = random.Random(seed)
    f = field(seed)
    wins = []
    for h in range(1, 4):
        x, y = r.randint(0, 1200), r.randint(100, 700)
        wins.append((x, y, x + r.randint(200, 900)))
        f.add_cap(h, (x, y, wins[-1][2], y + 300), 0.0, fill=r.random(), scale=r.choice((1, 1.5)))
    t = 0.0
    for _ in range(60):
        left, y, right = r.choice(wins)
        t = push(f, r.randint(left - 20, right + 20), r.randint(left - 20, right + 20), t + 150.0,
                 r.choice((100, 300, 600, 2000)), y - r.randint(0, 15))
        if r.random() < 0.3:
            t += S.GROWTH_STEP_MS
            f.grow(t)
        broke |= not ledger_ok(f)
        for cap in f.caps.values():
            high |= max(cap.heights) > S.CAP_MAX_PX * cap.scale + 1e-6 or min(cap.heights) < 0.0
            many |= len(f.balls_on(cap.hwnd)) > S.MAX_BALLS
            deep |= any(b.y + b.r > cap.top + 1e-6 for b in f.balls_on(cap.hwnd))
    t, _ = settle(f, t, 3000)
    broke |= f.rolling or f.airborne
check("no snow made or lost, and it always comes to rest", not broke)
check("no pile above its limit or below nothing", not high)
check("never too many balls, and none sunk into its window", not many and not deep)

print("\n" + "=" * 60)
print("FAILURES: " + ", ".join(fails) if fails else "snow rolling OK")
sys.exit(1 if fails else 0)
