"""Rolling snow on screen: a push redraws only its part of the pile, a ball at rest costs no timer
and never takes a click, it is clipped and hidden with its pile, goes over to the flight layer when
it tips off, and can be rolled by hand in play mode.

Like ``smoke_snow_overlay``: a real ``QApplication`` over a synthetic window stack and a synthetic
pointer, so neither the real desktop's windows nor the real mouse have a say.
"""

import ctypes
import os
import random
import sys
import time
from ctypes import wintypes
from pathlib import Path

os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "0")
SRC = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, SRC)
os.chdir(SRC)

import win_integration as win  # noqa: E402

win.enable_dpi_awareness()

from PySide6.QtCore import QEvent, QPointF, QRect, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import snow  # noqa: E402
import snow_overlay as SO  # noqa: E402

fails = []


def check(label, cond, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (f"  [{detail}]" if detail else ""))
    if not cond:
        fails.append(label)


app = QApplication(sys.argv)


def pump(ms):
    pump_until(lambda: False, ms)


def pump_until(cond, ms):
    deadline = time.monotonic() + ms / 1000.0
    while time.monotonic() < deadline:
        if cond():
            return True
        app.processEvents()
        time.sleep(0.003)
    return cond()


MONS = SO.desktop_monitors()
MON = next((m for m in MONS if m.info is not None and m.info.primary), MONS[0])
S = MON.scale
mleft, mtop, mright, mbottom = MON.rect
KEY = 0x7FFF0061                   # a key, never a real window: the stack is ours
RECT = (mleft + int(260 * S), mtop + int(260 * S), mleft + int(860 * S), mtop + int(600 * S))
STACK = [(KEY, RECT, False, False)]
AWAY = (mright - 3, mbottom - 3)
HAND = RECT[1] - int(8 * S)        # in the snow, 8 px above the window's edge
STATE = {"cursor": AWAY, "fullscreen": False}
ov = SO.SnowOverlay(stack=lambda: list(STACK), monitors=lambda: MONS,
                    fullscreen=lambda m: STATE["fullscreen"] and m is MON,
                    cursor=lambda: STATE["cursor"],
                    glance=lambda: (tuple(STACK), STATE["fullscreen"]), rng=random.Random(3))


def fresh(fill=1.0):
    """A pile with no balls on it and nothing in the air."""
    ov.field.balls.clear()
    ov.field.chunks.clear()
    ov.field.add_cap(KEY, RECT, ov._now_ms(), scale=S, fill=fill)
    ov._tick_stack()
    return ov.field.caps[KEY]


def lay(x, r=20.0):
    """A ball lying ready on the pile."""
    r *= S
    ball = snow.Ball(float(x), 0.0, r, 0.0, 0.0, KEY, snow.ball_mass(r, S), 7, S,
                     id=9000 + len(ov.field.balls))
    ov.field.balls.append(ball)
    ov.field.ledger["grown"] += ball.mass
    ov.field._place(ov.field.caps[KEY], ball, 1.0)
    ov._update(KEY)
    return ball


def roll(ball, speed):
    ball.vx, ball.t = speed * S, ov._now_ms()
    ov._start_anim()


def hand(x0, x1, speed=300.0):
    """The pointer goes along the pile at ``speed`` px/s, sampled by the overlay's own timer."""
    t0 = time.monotonic()
    ov._near_until = ov._now_ms() + 60_000
    ov.pointer_timer.start()
    gone = 0.0
    while gone < abs(x1 - x0):
        gone = min(abs(x1 - x0), (time.monotonic() - t0) * speed * S)
        STATE["cursor"] = (int(x0 + (gone if x1 > x0 else -gone)), HAND)
        app.processEvents()
        time.sleep(0.003)


def away():
    # Lifted first, or the leap to the corner would be a swipe through the ball.
    ov.field.lift()
    STATE["cursor"] = AWAY
    ov._near_until = 0.0


def timers():
    return {name: getattr(ov, name).isActive()
            for name in ("anim_timer", "pointer_timer", "linger_timer")}


def alpha(x, y):
    """How solid the strip is at a screen point, drawn as its window draws it."""
    strip = ov.strips[KEY]
    return strip.grab().toImage().pixelColor(int(x) - strip.x(), int(y) - strip.y()).alpha()


print("--- a push on screen ---")
ov.set_state(active=True, growing=False)
cap = fresh()
strip = ov.strips[KEY]
whole = []
_real_render = SO.render_cap
SO.render_cap = lambda c: (whole.append(c.hwnd), _real_render(c))[1]
hand(RECT[0] - 10, RECT[0] + int(300 * S))
SO.render_cap = _real_render
ball = ov.field.balls[0] if ov.field.balls else None
check("a slow hand along the pile makes a ball, and the strip draws it",
      ball is not None and len(strip.balls) == 1)
check("the pile is never drawn afresh for it, only where it changed", not whole, str(len(whole)))
away()
check("the ball comes to rest",
      pump_until(lambda: not ov.field.rolling and not ov.field.airborne, 8000))
check("at rest every animation timer stops",
      pump_until(lambda: not any(timers().values()), SO.FLIGHT_LINGER_MS + 3000), str(timers()))
check("...and no flight layer is left", not ov.flights)
check("the picture updated in parts is the one a whole render gives",
      strip.image == SO.render_cap(cap) and strip.version == cap.version)
if ball is not None:
    left, top, right, bottom = ball.rect()
    check("the ball lies inside its strip",
          strip.geometry().contains(QRect(left, top, right - left, bottom - top)))

    print("\n--- never takes a click ---")
    user32 = ctypes.windll.user32
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    spots = [(ball.x + i * ball.r / 2, ball.y + j * ball.r / 2)
             for i in (-1, 0, 1) for j in (-1, 0, 1)]
    check("the ball is painted, solidly", all(alpha(*spot) > 240 for spot in spots))
    found = {int(user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(int(x), int(y))), 2)
                 or 0) for x, y in spots}
    check("WindowFromPoint never finds the strip there", strip.hwnd() not in found)

    print("\n--- clipped like the pile ---")
    STACK.insert(0, (KEY + 1, (int(ball.x), RECT[1] - int(200 * S), int(ball.x + 300 * S),
                               RECT[1] + int(100 * S)), True, False))
    ov._tick_stack()
    check("the half of a ball behind a window in front is not drawn, the other half is",
          alpha(ball.x + ball.r / 2, ball.y) == 0 and alpha(ball.x - ball.r / 2, ball.y) > 240)
    STACK.pop(0)
    ov._tick_stack()
    check("...and is again once that window goes", alpha(ball.x + ball.r / 2, ball.y) > 240)

print("\n--- resting in the middle of a push ---")
cap = fresh()
hand(RECT[0] - 10, RECT[0] + int(150 * S))
spot, count = STATE["cursor"], len(ov.field.balls)
ov._near_until = 0.0
STATE["cursor"] = (spot[0] + 1, spot[1])
pump(SO.NEAR_LINGER_MS + 600)
check("a hand resting mid-push is still watched, so its ball does not slip past it",
      count == 1 and ov.field.pushing == KEY and ov.pointer_timer.isActive())
away()
check("...and not once it has gone", pump_until(lambda: not any(timers().values()),
                                                SO.FLIGHT_LINGER_MS + 6000), str(timers()))

print("\n--- frozen, under Nib, hidden ---")
cap = fresh()
ball = lay(RECT[0] + 300 * S)
heights = list(cap.heights)
ov.set_state(active=True, frozen=True)
hand(RECT[0] - 10, RECT[0] + int(200 * S), 600.0)
check("frozen (focus, paused, ghost): nothing is pushed",
      cap.heights == heights and not ov.field.pushing and not ov.pointer_timer.isActive())
ov.set_state(active=True, growing=False)
ov._over_own = lambda x, y: True
hand(RECT[0] - 10, RECT[0] + int(200 * S), 600.0)
del ov._over_own
check("nor is snow under one of Nib's windows", cap.heights == heights)
away()
roll(ball, 500.0)
pump(60)
ov.set_state(active=True, hidden=True)
x = ball.x
pump(200)
check("hidden mid-roll: off the screen, still, and no timer",
      not strip.isVisible() and ball.x == x and not any(timers().values()), str(timers()))
ov.set_state(active=True, growing=False)
check("...back, it rolls on", strip.isVisible() and ov.anim_timer.isActive())
check("...and comes to rest", pump_until(lambda: not ov.anim_timer.isActive(), 4000)
      and ball.x > x)
STATE["fullscreen"] = True
ov._tick_stack()
check("behind a fullscreen app it is hidden", not strip.isVisible())
STATE["fullscreen"] = False
ov._tick_stack()
fresh(0.0)
lay(RECT[0] + 200 * S)
check("a ball on an edge with no snow left still shows",
      strip.isVisible() and len(strip.balls) == 1)

print("\n--- off the end ---")
fresh(0.0)
ball = lay(RECT[2] - 60 * S)
roll(ball, 450.0)
check("it tips into the air",
      pump_until(lambda: any(c.roller for c in ov.field.chunks), 2000))
flying = [c for c in ov.field.chunks if c.roller]
pump(80)
check("a flight layer carries it, at the size it had",
      bool(ov.flights) and bool(flying)
      and ov._sprite(flying[0]).width() == round(2 * ball.r) + 2)
check("...and the strip has let go of it", pump_until(lambda: not strip.balls, 300))
check("then the layer and the timer go",
      pump_until(lambda: not ov.flights and not ov.anim_timer.isActive(), 15_000))

print("\n--- play mode ---")
cap = fresh()
ball = lay(RECT[0] + 300 * S)
check("it starts", ov.start_play())
pump(50)
layer = ov.flights[MONS.index(MON)]


def mouse(kind, x, y, down=False):
    etype = {"press": QEvent.MouseButtonPress, "move": QEvent.MouseMove,
             "release": QEvent.MouseButtonRelease}[kind]
    QApplication.sendEvent(layer, QMouseEvent(
        etype, QPointF(x - layer.origin[0], y - layer.origin[1]), QPointF(x, y),
        Qt.NoButton if kind == "move" else Qt.LeftButton,
        Qt.LeftButton if down else Qt.NoButton, Qt.NoModifier))


def closed():
    return layer.cursor().shape() == Qt.ClosedHandCursor


check("an open hand", layer.cursor().shape() == Qt.OpenHandCursor)
start = ball.x
mouse("press", ball.x, ball.y, True)
check("a press on a ball takes hold of it, and scoops nothing",
      ov.field.ball is None and ov.field.pushing == KEY and closed())
for k in range(1, 16):
    mouse("move", start + 6 * k * S, ball.y, True)
    pump(12)
far = ball.x
for k in range(1, 16):
    mouse("move", start + (90 - 8 * k) * S, ball.y, True)
    pump(12)
check("it rolls under the hand, there and back", far > start + 60 * S and ball.x < far - 60 * S,
      f"{start:.0f} {far:.0f} {ball.x:.0f}")
mouse("release", ball.x, ball.y)
check("let go, the hand opens", not ov.field.pushing and not closed())
pump_until(lambda: not ov.anim_timer.isActive(), 4000)
balls = len(ov.field.balls)
for k in range(60):
    mouse("move", RECT[2] - (10 + 4 * k) * S, HAND)
    pump(12)
check("a slow hand pushes with no button held, closed while it does",
      len(ov.field.balls) > balls and closed())
QApplication.sendEvent(layer, QEvent(QEvent.Leave))
check("...and lets go when it leaves the layer", not ov.field.pushing and not closed())
pump_until(lambda: not ov.anim_timer.isActive(), 6000)
cap = fresh()
full = cap.mass
for k in range(12):
    mouse("move", RECT[0] + 40 * k * S, HAND)
    pump(12)
check("a fast hand on its way somewhere brushes nothing",
      cap.mass == full and not ov.field.airborne)
mouse("press", RECT[0] + 200 * S, HAND, True)
check("a press on the snow still scoops", ov.field.ball is not None and closed())
for k in range(5):
    mouse("move", RECT[0] + (200 + 20 * k) * S, HAND - 40 * S, True)
    pump(12)
mouse("release", RECT[0] + 300 * S, HAND - 40 * S)
check("...and letting go still throws", ov.field.ball is None and ov.field.airborne
      and not closed())
ov.end_play()
check("over: nothing held, nothing taking clicks", not ov.field.pushing
      and not any(f.takes_input for f in ov.flights.values()))
ov.shutdown()

print("\n" + "=" * 60)
print("FAILURES: " + ", ".join(fails) if fails else "snow rolling on screen OK")
sys.exit(1 if fails else 0)
