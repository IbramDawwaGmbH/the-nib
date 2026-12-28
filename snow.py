"""Christmas snow: the piles on your windows, and the snow you knock off them.

Snow lives in *caps* on the top edges of windows. A cap is a height map - one height per narrow
column, in physical px - with an overhang past each side of the window, a few icicles hanging from
the overhangs, and a lip that droops a few px into the window. Caps grow slowly and silently, and
nothing here is in the air unless you, or a window that moved, put it there (the optional falling
flakes are :mod:`snow_flakes`' alone: they never land and add nothing to a cap):

*   **Brush**: a fast sideways pass of the pointer through a pile knocks off the snow above the
    pointer's line, as chunks that fly off sideways and fall down the front of the window.
*   **Flick**: a fast upward pass through a pile throws the snow it went through into the air with
    the pointer's velocity (clamped); it comes back down on whatever is underneath.
*   **Push**: slow, sideways travel inside a pile ploughs it: the snow is heaped up ahead of the
    pointer and a thin rest stays behind. A short push gathers enough for a ball (:class:`Ball`),
    which rolls along ahead of the pointer and grows by the snow it takes in.
*   Someone heading for a button crosses a pile without touching it: a push only begins after
    ``PUSH_START_PX`` of mostly sideways travel inside the snow, or half of that on a ball.

Airborne chunks fall under gravity and land on a cap (adding to it), on the floor (the work area's
bottom, where they are gone), or on Nib, whose rectangle the view hands in.

This module is only the model, the way :class:`guard_fx.BackgroundFx` is the guard's: it draws
nothing and imports no Qt. It reads no clock (every call takes ``now_ms``) and no global RNG (the
field takes an ``rng``; each cap's own shape and growth noise come from ``random.Random(hwnd)``, so
a window keeps the same look and a test replays exactly). That is what lets
``tests/smoke_snow.py`` simulate twenty minutes of growth and a hundred thrown chunks in no time.

Why it is shaped the way it is - the cost model (measured in WP0, see
``plans/CHRISTMAS-SNOW-PLAN.md`` 1.6):

    A resting cap is a strip window with a pre-rendered pixmap: it costs nothing at all until its
    shape changes, and then one re-render (~1.5 ms) and one small repaint (~0.5 ms). So the model
    reports *which caps changed* (``Changes.caps``, and ``Cap.version`` for a pixmap cache) and
    never anything per frame for a cap that did not.

    Airborne snow is painted on a temporary full-monitor flight layer, where a whole-window repaint
    costs 4-9 ms (almost all of it the layered-window flush) but a dirty box a fraction of a ms. So
    the model reports the chunks' dirty boxes per monitor, grouped by the stroke that threw them -
    a merged box over two bursts at opposite ends of a monitor would be a near full-window flush.
    The boxes cover where each chunk was *and* is, so a chunk that lands is erased exactly once.

    The animation timer only runs while something is airborne (:attr:`SnowField.airborne`); at rest
    there are zero ticks. Growth is a separate, slow call (:meth:`SnowField.grow`) that advances at
    most one step per cap per call, so it counts time the snow was *showing* - the view simply does
    not call it while snow is hidden, static or on battery - and a long gap never catches up in one
    lurch.

    The budget (``CHUNK_BUDGET`` per monitor, oldest fade first) bounds the flight layer's cost: 100
    chunks at 30 FPS measured ~8 % of one core. A chunk's *mass* is independent of its drawn size
    (a wide cap holds more snow than a hundred lumps could show), and every gram is accounted for
    in :attr:`SnowField.ledger`, so a test can check snow is neither made nor lost by accident.

Coordinates are physical px, virtual-desktop absolute (a monitor may sit at a negative origin), and
rectangles are ``(left, top, right, bottom)`` like everything in :mod:`win_integration`. Sizes
below are at 96 DPI and scaled by each cap's ``scale``. Velocities are px/s, times ms.

The desktop comes in through :meth:`SnowField.sync`, handed ``win_integration.list_window_stack()``
at 2 Hz: it gives new windows caps, makes a moved, closed, minimised or maximised window's pile
fall and a resized one's cut-off span, fills each cap's ``covered`` spans and ``occluders`` from
the windows in front, and names the monitors something covers whole. :func:`clip` turns a cap's
extent and occluders into the rectangles the view may draw.

Nib's side (WP5): :meth:`SnowField.set_dent` notes the pile he stands on, :meth:`SnowField.puff`
kicks a little snow up from his feet when he plays, and :meth:`SnowField.fullness` says whether
the window under him is snowy. Painting is :mod:`snow_overlay`'s; the growth and icicle rates are
measured by ``tests/snow_rate.py``.

Balls (``plans/SNOW-ROLLING-PLAN.md`` R1) lie in :attr:`SnowField.balls`, each on one pile. A free
one rolls on until friction stops it, balls push each other, and one that passes the end of its
window tips off into the air as a :class:`Chunk` of kind ``"ball"``; it lands on a lower pile as a
ball again if there is room, or bursts into lumps. ``Changes.balls_moved`` names the piles whose
balls moved, and :attr:`SnowField.rolling` says whether any still is: like airborne snow, a moving
ball needs the animation timer, and a resting one needs nothing.

The ground (R3): the pile along the top of a taskbar is a cap like any other, under a negative key
(:func:`ground_key`: ``-(monitor index + 1)``, so it never meets a window's handle), low, level to
both ends of its screen and in front of every ordinary window. :meth:`SnowField.set_ground` says
where the taskbars are; :meth:`SnowField.sync` leaves these caps alone but for what covers them.

Nib and the balls (R4): one that rolls against his feet stops there and is reported once as a
:class:`Landing` (``where`` ``"nib"``, ``mode`` ``"roll"``); :meth:`SnowField.kick` sends it away
and :meth:`SnowField.nib_push` starts a small one of his own. A ball set down gently on another in play
mode makes a :class:`Snowman`, which lasts an hour unless something knocks it over.

Play mode (WP6): :meth:`SnowField.scoop` packs a snowball from the pile under a press,
:meth:`SnowField.carry` moves it with the pointer and :meth:`SnowField.throw` lets it fly at the
pointer's velocity, as a chunk of kind ``"ball"``; one that crosses Nib lands on him like any
other snow. The input itself is the view's: this module never sees a click.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

Rect = tuple[int, int, int, int]

# --- the cap's shape (96-DPI px, scaled per cap) ----------------------------------------------

#: Width of one height-map column. A few px, well below the look's detail, so the view can draw a
#: smooth mound from it rather than steps.
COLUMN_PX = 3.0

#: Full grown height in the middle of a cap (the plan's 24-30 px).
CAP_PX = 26.0

#: Landed snow may pile above the grown height up to this, so a throw visibly adds to a cap; a
#: chunk that finds no room there keeps falling rather than vanishing.
CAP_MAX_PX = 39.0

#: Overhang past each side of the window, seeded per window.
OVERHANG_PX = (10.0, 20.0)

#: The ends of a cap round off over about its own height: quarter-circle corners.
CORNER_PX = 24.0

#: A gentle seeded unevenness along the top, as a fraction of the height.
WAVE = 0.08

#: How far the snow droops into the window below its top edge at full height, and the zone at the
#: right-hand end where it never does: three 46 px caption buttons (minimise, maximise, close).
LIP_PX = 3.0
CAPTION_ZONE_PX = 138.0

#: Icicles: per overhang, their full lengths and widths, seeded per window. Each hangs from an
#: overhang column outside the window and needs that column to hold snow (``ICICLE_SUPPORT``) or
#: it snaps off.
ICICLES_PER_SIDE = (2, 4)
ICICLE_LEN_PX = (8.0, 28.0)
ICICLE_W_PX = (3.0, 6.0)
ICICLE_STEP_PX = 2.0
ICICLE_GROW_FILL = 0.6      # the overhang above must be this full before an icicle lengthens
ICICLE_SUPPORT_PX = 2.0

# --- growth ------------------------------------------------------------------------------------

#: One growth step per cap per this; each step is one pixmap re-render, never animated, no flakes.
#: Steps ease out: a column's step is ``target / GROWTH_STEPS * 2 * sqrt(1 - fill)`` (twice the
#: even pace when bare, slowing as it fills, never under ``GROWTH_MIN_PACE`` of it), so a fresh
#: pile reads as snow within half a minute and is full in about 3 (the owner asked for 3, not
#: the first design's 20). Measured by ``tests/snow_rate.py`` (an 800 px window at 96 DPI,
#: medians of 12 windows): the middle of the pile at 3 px after 0.2 min, 6 px after 0.5, 10 px
#: after 0.7, 20 px after 1.6, full after 3.0, whether ``grow`` runs every 0.5 s, 2 s or 4.5 s.
GROWTH_STEP_MS = 4_500
GROWTH_STEPS = 42
GROWTH_MIN_PACE = 0.35
GROWTH_NOISE = 0.25          # each column's step is +-25 %, so the top fills in unevenly
#: Icicles lengthen by ``ICICLE_STEP_PX`` per this, once the overhang above them is
#: ``ICICLE_GROW_FILL`` full: the first is 4 px long 1.4 minutes in, and the last is at its full
#: length (8-28 px) after about 3 (``tests/snow_rate.py``).
ICICLE_STEP_MS = 9_000

# --- gestures ----------------------------------------------------------------------------------

#: A deliberate pass: faster than this, in px/ms (plan 1.1, "above ~0.8 px/ms sideways").
BRUSH_SPEED = 0.8
FLICK_SPEED = 0.8

#: Pointer speed is measured over at least this long a stretch of samples, and the stretch must
#: travel at least ``MIN_TRAVEL_PX``: two samples a millisecond apart and 1 px apart read as
#: 1 px/ms, which is jitter, not a swipe.
VELOCITY_WINDOW_MS = 16
MIN_SPAN_MS = 4
MIN_TRAVEL_PX = 4.0

#: Samples further apart than this are not one movement (the pointer is not polled at rest, so the
#: first sample after a pause may be anywhere): history is dropped and nothing is brushed.
MAX_SAMPLE_GAP_MS = 100

#: A brush reaches this far below the snow line (into the lip); the band right around the pointer
#: is knocked off with what is above it.
BRUSH_REACH_PX = 2.0
BRUSH_BAND_PX = 2.0

#: A flick scoops this far either side of where the pointer went up through the pile.
FLICK_HALF_W_PX = 9.0

# --- chunks ------------------------------------------------------------------------------------

#: Per monitor (plan 1.6: 100 chunks at 30 FPS cost ~8 % of one core on the flight layer).
CHUNK_BUDGET = 100

#: Drawn diameter range; the mass of a typical lump (a 12 px disc) sets how many a release makes.
CHUNK_PX = (6.0, 18.0)
TYPICAL_CHUNK_MASS = math.pi * 6.0 * 6.0
MAX_PER_RELEASE = 40

GRAVITY_PX_S2 = 2000.0
TERMINAL_PX_S = 1000.0
MAX_THROW_PX_S = 650.0       # plan 1.6: "thrown up to ~650 px/s"
BRUSH_CARRY = 0.5            # a brushed chunk leaves at this fraction of the pointer's speed
BRUSH_MAX_PX_S = 700.0
BRUSH_POP_PX_S = (60.0, 220.0)
JITTER_PX_S = 40.0
AIR_DRAG = 0.6               # per second, on the horizontal speed only
MAX_STEP_MS = 100            # a stalled timer does not teleport chunks
SUBSTEP_MS = 34
MAX_AIR_MS = 12_000          # belt and braces: nothing stays airborne forever

#: Frame rate while anything is airborne (plan 1.4/1.6); the timer is stopped otherwise.
FPS = 30
FPS_BATTERY = 20

# --- the window stack (:meth:`SnowField.sync`) -------------------------------------------------

#: A window smaller than this gets no pile (it still hides the piles behind it): menus, tooltips
#: and toasts come and go too fast to be worth snowing on, and a pile wider than its window would
#: look silly. 96-DPI px, scaled by the monitor's.
CAP_MIN_W_PX = 120.0
CAP_MIN_H_PX = 60.0

#: At most this many piles at once (plan section 5: a strip window each, ~0.8 MB). When there are
#: more windows than that, the ones whose top edge shows most go first (the pile is what shows,
#: not the window), then the largest; a window that already has a pile keeps it, unless all of its
#: top edge is behind other windows and a window whose top shows is waiting for the place.
MAX_CAPS = 30

#: A window in front hides a column of a pile when it reaches down into this band above the
#: window's top edge - the lower half of a grown pile, where the snow mostly is. One that only
#: grazes the top of a tall pile leaves it brushable; the view clips the drawing exactly anyway
#: (:attr:`Cap.occluders`, :func:`clip`), this is only what brushing and landing go by.
COVER_BAND_PX = CAP_PX / 2.0

#: A pile holding less than this fraction of its full grown snow does not fall when its window
#: moves, closes or is maximised: it simply goes. That is what keeps a window dragged across the
#: screen from spraying chunks on every 2 Hz pass - the pile it regrows at each new spot is bare
#: (``RESPAWN_HOLD_MS``), so only the first pass, the one that tears the real pile off, throws
#: anything. 0.2 is about five growth steps, some twenty seconds of showing (it was 0.1 while
#: growth went at an even pace; the eased steps reach 0.1 in a minute).
QUIET_FRACTION = 0.2

#: A pile that just moved does not grow again for this long, whatever its growth schedule was, so
#: a slow drag does not grow a little pile at each stop and throw it at the next.
RESPAWN_HOLD_MS = GROWTH_STEP_MS

#: When this many piles' windows vanish in one pass, and more than half of all piles, it is a
#: switch of virtual desktop (every window cloaked at once) or a session lock, not someone closing
#: windows: the piles go quietly instead of throwing the whole budget over the new desktop.
MASS_EXIT_CAPS = 3

# --- Nib (WP5) ---------------------------------------------------------------------------------

#: The puff of snow he kicks up when he plays in it: a few small lumps thrown up from his feet.
#: New snow (booked as grown), and it never lands on him.
PUFF_CHUNKS = 5
PUFF_MASS = TYPICAL_CHUNK_MASS * 0.3
PUFF_UP_PX_S = (260.0, 420.0)
PUFF_SIDE_PX_S = 140.0

# --- play mode: the snowball (WP6) ------------------------------------------------------------

#: A press on a pile scoops a snowball: up to ``SNOWBALL_MASS`` of snow from the columns within
#: ``SCOOP_HALF_W_PX`` of the press, taken evenly from their tops so the pile keeps its shape. A
#: press may land ``SCOOP_REACH_PX`` above the snow or below the window's edge and still count -
#: a pile is a thin thing to aim at - but a pile with less than ``SCOOP_MIN`` of a ball under it
#: gives nothing: a ball of nothing would land with nothing.
SNOWBALL_MASS = TYPICAL_CHUNK_MASS * 1.5
SNOWBALL_PX = 16.0           # drawn diameter, whatever it weighs: a snowball is a snowball
SCOOP_HALF_W_PX = 15.0
SCOOP_REACH_PX = 10.0
SCOOP_MIN = 0.25

#: Letting go throws it at the pointer's velocity over the last ``THROW_WINDOW_MS`` of the drag,
#: clamped to ``SNOWBALL_MAX_PX_S``: far faster than a flick (``MAX_THROW_PX_S``), or it could not
#: reach him across a screen. A packed ball also slows far less in the air than a loose lump.
THROW_WINDOW_MS = 80
SNOWBALL_MAX_PX_S = 1800.0
SNOWBALL_DRAG = 0.15

# --- pushing and rolling (plans/SNOW-ROLLING-PLAN.md, R1) ---------------------------------------

#: A push begins only after this much sideways travel inside the snow, drifting up or down by no
#: more than ``PUSH_DRIFT_PX`` and within ``PUSH_ARM_MS``. People cross a window's top edge all day
#: to reach tabs and the close button: anything steeper than about 1 in 5 never becomes a push.
PUSH_START_PX = 24.0
PUSH_DRIFT_PX = 5.0
PUSH_ARM_MS = 1500

#: Starting on a ball rather than in the snow, half of that is enough (and half the drift, so the
#: slope that counts as crossing is the same): a hand that rested beside its ball would otherwise
#: be past the small ones before it pushed anything.
BALL_START = 0.5

#: Once pushing, the hand may ride this far above a full pile or below the window's edge (the snow
#: under it has gone, so "inside the snow" no longer says anything), and may wobble back this far
#: before it counts as turning round, which needs a new start.
PUSH_ABOVE_PX = 12.0
PUSH_BELOW_PX = 8.0
PUSH_TURN_PX = 6.0

#: Mid-push the swipe takes over this much later than ``BRUSH_SPEED``: a hand that pushes briskly
#: spikes past it for a sample or two, and that must not blow its own ball away.
PUSH_BRUSH_FACTOR = 1.4

#: The hand's speed is smoothed over about this long before a ball inherits it: at a slow hand's
#: 1-2 whole px a sample, one sample's speed is mostly rounding.
PUSH_SPEED_MS = 40.0

#: What ploughing leaves behind, and the slope of the face it cuts in the snow ahead.
REST_PX = 4.0
PLOUGH_SLOPE = 1.6
PLOUGH_AHEAD_PX = 3.0        # the face starts this far ahead of the hand

#: A small ball is pushed along on a gentler ramp of snow (``RAMP_SLOPE``, reaching back under it);
#: by ``LOW_BALL_PX`` across it stands taller than the pile, and rolls on the rest it leaves with
#: the face just touching its front. In between it settles from one to the other. Either way it
#: lies on something: on a steep face alone it would hang in the air behind it.
RAMP_SLOPE = 0.8
LOW_BALL_PX = 32.0

#: Ploughed snow is heaped over this far ahead, highest near the hand, until it makes a ball.
HEAP_REACH_PX = 78.0

#: Diameters, 96-DPI px: a ball forms at the first and stops taking snow in at the second.
BALL_MIN_PX = 18.0
BALL_MAX_PX = 56.0

#: ...and never before this much of ploughing, so the snow is seen to heap up first.
PLOUGH_MIN_PX = 40.0

#: A ball of radius ``r`` holds ``BALL_PACK * r^3`` px^2 of pile snow (at 96 DPI): with the cube of
#: its radius, like a real one, so a small ball grows quickly and a big one slowly. Set so one
#: full 700 px pile makes a ball of about 50 px; see the numbers in ``tests/smoke_snow_roll.py``.
BALL_PACK = 0.88

#: At most this many balls on one pile; past that a push only heaps the snow up.
MAX_BALLS = 6

#: A ball is pushed from this fraction of its radius behind its middle (the hand overlaps its
#: trailing side) and slides into that place over a few px rather than jumping there.
GRIP = 0.6
GRIP_REACH = 0.5             # a hand this far (in radii) past its middle still has hold of it
GRIP_EASE = 0.5
GRIP_SLACK_PX = 2.0

#: A pushed ball that hears no more from the hand for this long is let go of.
HOLD_MS = 60

#: A ball pressed on in play mode (:meth:`SnowField.grab`) stays put until the hand has gone this
#: far, so a plain click on one does not nudge it.
GRAB_START_PX = 3.0

#: A free ball slows by this much and lies still below ``ROLL_STOP_PX_S``: a 300 px/s push rolls
#: on for about 65 px.
ROLL_FRICTION_PX_S2 = 700.0
ROLL_STOP_PX_S = 12.0
ROLL_MAX_PX_S = 650.0
KICK = 0.6                   # a swipe through a ball sends it off at this much of the hand's speed

#: How deep a ball sits in what it lies on, as a fraction of its radius, and how fast it sinks or
#: climbs to its place (a time constant).
BALL_SINK = 0.15
SETTLE_MS = 60.0
SETTLED_PX = 0.4

#: Balls touch at this fraction of their radii: snow gives a little.
BALL_TOUCH = 0.95
BALL_BOUNCE = 0.2

#: A ball tips off once its middle is this far past the window's side, at no less than this speed,
#: so it falls clear of the window rather than down its frame.
TIP_PX = 4.0
TIP_MIN_PX_S = 90.0

#: A small crumb breaks off about every this many px of pushing.
CRUMB_EVERY_PX = 45.0
CRUMB_PX = (3.0, 5.0)

#: A falling ball that finds no room bursts into at most this many lumps.
BURST_CHUNKS = 14
BURST_PX_S = 170.0

# --- the ground: snow along the taskbar (R3) -----------------------------------------------------

#: How deep it lies when grown, how high it may be heaped, and what ploughing leaves of it. Low: it
#: lies over the last few px of whatever window is behind it, all day.
GROUND_PX = 12.0
GROUND_MAX_PX = 30.0
GROUND_REST_PX = 2.5

#: Long, low drifts instead of a window pile's level top, as fractions of the depth with their
#: lengths in px (a real length, not a share of the width: a screen is a screen wide).
GROUND_DRIFTS = ((0.20, 610.0), (0.12, 233.0))

#: Snow that lands there spreads this many columns either way and always finds room: whole piles
#: come down on it, and lumps falling through the ground would look wrong. What does not fit is
#: booked as gone to the floor. Snow heaped above the grown depth settles back by this share of
#: the excess on every growth step, so the ground stays low for good.
GROUND_SPREAD_COLS = 8
GROUND_SETTLE = 0.12
GROUND_SETTLE_MIN_PX = 0.25

#: The pointer goes down to the taskbar and back all day, so on the ground only a flat sideways
#: swipe (this many times faster across than up or down) knocks snow off, and there is no flick.
GROUND_SWIPE_FLAT = 3.0

#: The ends of the ground are the sides of the screen: a ball stops there, and one that ran into
#: it comes back at this much of its speed.
WALL_BOUNCE = 0.3

# --- Nib and the balls, snowmen (R4) --------------------------------------------------------------

#: Where his feet are in his rectangle (the same share the app gives for a window he stands on),
#: and how far down it a pile's line must run to be the one he stands on, or in front of.
NIB_FEET = (0.3, 0.7)
NIB_FEET_FROM = 0.5

#: A ball touching him is one contact until it is this far away again.
NIB_CLEAR_PX = 4.0

#: He kicks a ball off at this speed (about 125 px of rolling), and starts one of his own this
#: big at this speed (about 80 px), from the snow within ``NIB_BALL_REACH_PX`` of his feet.
NIB_KICK_PX_S = 420.0
NIB_ROLL_PX_S = 340.0
NIB_BALL_PX = 14.0
NIB_BALL_REACH_PX = 60.0
NIB_BALL_ROOM_PX = 45.0

#: A ball of his own that nobody touches starts to melt after this long, the way a snowman does.
#: He makes two or three an hour: left lying, they would have all ``MAX_BALLS`` places on the
#: taskbar by lunchtime, and then neither he nor you could roll another.
NIB_BALL_MS = 1_200_000

#: Play mode: a ball held by its press comes up off the pile once the hand has gone this far up
#: (from the press before it has rolled, past the ball's top after).
LIFT_PX = 8.0

#: Let go of a ball slower than ``SET_DOWN_PX_S`` with its underside within ``SET_DOWN_PX`` above
#: the top of a ball at rest, or a little into it, and it stays there: a snowman. The head may be
#: no bigger than the body, and its middle must be over the middle ``SET_DOWN_W`` of it.
SET_DOWN_PX_S = 260.0
SET_DOWN_PX = 28.0
SET_DOWN_W = 0.6
HEAD_SINK = 0.25             # how deep the head sits in the body, as a fraction of its radius

#: A snowman stands for an hour; over the last ``MELT_MS`` of it he shrinks in ``MELT_STEPS`` steps
#: by ``MELT_SHRINK`` each, and then he is gone. So does a small ball of Nib's (``NIB_BALL_MS``).
SNOWMAN_MS = 3_600_000
MELT_MS = 300_000
MELT_STEPS = 8
MELT_SHRINK = 0.93

_EPS = 1e-9


def ground_key(monitor: int) -> int:
    """The key of the pile along monitor ``monitor``'s taskbar."""
    return -(int(monitor) + 1)


def ball_mass(r: float, scale: float = 1.0) -> float:
    """The pile snow (px^2) in a ball of radius ``r`` px at ``scale``."""
    return BALL_PACK * (r / scale) ** 3 * scale * scale


def ball_radius(mass: float, scale: float = 1.0) -> float:
    """The radius of a ball holding ``mass``: :func:`ball_mass` the other way round."""
    return scale * max(0.0, mass / (BALL_PACK * scale * scale)) ** (1.0 / 3.0)


@dataclass
class Icicle:
    x: float                 # centre, absolute px
    width: float
    max_len: float
    length: float            # current; 0 is "not there"
    column: int              # the overhang column it hangs from
    side: str                # "left" | "right"

    @property
    def mass(self) -> float:
        return 0.5 * self.width * self.length


class Cap:
    """The snow on one window's top edge. Built by :meth:`SnowField.add_cap`.

    ``heights[i]`` is the snow over ``[x0 + i * col, x0 + (i + 1) * col)``, standing on the line
    ``y = top``; ``target[i]`` is what growth fills it to. ``covered`` is a list of absolute
    ``(x0, x1)`` spans hidden behind other windows (:meth:`SnowField.sync` fills it, by
    ``COVER_BAND_PX``): nothing there is brushed or landed on. ``occluders`` are the rectangles of
    the windows in front, cut to :meth:`extent`, for the view's clip (:func:`clip`). ``version``
    goes up on every change of shape, for the view's pixmap cache, and carries on across a move or
    resize of the window (a new :class:`Cap` under the same handle), so a cache keyed on
    ``(hwnd, version)`` never serves the old shape.
    """

    def __init__(self, hwnd: int, rect: Rect, now_ms: float, scale: float = 1.0,
                 fill: float = 0.0, ground: bool = False) -> None:
        self.hwnd = int(hwnd)
        self.rect = tuple(int(v) for v in rect)
        self.scale = float(scale)
        s = self.scale
        #: The pile along a taskbar (:meth:`SnowField.set_ground`), and whether that taskbar has
        #: slid off the screen just now: then the pile keeps its snow but is all covered.
        self.ground = bool(ground)
        self.away = False
        #: Its depth when grown, the most it can hold and what ploughing leaves, in px.
        self.grown_px = (GROUND_PX if ground else CAP_PX) * s
        self.max_px = (GROUND_MAX_PX if ground else CAP_MAX_PX) * s
        self.rest_px = (GROUND_REST_PX if ground else REST_PX) * s
        #: Extra room above the balls in :meth:`extent`, for the head of a snowman standing here.
        self.headroom = 0.0
        left, top, right, _bottom = self.rect
        self.top = float(top)
        # The window's own look comes from its handle, never the field's rng, so it is the same
        # however many other caps exist or in which order they were made.
        self.rng = random.Random(self.hwnd)
        r = self.rng
        self.overhang = ((0.0, 0.0) if ground else
                         (r.uniform(*OVERHANG_PX) * s, r.uniform(*OVERHANG_PX) * s))
        self.col = COLUMN_PX * s
        self.x0 = left - self.overhang[0]
        self.x1 = right + self.overhang[1]
        n = max(1, math.ceil((self.x1 - self.x0) / self.col))
        self.n = n

        phase, freq = r.uniform(0.0, math.tau), r.uniform(1.5, 3.5)
        radius = CORNER_PX * s
        span = self.x1 - self.x0
        self.target: list[float] = []
        self.lip_max: list[float] = []
        caption_from = right - CAPTION_ZONE_PX * s
        drifts = [(amp, math.tau / (length * s), r.uniform(0.0, math.tau))
                  for amp, length in GROUND_DRIFTS] if ground else ()
        for i in range(n):
            cx = self.x0 + (i + 0.5) * self.col
            if ground:         # level to both ends: the screen's sides cut it off, not a corner
                drift = sum(amp * math.sin((cx - self.x0) * k + ph) for amp, k, ph in drifts)
                self.target.append(self.grown_px * (1.0 + drift))
                self.lip_max.append(0.0)
                continue
            d = min(cx - self.x0, self.x1 - cx)
            taper = 1.0 if d >= radius else math.sqrt(max(0.0, 1.0 - (1.0 - d / radius) ** 2))
            wave = 1.0 + WAVE * math.sin(phase + freq * math.tau * (cx - self.x0) / max(1.0, span))
            self.target.append(CAP_PX * s * taper * wave)
            inside = left <= cx < right and cx < caption_from
            self.lip_max.append(LIP_PX * s if inside else 0.0)
        self.heights = [t * max(0.0, min(1.0, fill)) for t in self.target]
        #: The snow on it fully grown (no icicles): what ``QUIET_FRACTION`` is a fraction of. Kept,
        #: because the app asks how full the pile under him is on every tick.
        self.full_mass = sum(self.target) * self.col

        self.icicles: list[Icicle] = []
        for side in () if ground else ("left", "right"):
            over = self.overhang[0] if side == "left" else self.overhang[1]
            edge = left if side == "left" else right
            count = r.randint(*ICICLES_PER_SIDE)
            for k in range(count):
                frac = (k + 0.5 + r.uniform(-0.25, 0.25)) / count
                x = edge - over * frac if side == "left" else edge + over * frac
                if self.column_at(x) is None:
                    continue
                max_len = r.uniform(*ICICLE_LEN_PX) * s
                width = r.uniform(*ICICLE_W_PX) * s
                # The whole icicle hangs clear of the window, not just its centre: one over the
                # window's own frame would look like it grew on the title bar.
                x = min(x, edge - width / 2) if side == "left" else max(x, edge + width / 2)
                col = self.column_at(x)
                if col is None:
                    continue
                self.icicles.append(Icicle(x, width, max_len, max_len * fill, col, side))

        self.covered: list[tuple[float, float]] = []
        self.occluders: list[Rect] = []
        #: Where Nib's feet are on this pile, ``(x0, x1)`` absolute, or ``None``. The snow there is
        #: left as it is: he is drawn in front of it (:meth:`SnowField.set_dent`).
        self.dent: tuple[float, float] | None = None
        self.version = 0
        #: The columns that changed since :meth:`take_dirty`, ``(first, last + 1)``, or ``None``:
        #: for a view that re-renders only those. A new cap is dirty from end to end.
        self.dirty: tuple[int, int] | None = (0, n)
        self.next_grow_ms = now_ms + r.uniform(0.0, GROWTH_STEP_MS)  # caps never step together
        self.next_icicle_ms = now_ms + ICICLE_STEP_MS
        #: The version and mass at which there was nothing left to grow, so that a full pile
        #: costs a growth step next to nothing.
        self.done: tuple | None = None

    def touch(self, i0: int, i1: int) -> None:
        """Columns ``i0`` up to and including ``i1`` changed: a new version, and a wider
        :attr:`dirty` span."""
        self.version += 1
        lo, hi = max(0, i0), min(self.n, i1 + 1)
        if lo < hi:
            if self.dirty is not None:
                lo, hi = min(lo, self.dirty[0]), max(hi, self.dirty[1])
            self.dirty = (lo, hi)

    def take_dirty(self) -> tuple[int, int] | None:
        """The changed column span ``(first, last + 1)`` since the last call, or ``None``."""
        span, self.dirty = self.dirty, None
        return span

    # geometry

    def column_at(self, x: float) -> int | None:
        i = math.floor((x - self.x0) / self.col)
        return i if 0 <= i < self.n else None

    def column_center(self, i: int) -> float:
        return self.x0 + (i + 0.5) * self.col

    def lip(self, i: int) -> float:
        """How far column ``i`` droops into the window now (0 over the caption buttons)."""
        t = self.target[i]
        return self.lip_max[i] * min(1.0, self.heights[i] / t) if t > _EPS else 0.0

    def visible(self, x: float) -> bool:
        return not any(a <= x < b for a, b in self.covered)

    def extent(self) -> Rect:
        """Everything this cap can ever draw, fixed for its rectangle and scale: a strip window
        sized to this never has to resize as the cap grows, is piled on, grows icicles or carries
        balls - the largest there is, on the deepest snow, about to tip off either end. Only a
        snowman (:attr:`headroom`) makes it taller, and is reported as a move."""
        s = self.scale
        pad = 2
        tall = self.max_px + BALL_MAX_PX * s + self.headroom
        if self.ground:        # never over the taskbar itself, nor onto the screen beside it
            return (self.rect[0], math.floor(self.top - tall) - pad, self.rect[2],
                    math.ceil(self.top))
        below = max([LIP_PX * s] + [ic.max_len for ic in self.icicles])
        beside = (TIP_PX + BALL_MAX_PX / 2.0) * s
        return (math.floor(min(self.x0, self.rect[0] - beside)) - pad,
                math.floor(self.top - tall) - pad,
                math.ceil(max(self.x1, self.rect[2] + beside)) + pad,
                math.ceil(self.top + below) + pad)

    @property
    def mass(self) -> float:
        return sum(self.heights) * self.col + sum(ic.mass for ic in self.icicles)

    @property
    def full(self) -> bool:
        return all(h >= t - _EPS for h, t in zip(self.heights, self.target))

    def hidden(self) -> bool:
        """Is every column that holds snow behind another window?"""
        return all(h <= _EPS or not self.visible(self.column_center(i))
                   for i, h in enumerate(self.heights))


@dataclass
class Chunk:
    id: int
    x: float                 # centre, absolute px
    y: float
    vx: float                # px/s
    vy: float                # px/s, + is down
    mass: float              # px^2 of cap snow it carries; independent of its drawn size
    size: float              # drawn diameter, px
    scale: float
    born: float              # ms
    source: int              # hwnd it came off (0: none)
    lands_on_source: bool    # thrown snow may come back down on its own cap; brushed snow may not
    kind: str                # "lump" | "shard" (an icicle) | "ball" (a snowball, play mode)
    group: int               # the stroke that released it: dirty boxes are grouped by it
    monitor: int = -1
    rect: Rect | None = None  # where it was last reported, for the dirty box
    misses_nib: bool = False  # his own puff: thrown up past him, never a hit
    mode: str = ""           # how it left: "brush" | "flick" | "throw" | "drop" | "puff"
    #                          (a snowball let go of when play mode ends is a "drop"), or "push"
    #                          (a ball or heap pushed off the end), "crumb" (broken off while
    #                          pushing), "burst" (what a ball that landed badly turned into),
    #                          "topple" (a snowman's head coming down)
    r: float = 0.0           # a ball's radius (half ``size``), its turn in radians, how fast it
    angle: float = 0.0       # turns (radians/s) and its texture's seed: a ball keeps its look
    spin: float = 0.0        # while it falls. All 0 for everything else.
    seed: int = 0
    roller: bool = False     # a rolled ball (it may land as one), not a play-mode snowball


@dataclass
class Ball:
    """A ball of snow lying on, or rolling along, one pile."""

    x: float                 # centre, absolute px
    y: float
    r: float                 # px
    angle: float             # radians, + is clockwise: follows the distance rolled
    vx: float                # px/s
    hwnd: int                # the pile it lies on
    mass: float              # px^2 of pile snow in it
    seed: int                # its texture's, for as long as it is this ball, in the air too
    scale: float
    held: bool = False       # being pushed this very moment
    id: int = 0
    t: float = 0.0           # ms: how far its roll has been worked out
    settled: bool = True     # it lies where the snow under it puts it
    at_nib: bool = False     # it came up against Nib and has not left him since: one contact
    melts_ms: float | None = None   # when it starts to melt (one Nib rolled); None never
    melted: int = 0          # melting steps taken

    @property
    def moving(self) -> bool:
        return self.held or self.vx != 0.0 or not self.settled

    def rect(self) -> Rect:
        """The box it is drawn in, with a px to spare, like a chunk's."""
        return (math.floor(self.x - self.r) - 1, math.floor(self.y - self.r) - 1,
                math.ceil(self.x + self.r) + 1, math.ceil(self.y + self.r) + 1)


@dataclass
class Snowman:
    """A ball set on another. The body is still one of :attr:`SnowField.balls`, lying on its pile
    like any other; this is the head on it. Anything that rolls the body knocks the head off."""

    body: Ball
    r: float                 # the head's
    mass: float
    seed: int
    id: int
    born_ms: float
    roller: bool = False     # the head is a rolled ball, not a scooped snowball
    melted: int = 0          # melting steps taken

    @property
    def key(self) -> int:
        """The key of the pile he stands on."""
        return self.body.hwnd

    @property
    def x(self) -> float:
        return self.body.x

    @property
    def y(self) -> float:
        """The middle of him, head and all."""
        return (self.head_y - self.r + self.body.y + self.body.r) / 2.0

    @property
    def head_y(self) -> float:
        return self.body.y - self.body.r - self.r * (1.0 - HEAD_SINK)

    def rect(self) -> Rect:
        r = max(self.r, self.body.r)
        return (math.floor(self.x - r), math.floor(self.head_y - self.r),
                math.ceil(self.x + r), math.ceil(self.body.y + self.body.r))


@dataclass
class _Push:
    """One slow movement through a pile: arming until ``dir`` is set, pushing from then on."""

    hwnd: int
    x: float                 # where it started counting
    y: float
    t0: float
    px: float                # the last sample
    t: float
    dir: int = 0             # +1 right, -1 left, 0 not a push yet
    vx: float = 0.0          # px/s, smoothed
    back: float = 0.0        # how far it has wobbled back
    since_crumb: float = 0.0
    ploughed: float = 0.0    # px it has gone since it last had a ball
    met: Ball | None = None  # the ball it started on: caught up with if the hand is past it
    before: list[float] | None = None   # the pile as it was before the heap now being made
    ball: Ball | None = None  # play mode: the ball pressed on, which goes wherever the hand does
    grip: float = 0.0        # ...and how far its middle is from the hand


@dataclass
class Landing:
    where: str               # "cap" | "floor" | "nib"; "floor" also covers snow that left the
    #                          side of every screen, where (x, y) is the point it left, mid-air
    x: float
    y: float
    mass: float
    kind: str
    hwnd: int = 0            # the cap it landed on, or a "roll" rolled along
    mode: str = ""           # the chunk's: Nib reacts to snow you knocked off ("brush", "flick",
    #                          "throw"), not to a pile falling off a window that moved ("drop").
    #                          "roll": no chunk at all, a ball rolled up against his feet and
    #                          lies there; (x, y) is its middle and nothing was lost
    ball: int = 0            # a "roll"'s :attr:`Ball.id`, for :meth:`SnowField.kick`


@dataclass
class Gesture:
    kind: str                # "brush" | "flick" | "throw" (a snowball, play mode) | "push" (once,
    #                          as a push begins to move snow or a ball; ``mass`` 0)
    hwnd: int
    x: float
    y: float
    mass: float
    t: float


@dataclass
class Changes:
    """What one call changed, so the view repaints only that. Falsy when nothing did.

    ``caps`` only ever names caps that exist when it is reported: a cap that went is in
    ``removed`` (hide its strip, drop its pixmap) and nowhere else, even if it changed shape on the
    way out; one that went and came back under the same handle (its window moved) is in ``caps``
    and ``moved``, and a hwnd in ``caps`` always re-renders, whatever its ``version``."""

    caps: set[int] = field(default_factory=set)            # re-render these caps' pixmaps
    boxes: dict[int, list[Rect]] = field(default_factory=dict)  # monitor index -> dirty boxes
    landed: list[Landing] = field(default_factory=list)
    gestures: list[Gesture] = field(default_factory=list)
    faded: int = 0              # chunks dropped by the budget or after MAX_AIR_MS in the air
    removed: set[int] = field(default_factory=set)         # caps gone: hide these strips
    moved: set[int] = field(default_factory=set)           # new ``extent()``: move these strips
    balls_moved: set[int] = field(default_factory=set)     # a ball moved on, came to or left these
    snowman: bool = False       # a new one was built

    def __bool__(self) -> bool:
        return bool(self.caps or self.boxes or self.landed or self.gestures or self.faded
                    or self.removed or self.moved or self.balls_moved or self.snowman)


@dataclass
class StackSync:
    """What one :meth:`SnowField.sync` did. Falsy when the stack changed nothing the view shows.

    ``fullscreen`` is state, not a change (it is there on every pass while a game runs), so it is
    left out of the truth test: the view compares it with the last pass's."""

    added: set[int] = field(default_factory=set)       # new caps (also in ``caps`` and ``moved``)
    caps: set[int] = field(default_factory=set)        # re-render these caps' pixmaps
    moved: set[int] = field(default_factory=set)       # new ``extent()``: move these strips
    removed: set[int] = field(default_factory=set)     # caps gone: hide these strips
    clipped: set[int] = field(default_factory=set)     # new ``occluders``: re-mask these strips
    melted: set[int] = field(default_factory=set)      # a snowman or ball here shrank or went
    chunks: int = 0                                    # chunks the pass put in the air
    fullscreen: set[int] = field(default_factory=set)  # monitors a window covers: hide their snow

    def __bool__(self) -> bool:
        return bool(self.added or self.caps or self.moved or self.removed or self.clipped
                    or self.melted or self.chunks)


class SnowField:
    """Every cap and every airborne chunk, across all monitors."""

    def __init__(self, rng: random.Random | None = None, budget: int = CHUNK_BUDGET,
                 max_caps: int = MAX_CAPS) -> None:
        self.rng = rng if rng is not None else random.Random()
        self.budget = int(budget)
        self.max_caps = int(max_caps)
        self.caps: dict[int, Cap] = {}
        self.chunks: list[Chunk] = []
        self.monitors: list[Rect] = []
        self.floors: list[float] = []
        self.scales: list[float] = []
        self.fullscreen: set[int] = set()   # as of the last sync()
        self.nib: Rect | None = None
        #: The snowball in your hand in play mode (:meth:`scoop`), or ``None``. Not in ``chunks``:
        #: it goes where the pointer takes it, not where gravity does, until :meth:`throw`. Its
        #: snow counts as in the air (``mass_in_air``), so the ledger balances while you carry it.
        self.ball: Chunk | None = None
        self._ball_samples: list[tuple[float, float, float]] = []
        self._ball_hold = (0.0, 0.0)        # from the pointer to its middle
        #: The balls lying on or rolling along the piles. Their snow counts in ``mass_in_caps``.
        self.balls: list[Ball] = []
        #: The snowmen: heads standing on some of those balls. Their snow counts there too.
        self.snowmen: list[Snowman] = []
        self._pushing: _Push | None = None
        #: Where all the snow went. ``grown`` is every px^2 that ever appeared (growth, icicles,
        #: ``fill``); the rest are the exits. ``mass_in_caps + mass_in_air + floor + nib + faded
        #: + vanished == grown`` always (up to float rounding).
        self.ledger = {"grown": 0.0, "floor": 0.0, "nib": 0.0, "faded": 0.0, "vanished": 0.0}
        self._pending = Changes()
        self._last_step: float | None = None
        self._samples: list[tuple[float, float, float]] = []
        self._next_id = 1
        self._stroke = 0
        self._stroke_hit = False

    # --- the world it lives in ---------------------------------------------------------------

    def set_monitors(self, rects: Sequence[Rect], floors: Sequence[float] | None = None,
                     scales: Sequence[float] | None = None) -> None:
        """The monitors, as ``(left, top, right, bottom)``; ``floors`` (default: each bottom) is
        where falling snow is gone - pass the work area's bottom so it lands on the taskbar;
        ``scales`` (default: all 1.0) is each monitor's DPI / 96, which sizes the piles
        :meth:`sync` makes on it."""
        self.monitors = [tuple(int(v) for v in r) for r in rects]
        self.floors = ([float(f) for f in floors] if floors is not None
                       else [float(r[3]) for r in self.monitors])
        self.scales = ([float(s) for s in scales] if scales is not None
                       else [1.0] * len(self.monitors))

    def set_nib(self, rect: Rect | None) -> None:
        """Nib's rectangle, or ``None`` while he is hidden: snow crossing it lands on him."""
        self.nib = tuple(int(v) for v in rect) if rect is not None else None

    # --- caps --------------------------------------------------------------------------------

    def set_ground(self, grounds: Sequence[Rect | None], now_ms: float,
                   away: Iterable[int] = ()) -> None:
        """Where snow can lie along the taskbars: per monitor the rectangle of the one along its
        bottom, or ``None``. A monitor's pile is there as long as its entry is and goes quietly
        with it, balls and all; at another place, size or scale it starts afresh as full as it
        was. ``away`` are the monitors whose taskbar has slid off the screen for now: the pile
        keeps its snow, and :meth:`sync` covers it. Call it before every ``sync``."""
        want = {ground_key(idx): tuple(int(v) for v in rect)
                for idx, rect in enumerate(grounds) if rect is not None}
        hidden = {ground_key(idx) for idx in away}
        for key in [k for k, cap in self.caps.items() if cap.ground and k not in want]:
            self.remove_cap(key)
        for key, rect in want.items():
            idx = -key - 1
            s = self.scales[idx] if idx < len(self.scales) else 1.0
            cap = self.caps.get(key)
            if cap is None or cap.rect != rect or cap.scale != s:
                fill = 0.0 if cap is None else min(1.0, self.fullness(key))
                cap = self.add_cap(key, rect, now_ms, s, fill, ground=True)
            cap.away = key in hidden

    def add_cap(self, hwnd: int, rect: Rect, now_ms: float, scale: float = 1.0,
                fill: float = 0.0, ground: bool = False) -> Cap:
        """A cap for a window (replacing any it had, whose snow vanishes). ``fill`` starts it part
        or fully grown (0..1), which counts as grown snow in the ledger."""
        prev = self.caps.get(hwnd)
        if prev is not None:
            self.remove_cap(hwnd)
        cap = Cap(hwnd, rect, now_ms, scale, fill, ground)
        if prev is not None:
            cap.version = prev.version + 1
        self.caps[cap.hwnd] = cap
        self.ledger["grown"] += cap.mass
        self._pending.removed.discard(cap.hwnd)
        self._pending.caps.add(cap.hwnd)
        self._pending.moved.add(cap.hwnd)
        return cap

    def remove_cap(self, hwnd: int) -> None:
        """Forget a cap; its snow simply vanishes (the window went where nothing can fall from).
        Reported in ``Changes.removed`` - and no longer in ``Changes.caps``, which only ever names
        caps that exist."""
        cap = self.caps.pop(hwnd, None)
        if cap is not None:
            self.ledger["vanished"] += cap.mass
            for ball in self.balls_on(cap.hwnd):
                self._forget(ball)
            if self._pushing is not None and self._pushing.hwnd == cap.hwnd:
                self._pushing = None
            self._pending.balls_moved.discard(cap.hwnd)
            self._pending.caps.discard(cap.hwnd)
            self._pending.moved.discard(cap.hwnd)
            self._pending.removed.add(cap.hwnd)

    def drop_cap(self, hwnd: int, now_ms: float) -> int:
        """The whole pile falls (its window moved, was minimised or closed), its balls with it, and
        the cap goes. Returns how many chunks it made."""
        cap = self.caps.get(hwnd)
        if cap is None:
            return 0
        made = self._drop_balls(cap, now_ms)
        made += self.release_span(hwnd, cap.x0, cap.x1, now_ms)
        made += self._snap_icicles(cap, cap.icicles, now_ms, (0.0, 0.0), "drop", self._new_stroke())
        self.remove_cap(hwnd)
        return made

    def release_span(self, hwnd: int, x0: float, x1: float, now_ms: float, *,
                     keep_px: float = 0.0, velocity: tuple[float, float] = (0.0, 0.0),
                     lands_on_source: bool = False) -> int:
        """Turn the snow of ``[x0, x1)`` above ``keep_px`` into chunks leaving at ``velocity``
        (px/s, jittered). The one primitive under brushing, flicking and a window moving, resizing
        or closing. Covered columns are released too: this is the window's own snow. Returns how
        many chunks it made."""
        cap = self.caps.get(hwnd)
        if cap is None or x1 <= x0:
            return 0
        i0 = max(0, math.floor((x0 - cap.x0) / cap.col))
        i1 = min(cap.n, math.ceil((x1 - cap.x0) / cap.col))
        keeps = {i: max(0.0, keep_px) for i in range(i0, i1)}
        mode = "drop" if velocity == (0.0, 0.0) else "throw"
        return self._release(cap, keeps, now_ms, velocity, mode, lands_on_source,
                             self._new_stroke())

    def grow(self, now_ms: float) -> set[int]:
        """One growth step for every cap that is due, at most one per cap per call; returns the
        caps that changed. Call it on a timer of any period up to ``GROWTH_STEP_MS``, only while
        snow is showing and allowed to grow (not on battery, not static).

        The schedule keeps its cadence (the next step is one period after the last was *due*, not
        after the call), and a step is due a quarter-period early, so a timer of exactly
        ``GROWTH_STEP_MS`` that fires a few ms early or late still steps every time instead of
        every other time. But a call more than a period late resets it: a long gap never catches
        up, so growth counts showing time.
        """
        changed: set[int] = set()
        for cap in self.caps.values():
            # A clock that went backwards must not stall growth for however far it jumped. (The
            # cadence alone never puts the next step more than a period and a quarter away.)
            if cap.next_grow_ms > now_ms + 2 * GROWTH_STEP_MS:
                cap.next_grow_ms = now_ms + GROWTH_STEP_MS
            if cap.next_icicle_ms > now_ms + 2 * ICICLE_STEP_MS:
                cap.next_icicle_ms = now_ms + ICICLE_STEP_MS
            if now_ms < min(cap.next_grow_ms, cap.next_icicle_ms) - GROWTH_STEP_MS / 4:
                continue             # nothing due: not even its snow added up
            before = cap.mass
            done = cap.done == (cap.version, before)
            stepped = False
            settled = 0.0
            lo, hi = cap.n, -1       # the columns that changed: a brushed gap filling in is a few
            if now_ms >= cap.next_grow_ms - GROWTH_STEP_MS / 4:
                due = cap.next_grow_ms + GROWTH_STEP_MS
                cap.next_grow_ms = due if due > now_ms else now_ms + GROWTH_STEP_MS
                stepped = True
                for i, t in enumerate(cap.target) if not done else ():
                    h = cap.heights[i]
                    if h < t - _EPS:
                        pace = max(GROWTH_MIN_PACE, 2.0 * math.sqrt(max(0.0, 1.0 - h / t)))
                        step = t / GROWTH_STEPS * pace * (1.0 + cap.rng.uniform(-GROWTH_NOISE,
                                                                                GROWTH_NOISE))
                        cap.heights[i] = min(t, h + step)
                        lo, hi = min(lo, i), i
                    elif cap.ground and h > t + _EPS:
                        down = min(h - t, max(GROUND_SETTLE_MIN_PX * cap.scale,
                                              GROUND_SETTLE * (h - t)))
                        cap.heights[i] = h - down
                        settled += down * cap.col
                        lo, hi = min(lo, i), i
            if now_ms >= cap.next_icicle_ms - GROWTH_STEP_MS / 4:
                due = cap.next_icicle_ms + ICICLE_STEP_MS
                cap.next_icicle_ms = due if due > now_ms else now_ms + ICICLE_STEP_MS
                for ic in cap.icicles:
                    support = cap.heights[ic.column]
                    if ic.length < ic.max_len and support >= ICICLE_GROW_FILL * cap.target[
                            ic.column]:
                        ic.length = min(ic.max_len, ic.length + ICICLE_STEP_PX * cap.scale)
                        lo, hi = min(lo, ic.column), max(hi, ic.column)
            if lo <= hi:
                self.ledger["vanished"] += settled
                self.ledger["grown"] += cap.mass - before + settled
                cap.touch(lo, hi)
                self._rest_balls(cap)   # they ride up on the new snow, never buried by it
                changed.add(cap.hwnd)
            elif stepped and not done and all(ic.length >= ic.max_len for ic in cap.icicles):
                cap.done = (cap.version, before)
        return changed

    def near(self, x: float, y: float, margin: float = 0.0) -> int | None:
        """The cap whose snow (or icicles) is within ``margin`` px of a point, or ``None``: lets
        the view poll the pointer quickly only while it is somewhere it could brush."""
        for cap in self.caps.values():
            left, top, right, bottom = cap.extent()
            if left - margin <= x < right + margin and top - margin <= y < bottom + margin:
                return cap.hwnd
        return None

    # --- Nib on the snow (WP5) ---------------------------------------------------------------

    def fullness(self, hwnd: int) -> float:
        """How much snow a window's pile holds, as a fraction of a full one (0 with no pile):
        whether the window Nib stands on is snowy enough to shiver about."""
        cap = self.caps.get(hwnd)
        if cap is None or cap.full_mass <= _EPS:
            return 0.0
        return cap.mass / cap.full_mass

    def set_dent(self, hwnd: int, span: tuple[float, float] | None) -> None:
        """Nib stands on ``hwnd``'s pile with his feet between ``span``'s two x (absolute px), or
        on no pile (``hwnd`` 0 or ``span`` ``None``): balls stop there. The snow itself is not
        touched. He is drawn in front of it, so it shows between his legs and close around him;
        pressing it down left a bare gap there, and another wherever he had stood. The app calls
        it on every tick he is perched."""
        want = (float(min(span)), float(max(span))) if hwnd and span is not None else None
        for cap in self.caps.values():
            cap.dent = want if cap.hwnd == hwnd else None

    def puff(self, x: float, y: float, now_ms: float, scale: float = 1.0,
             half_width: float = 0.0) -> int:
        """Kick a little new snow up from his feet, ``y`` the line his soles stand on and ``x``
        his middle: the lumps start ``half_width`` or a little less either side of it, beside
        him rather than behind him (the flight layer is under his window), and fly outwards. It
        never lands on him, and it is booked as grown snow. Returns how many chunks it made."""
        stroke = self._new_stroke()
        r, s = self.rng, float(scale)
        for k in range(PUFF_CHUNKS):
            side = -1.0 if k % 2 == 0 else 1.0
            vx = side * r.uniform(0.3, 1.0) * PUFF_SIDE_PX_S * s
            vy = -r.uniform(*PUFF_UP_PX_S) * s
            size = CHUNK_PX[0] * s * r.uniform(1.0, 1.5)
            if self._last_step is None or not self.chunks:
                self._last_step = now_ms
            at = x + side * half_width * r.uniform(0.7, 1.0)
            chunk = Chunk(self._next_id, at, y - size / 2.0, vx, vy, PUFF_MASS * s * s, size, s,
                          now_ms, 0, False, "lump", stroke, misses_nib=True, mode="puff")
            self._next_id += 1
            chunk.monitor = self._monitor_of(chunk.x, chunk.y)
            self.ledger["grown"] += chunk.mass
            self.chunks.append(chunk)
            self._enforce_budget(self._pending)
        return PUFF_CHUNKS

    # --- play mode: the snowball (WP6) -------------------------------------------------------

    def can_scoop(self) -> bool:
        """Whether a press could scoop a snowball anywhere: some visible stretch of a pile, as
        wide as a scoop, holds the :meth:`scoop` minimum. A freshly snowed window has only a thin
        dusting, and play mode on that would just be clicks that do nothing."""
        for cap in self.caps.values():
            s = cap.scale
            need = SCOOP_MIN * SNOWBALL_MASS * s * s / cap.col
            span = max(1, int(round(2 * SCOOP_HALF_W_PX * s / cap.col)))
            window = 0.0
            seen = []
            for j in range(cap.n):
                h = cap.heights[j] if cap.visible(cap.column_center(j)) else 0.0
                seen.append(h)
                window += h
                if len(seen) > span:
                    window -= seen[len(seen) - span - 1]
                if window >= need:
                    return True
        return False

    def scoop(self, x: float, y: float, now_ms: float) -> bool:
        """A press at ``(x, y)`` in play mode: if it is on a pile (``SCOOP_REACH_PX`` of slack),
        take a snowball's worth of snow from the columns around it into :attr:`ball`. Only snow
        you can see: a covered column is behind another window. The pile is queued for its
        re-render like any change; icicles that lose their hold fall. Returns whether a ball was
        made (one at a time: a press while holding one makes none)."""
        if self.ball is not None:
            return False
        for cap in self.caps.values():
            i = cap.column_at(x)
            if i is None or not cap.visible(x):
                continue
            s = cap.scale
            reach = SCOOP_REACH_PX * s
            if not cap.top - cap.heights[i] - reach <= y <= cap.top + cap.lip(i) + reach:
                continue
            half = SCOOP_HALF_W_PX * s
            cols = [j for j in range(cap.n) if abs(cap.column_center(j) - x) <= half
                    and cap.visible(cap.column_center(j)) and cap.heights[j] > _EPS]
            have = sum(cap.heights[j] for j in cols) * cap.col
            want = SNOWBALL_MASS * s * s
            if have < SCOOP_MIN * want:
                continue
            take = min(want, have)
            keep = 1.0 - take / have
            for j in cols:
                cap.heights[j] *= keep
            cap.touch(cols[0], cols[-1])
            self._rest_balls(cap)
            self._pending.caps.add(cap.hwnd)
            loose = [ic for ic in cap.icicles if ic.length > _EPS
                     and cap.heights[ic.column] < ICICLE_SUPPORT_PX * s]
            self._snap_icicles(cap, loose, now_ms, (0.0, 0.0), "drop", self._new_stroke())
            self.ball = Chunk(self._next_id, float(x), float(y), 0.0, 0.0, take, SNOWBALL_PX * s,
                              s, now_ms, cap.hwnd, True, "ball", self._new_stroke(), mode="throw",
                              r=SNOWBALL_PX * s / 2.0, seed=self._next_id)
            self._next_id += 1
            self.ball.monitor = self._monitor_of(x, y)
            self._ball_samples = [(float(x), float(y), float(now_ms))]
            self._ball_hold = (0.0, 0.0)
            return True
        return False

    def _take_up(self, chunk: Chunk, x: float, y: float, now_ms: float) -> None:
        """A ball already made comes into the hand at ``(x, y)``, held where it was taken."""
        self._next_id += 1
        self.lift()
        chunk.monitor = self._monitor_of(chunk.x, chunk.y)
        self.ball = chunk
        self._ball_hold = (chunk.x - x, chunk.y - y)
        self._ball_samples = [(chunk.x, chunk.y, float(now_ms))]

    def _lift_ball(self, ball: Ball, x: float, y: float, now_ms: float) -> None:
        """The hand holding a ball on a pile went up: the ball comes with it."""
        man = self._man_on(ball)
        if man is not None:
            self._topple(man, 0.0, now_ms)
        self.balls.remove(ball)
        self._pending.balls_moved.add(ball.hwnd)
        self._take_up(Chunk(self._next_id, ball.x, ball.y, 0.0, 0.0, ball.mass, 2.0 * ball.r,
                            ball.scale, now_ms, ball.hwnd, True, "ball", self._new_stroke(),
                            mode="throw", r=ball.r, angle=ball.angle, seed=ball.seed,
                            roller=True), x, y, now_ms)

    def carry(self, x: float, y: float, now_ms: float) -> None:
        """The pointer moved with the ball in hand: it goes where the pointer is."""
        ball = self.ball
        if ball is None:
            return
        ball.x, ball.y = x + self._ball_hold[0], y + self._ball_hold[1]
        ball.monitor = self._monitor_of(ball.x, ball.y)
        samples = self._ball_samples
        if samples and now_ms <= samples[-1][2]:
            samples[-1] = (ball.x, ball.y, samples[-1][2])   # same instant: the latest place
        else:
            samples.append((ball.x, ball.y, float(now_ms)))
        while len(samples) > 2 and now_ms - samples[1][2] >= THROW_WINDOW_MS:
            samples.pop(0)

    def throw(self, x: float, y: float, now_ms: float) -> Chunk | None:
        """Let go of the ball at ``(x, y)``: it flies at the pointer's velocity over the last
        ``THROW_WINDOW_MS`` (clamped to ``SNOWBALL_MAX_PX_S``), as a chunk like any other - it
        lands on a pile, the floor or Nib. A pointer that stopped before letting go just drops
        it - onto a ball lying right under it, that makes a snowman, and the ball is not in the air
        at all. Reported as a ``"throw"`` gesture, so a throw near him is snow played with near him.
        Returns the chunk, or ``None`` with no ball in hand."""
        ball = self.ball
        if ball is None:
            return None
        self.carry(x, y, now_ms)
        # carry() keeps the samples of the last THROW_WINDOW_MS, and at least the one before
        # it: a pointer that rested before letting go leaves that one where it rested, so the
        # velocity comes out as nothing at all.
        ref = self._ball_samples[0]
        span = now_ms - ref[2]
        vx = vy = 0.0
        if span >= MIN_SPAN_MS:
            vx, vy = (ball.x - ref[0]) / span * 1000.0, (ball.y - ref[1]) / span * 1000.0
        top = SNOWBALL_MAX_PX_S * ball.scale
        speed = math.hypot(vx, vy)
        if speed > top:
            vx, vy = vx * top / speed, vy * top / speed
        if speed <= SET_DOWN_PX_S * ball.scale and self._set_on(ball, now_ms):
            return ball
        self._launch(ball, vx, vy, now_ms)
        self._pending.gestures.append(Gesture("throw", ball.source, ball.x, ball.y, ball.mass,
                                              now_ms))
        return ball

    def drop_ball(self, now_ms: float) -> Chunk | None:
        """Play mode ended with the ball still in hand: it falls from where it is, a ``"drop"``,
        which Nib does not take as thrown at him."""
        ball = self.ball
        if ball is None:
            return None
        ball.mode = "drop"
        self._launch(ball, 0.0, 0.0, now_ms)
        return ball

    def _launch(self, ball: Chunk, vx: float, vy: float, now_ms: float) -> None:
        self.ball = None
        self._ball_samples = []
        ball.vx, ball.vy = vx, vy
        ball.spin = vx / max(1.0, ball.r)
        ball.born = now_ms          # MAX_AIR_MS counts from the throw, not the scoop
        ball.group = self._new_stroke()
        if self._last_step is None or not self.chunks:
            self._last_step = now_ms
        self.chunks.append(ball)
        self._enforce_budget(self._pending)

    def ball_rect(self) -> Rect | None:
        """Where the ball in hand is drawn, for the view's dirty box."""
        return _chunk_rect(self.ball) if self.ball is not None else None

    # --- the window stack --------------------------------------------------------------------

    def sync(self, stack: Iterable[tuple[int, Rect, bool, bool]] | None, now_ms: float,
             own: Iterable[int] = (), over: Iterable[int] = ()) -> StackSync:
        """Follow the desktop. ``stack`` is ``win_integration.list_window_stack()``: every window
        you can see, front to back, as ``(hwnd, rect, zoomed, topmost)``. Called at 2 Hz on its
        own timer, never per frame; pure, and silent - falsy, no ``version`` bumped - when the
        stack is what it was.

        *   A window big enough (``CAP_MIN_*_PX``), not maximised, not covering a whole monitor,
            with its top edge on a monitor above that monitor's floor (not under the taskbar) and
            the band above it (``COVER_BAND_PX``) on one too - not a window snapped to the top of
            the screen, whose pile would be all off it - gets a bare cap at that monitor's scale
            while there is room. Past ``max_caps`` windows, they are ranked by how much of their
            top edge shows (by the ``covered`` rule), then by area; a window with a cap keeps it
            unless its top edge is all covered and a window whose top shows has none.
        *   **Moved** (its top, both its sides, or its monitor's scale changed): the pile falls
            where it was, and a bare one starts at the new spot that does not grow for
            ``RESPAWN_HOLD_MS``. A top-edge resize counts as a move: the line the snow stood on
            went.
        *   **Resized** by one side: only the snow past the new edge falls, with that side's
            icicles and whatever stands above the new rounded end; the rest keeps its heights
            and the other side keeps its icicles. A new bottom alone changes nothing.
        *   **Closed, minimised, hidden, maximised**, grown too small or onto no monitor: the whole
            pile falls.
        *   A pile goes *quietly* instead (no chunks) when it holds less than ``QUIET_FRACTION``
            of a full one - so a window dragged across several passes throws its snow once, not
            every pass - when every bit of it was behind other windows, when its monitor is
            fullscreen (the view is hiding that monitor's snow), when it is one of many going at
            once (``MASS_EXIT_CAPS``), or when it only lost its place to ``max_caps`` (it was all
            covered). A resize's cut-off span goes quietly when the pile is hidden or its monitor
            fullscreen too.
        *   Every cap's ``covered`` and ``occluders`` are recomputed from the windows in front.
        *   ``fullscreen`` names each monitor that some unmaximised window covers whole:
            ``win_integration.is_fullscreen_on_monitor`` asks only about the foreground window.

        *   The ground (:meth:`set_ground`) lies in front of every ordinary window, so only
            always-on-top ones, and the handles in ``over``, hide any of it.
        *   A snowman whose hour is up melts, and a ball Nib rolled some while ago.

        ``stack`` ``None`` (the pass failed) changes nothing. ``own`` are handles never to treat
        as windows (the stack helper already leaves out this process's). Chunks made here fly from
        the next :meth:`step`; every cap change pending - this pass's and any before it - is in
        the return value, not the next ``step``'s, because at rest nothing calls ``step``.
        """
        out = StackSync()
        if stack is None:
            out.fullscreen = set(self.fullscreen)
            return out
        skip = {int(h) for h in own}
        raised = {int(h) for h in over}
        entries: list[tuple[int, Rect, bool]] = []
        above: list[Rect] = []           # what is in front of the ground
        for hwnd, rect, zoomed, topmost in stack:
            h = int(hwnd)
            r = tuple(int(v) for v in rect)
            if h not in skip and r[2] > r[0] and r[3] > r[1]:
                entries.append((h, r, bool(zoomed)))
                if topmost or h in raised:
                    above.append(r)
        self.fullscreen = {idx for idx, mon in enumerate(self.monitors)
                           if any(not z and _covers(r, mon) for _h, r, z in entries)}
        out.fullscreen = set(self.fullscreen)

        # Who gets a pile.
        eligible: dict[int, tuple[Rect, float]] = {}
        for h, r, z in entries:
            if z or any(_covers(r, mon) for mon in self.monitors):
                continue
            idx = self._monitor_of_edge(r)
            if idx < 0:
                continue
            s = self.scales[idx] if idx < len(self.scales) else 1.0
            if r[2] - r[0] < CAP_MIN_W_PX * s or r[3] - r[1] < CAP_MIN_H_PX * s:
                continue
            if idx < len(self.floors) and r[1] >= self.floors[idx]:
                continue   # its top edge is under the taskbar
            if not self._on_screen(r[0], r[2], r[1] - COVER_BAND_PX * s):
                continue   # snapped to the top of the screen: its pile would be all off it
            eligible[h] = (r, s)

        order = {h: k for k, (h, _r, _z) in enumerate(entries)}
        if len(eligible) <= self.max_caps:
            # Room for all (the usual case): nothing to rank, so no per-window occlusion pass.
            keep = [h for h in eligible if h in self.caps]
            fresh = [h for h in eligible if h not in self.caps]
        else:
            shows = {h: _shown_width(r, COVER_BAND_PX * s, entries[:order[h]])
                     for h, (r, s) in eligible.items()}

            def rank(h: int) -> tuple[float, int, int]:
                r = eligible[h][0]
                return (-shows[h], -(r[2] - r[0]) * (r[3] - r[1]), h)

            keep = sorted((h for h in eligible if h in self.caps), key=rank)[:self.max_caps]
            new = sorted((h for h in eligible if h not in self.caps), key=rank)
            room = self.max_caps - len(keep)
            fresh, waiting = new[:room], [h for h in new[room:] if shows[h] > 0.0]
            # A pile whose top edge is all covered gives its place up to a window whose top shows
            # (smallest first); it goes quietly below, being still eligible. Only an all-covered
            # one: evicting by rank would swap two similar windows back and forth every pass.
            hidden = [h for h in reversed(keep) if shows[h] <= 0.0][:len(waiting)]
            keep = [h for h in keep if h not in hidden]
            fresh += waiting[:len(hidden)]

        # Piles whose window went.
        present = {h for h, _r, _z in entries}
        kept = set(keep)
        windows = [h for h, cap in self.caps.items() if not cap.ground]
        gone = [h for h in windows if h not in kept]
        vanished = [h for h in gone if h not in present]
        mass_exit = len(vanished) >= MASS_EXIT_CAPS and 2 * len(vanished) > len(windows)
        for h in gone:
            quiet = h in eligible or (mass_exit and h not in present)
            out.chunks += self._let_go(self.caps[h], now_ms, quiet)

        # Piles whose window moved or changed size.
        for h in keep:
            r, s = eligible[h]
            cap = self.caps[h]
            if r == cap.rect and s == cap.scale:
                continue
            (l0, t0, r0, _b0), (l1, t1, r1, _b1) = cap.rect, r
            if s != cap.scale or t1 != t0 or (l1 != l0 and r1 != r0):
                out.chunks += self._move(cap, r, s, now_ms)
            elif l1 == l0 and r1 == r0:
                cap.rect = r   # only the bottom: nothing the pile stands on changed
            else:
                out.chunks += self._resize(cap, r, now_ms)
        for h in fresh:
            r, s = eligible[h]
            self.add_cap(h, r, now_ms, scale=s)
            out.added.add(h)

        # What hides what. EnumWindows is front to back: everything before a window is over it.
        for h, cap in self.caps.items():
            ext = cap.extent()
            band = cap.top - cap.grown_px / 2.0      # COVER_BAND_PX, on a window's pile
            occluders: list[Rect] = []
            spans: list[tuple[float, float]] = []
            if cap.ground:
                front = [ext] if cap.away else above
            else:
                front = [r for _h, r, _z in entries[:order[h]]]
            for r in front:
                cut = _intersect(r, ext)
                if cut is None:
                    continue
                occluders.append(cut)
                if r[1] < cap.top and r[3] > band or cap.away:
                    spans.append((max(float(r[0]), cap.x0), min(float(r[2]), cap.x1)))
            covered = _merge_spans(spans)
            if occluders != cap.occluders or covered != cap.covered:
                cap.occluders, cap.covered = occluders, covered
                out.clipped.add(h)

        out.melted = self._melt(now_ms) & self.caps.keys()
        pending = self._pending
        out.caps = pending.caps & self.caps.keys()
        out.moved = pending.moved & self.caps.keys()
        out.removed = pending.removed - self.caps.keys()
        pending.caps, pending.moved, pending.removed = set(), set(), set()
        return out

    def _monitor_of_edge(self, rect: Rect) -> int:
        """The monitor a window's top edge is on (the one holding most of it), or -1."""
        left, top, right, _bottom = rect
        best, best_w = -1, 0
        for idx, (m_left, m_top, m_right, m_bottom) in enumerate(self.monitors):
            if m_top <= top < m_bottom:
                width = min(right, m_right) - max(left, m_left)
                if width > best_w:
                    best, best_w = idx, width
        return best

    def _on_screen(self, left: float, right: float, y: float) -> bool:
        """Is any of the row ``y`` between ``left`` and ``right`` on a monitor?"""
        return any(m_top <= y < m_bottom and min(right, m_right) > max(left, m_left)
                   for m_left, m_top, m_right, m_bottom in self.monitors)

    def _quiet(self, cap: Cap) -> bool:
        """Should this pile just go rather than fall? (See :meth:`sync`.)"""
        return (cap.mass < QUIET_FRACTION * cap.full_mass or cap.hidden()
                or self._monitor_of_edge(cap.rect) in self.fullscreen)

    def _let_go(self, cap: Cap, now_ms: float, quiet: bool) -> int:
        if quiet or self._quiet(cap):
            # A pile pushed into balls holds little snow itself, but the balls are plainly there:
            # they fall, unless nobody could see them.
            made = 0
            if not quiet and self._monitor_of_edge(cap.rect) not in self.fullscreen:
                made = self._drop_balls(cap, now_ms)
            self.remove_cap(cap.hwnd)
            return made
        return self.drop_cap(cap.hwnd, now_ms)

    def _move(self, cap: Cap, rect: Rect, scale: float, now_ms: float) -> int:
        made = self._let_go(cap, now_ms, False)
        new = self.add_cap(cap.hwnd, rect, now_ms, scale=scale)
        new.version = cap.version + 1
        # ``grow`` steps a quarter-period early; the hold is meant in full.
        new.next_grow_ms = now_ms + RESPAWN_HOLD_MS + GROWTH_STEP_MS / 4
        return made

    def _resize(self, cap: Cap, rect: Rect, now_ms: float) -> int:
        """One side of the window moved: cut the pile to the new width and carry the rest over.

        The new :class:`Cap` (same handle, so the same seeded overhangs and icicle spots) is made
        bare and filled from the old one by absolute x. What lies past the new cap's ends falls,
        as does anything above the new rounded end's profile (scaled up to ``CAP_MAX_PX``, so
        snow piled on by throws survives in the middle). When the left edge moved the column grid
        shifts by a fraction of a column, so the carry is overlap-weighted: mass is conserved,
        and the sliver of a column that straddled the cut goes to ``vanished``."""
        side = "left" if rect[0] != cap.rect[0] else "right"
        s = cap.scale
        new = Cap(cap.hwnd, rect, now_ms, s)
        moved_edge = float(rect[0] if side == "left" else rect[2])
        middle = (rect[0] + rect[2]) / 2.0
        near: dict[int, float] = {}
        far: dict[int, float] = {}
        for i, h in enumerate(cap.heights):
            if h <= _EPS:
                continue
            cx = cap.column_center(i)
            j = new.column_at(cx)
            if j is None or not new.x0 <= cx < new.x1:
                limit = 0.0
            else:
                limit = min(CAP_MAX_PX * s, new.target[j] * CAP_MAX_PX / CAP_PX)
            if h > limit + _EPS:
                on_moved_side = (cx < middle) == (moved_edge < middle)
                (near if on_moved_side else far)[i] = limit
        if cap.hidden() or self._monitor_of_edge(cap.rect) in self.fullscreen:
            # ``_let_go``'s rule: chunks would fly unclipped on the flight layer, over the window
            # hiding the pile or the fullscreen app. The cut-off snow just goes.
            made, before = 0, cap.mass
            for i, k in {**near, **far}.items():
                cap.heights[i] = k
            for ic in cap.icicles:
                if ic.side == side or cap.heights[ic.column] < ICICLE_SUPPORT_PX * s:
                    ic.length = 0.0
            self.ledger["vanished"] += before - cap.mass
        else:
            # Two strokes, so the two ends of a wide window never share one dirty box.
            stroke = self._new_stroke()
            made = self._release(cap, near, now_ms, (0.0, 0.0), "drop", False, stroke)
            made += self._snap_icicles(cap, [ic for ic in cap.icicles if ic.side == side],
                                       now_ms, (0.0, 0.0), "drop", stroke)
            made += self._release(cap, far, now_ms, (0.0, 0.0), "drop", False,
                                  self._new_stroke())

        for i, h in enumerate(cap.heights):
            if h <= _EPS:
                continue
            a = cap.x0 + i * cap.col
            b = a + cap.col
            j0 = math.floor((a - new.x0) / new.col)
            for j in (j0, j0 + 1):
                if 0 <= j < new.n:
                    lo, hi = max(a, new.x0 + j * new.col), min(b, new.x0 + (j + 1) * new.col)
                    if hi > lo:
                        new.heights[j] += h * (hi - lo) / new.col
        other = "right" if side == "left" else "left"
        olds = [ic for ic in cap.icicles if ic.side == other]
        news = [ic for ic in new.icicles if ic.side == other]
        if len(olds) == len(news):
            for old_ic, new_ic in zip(olds, news):
                if abs(old_ic.x - new_ic.x) < 0.5:
                    new_ic.length = min(new_ic.max_len, old_ic.length)
        lost = cap.mass - new.mass
        if lost >= 0.0:
            self.ledger["vanished"] += lost
        else:   # float rounding only
            self.ledger["grown"] -= lost

        new.version = cap.version + 1
        new.next_grow_ms, new.next_icicle_ms = cap.next_grow_ms, cap.next_icicle_ms
        new.covered, new.occluders = cap.covered, cap.occluders
        new.headroom = cap.headroom
        self.caps[cap.hwnd] = new
        if self._pushing is not None and self._pushing.hwnd == cap.hwnd:
            self._pushing = None      # its columns are not the new pile's
        for ball in self.balls_on(cap.hwnd):
            if rect[0] - TIP_PX * s <= ball.x <= rect[2] + TIP_PX * s:
                self._place(new, ball, 1.0)
            elif (new.visible(ball.x)
                  and self._monitor_of_edge(cap.rect) not in self.fullscreen):
                self._ball_falls(ball, 0.0, now_ms, "drop")
                made += 1
            else:
                self._forget(ball)
        self._pending.caps.add(cap.hwnd)
        self._pending.moved.add(cap.hwnd)
        return made

    # --- the pointer -------------------------------------------------------------------------

    def pointer(self, x: float, y: float, t_ms: float, swipe: bool = True) -> bool:
        """One pointer sample. Returns True when it knocked or threw snow into the air, or pushed
        any (start the animation timer). What it changed is reported by the next :meth:`step`.
        Without ``swipe`` it only pushes: in play mode a fast hand is on its way to throw
        something, not brushing the piles it passes."""
        samples = self._samples
        if samples:
            gap = t_ms - samples[-1][2]
            if -MAX_SAMPLE_GAP_MS <= gap <= 0:
                return False       # a duplicate or out-of-order sample: ignore it
            if abs(gap) > MAX_SAMPLE_GAP_MS:
                samples.clear()    # a pause or a clock jump: not one movement
        samples.append((float(x), float(y), float(t_ms)))
        while len(samples) > 2 and t_ms - samples[1][2] >= VELOCITY_WINDOW_MS:
            samples.pop(0)
        if len(samples) < 2:
            self._stroke_hit = False
            if self._pushing is None or self._pushing.ball is None:
                self._end_push()       # a ball held by its press stays held through a pause
            return self._push(x, y, t_ms)
        ref = samples[0]
        span = t_ms - ref[2]
        travel = math.hypot(x - ref[0], y - ref[1])
        px, py, _pt = samples[-2]
        if span < MIN_SPAN_MS:
            return False
        vx, vy = (x - ref[0]) / span, (y - ref[1]) / span   # px/ms
        hit = False
        push = self._pushing
        for cap in list(self.caps.values()) if swipe else ():
            s = cap.scale
            if travel < MIN_TRAVEL_PX * s:
                continue
            brush = BRUSH_SPEED * s
            if push is not None and push.dir and push.hwnd == cap.hwnd:
                brush *= PUSH_BRUSH_FACTOR
            if abs(vx) >= brush and abs(vx) >= abs(vy) * (GROUND_SWIPE_FLAT if cap.ground else 1):
                hit |= self._brush(cap, (px, py), (x, y), vx, t_ms)
                hit |= self._kick(cap, (px, py), (x, y), vx, t_ms)
            elif not cap.ground and -vy >= FLICK_SPEED * s and abs(vy) >= abs(vx):
                hit |= self._flick(cap, (px, py), (x, y), vx, vy, t_ms)
        if hit:
            self._end_push()
            return True
        self._stroke_hit = False
        return self._push(x, y, t_ms, math.hypot(vx, vy))

    def lift(self) -> None:
        """The pointer went somewhere it cannot brush (over a window above the snow, or a
        monitor whose snow is hidden): the next sample starts a new movement, so no segment
        joins the samples either side of it across snow nobody can see. A push ends too."""
        self._samples.clear()
        self._end_push()
        self._stroke_hit = False

    def _stroke_id(self) -> int:
        """Releases along one continuous swipe share a group, so their dirty box is one."""
        if not self._stroke_hit:
            self._stroke += 1
            self._stroke_hit = True
        return self._stroke

    def _new_stroke(self) -> int:
        self._stroke += 1
        self._stroke_hit = False
        return self._stroke

    def _brush(self, cap: Cap, a: tuple[float, float], b: tuple[float, float], vx: float,
               t_ms: float) -> bool:
        s = cap.scale
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        if hi < cap.x0 or lo >= cap.x1:
            return False
        keeps: dict[int, float] = {}
        i0 = max(0, math.floor((lo - cap.x0) / cap.col))
        i1 = min(cap.n - 1, math.floor((hi - cap.x0) / cap.col))
        for i in range(i0, i1 + 1):
            h = cap.heights[i]
            cx = cap.column_center(i)
            if h <= _EPS or not cap.visible(cx):
                continue
            y = _y_on_segment(a, b, min(max(cx, lo), hi))
            if y < cap.top - h or y > cap.top + cap.lip(i) + BRUSH_REACH_PX * s:
                continue   # passed above the snow, or too far down into the window
            keep = max(0.0, cap.top - y - BRUSH_BAND_PX * s)
            if keep < h - _EPS:
                keeps[i] = keep
        # Icicles the pass went through snap off, as do any whose overhang it just cleared.
        snapped = []
        for ic in cap.icicles:
            if ic.length <= _EPS or not (lo - ic.width / 2 <= ic.x <= hi + ic.width / 2):
                continue
            y = _y_on_segment(a, b, min(max(ic.x, lo), hi))
            if cap.top <= y <= cap.top + ic.length + BRUSH_REACH_PX * s:
                snapped.append(ic)
        if not keeps and not snapped:
            return False
        speed = max(-BRUSH_MAX_PX_S * s, min(BRUSH_MAX_PX_S * s, vx * 1000.0 * BRUSH_CARRY))
        group = self._stroke_id()
        mass = sum(cap.heights[i] - k for i, k in keeps.items()) * cap.col
        mass += sum(ic.mass for ic in snapped)
        self._release(cap, keeps, t_ms, (speed, 0.0), "brush", False, group)
        self._snap_icicles(cap, snapped, t_ms, (speed, 0.0), "brush", group)
        self._pending.gestures.append(Gesture("brush", cap.hwnd, b[0], b[1], mass, t_ms))
        return True

    def _flick(self, cap: Cap, a: tuple[float, float], b: tuple[float, float], vx: float,
               vy: float, t_ms: float) -> bool:
        s = cap.scale
        # The pass goes up from ``a`` (its low end) to ``b``. It scoops the column where it comes
        # up through the window's top edge (or where it starts, if it starts higher than that).
        y_low, y_high = a[1], b[1]
        cross_y = min(y_low, cap.top)
        x = _x_on_segment(a, b, cross_y)
        col = cap.column_at(x)
        if col is None or cap.heights[col] <= _EPS or not cap.visible(x):
            return False
        if y_low < cap.top - cap.heights[col]:
            return False   # it started above the snow: went through none of it
        if y_high > cap.top + cap.lip(col) + BRUSH_REACH_PX * s:
            return False   # it never came up out of the window
        keep = max(0.0, cap.top - y_low)   # what is under the start of the pass stays
        half = FLICK_HALF_W_PX * s
        keeps: dict[int, float] = {}
        for i in range(cap.n):
            cx = cap.column_center(i)
            if abs(cx - x) > half or not cap.visible(cx):
                continue
            if cap.heights[i] > keep + _EPS:
                keeps[i] = keep
        if not keeps:
            return False
        vx_s, vy_s = vx * 1000.0, vy * 1000.0
        speed = math.hypot(vx_s, vy_s)
        cap_speed = MAX_THROW_PX_S * s
        if speed > cap_speed:
            vx_s, vy_s = vx_s * cap_speed / speed, vy_s * cap_speed / speed
        mass = sum(cap.heights[i] - k for i, k in keeps.items()) * cap.col
        self._release(cap, keeps, t_ms, (vx_s, vy_s), "flick", True, self._stroke_id())
        self._pending.gestures.append(Gesture("flick", cap.hwnd, x, cross_y, mass, t_ms))
        return True

    # --- pushing: ploughing the snow and rolling balls of it ---------------------------------

    def balls_on(self, hwnd: int) -> list[Ball]:
        """The balls lying on one pile."""
        return [ball for ball in self.balls if ball.hwnd == hwnd]

    @property
    def pushing(self) -> int:
        """The window on whose pile a push is under way or a ball is held, or 0."""
        push = self._pushing
        return push.hwnd if push is not None and (push.dir or push.ball is not None) else 0

    def grab(self, x: float, y: float, t_ms: float) -> bool:
        """A press in play mode: if it is on a ball lying on a pile, take hold of it. From here
        :meth:`pointer` rolls it along with the hand, either way, until :meth:`lift` lets it go - or
        the hand goes up, and the ball comes up with it into :attr:`ball`. A snowman's head comes
        into the hand at once. Returns whether there was one."""
        for man in reversed(self.snowmen):
            if (math.hypot(x - man.x, y - man.head_y) <= man.r
                    and self.caps[man.key].visible(x)):
                self._take_apart(man)
                self._take_up(Chunk(self._next_id, man.x, man.head_y, 0.0, 0.0, man.mass,
                                    2.0 * man.r, man.body.scale, t_ms, man.key, True, "ball",
                                    self._new_stroke(), mode="throw", r=man.r, seed=man.seed,
                                    roller=man.roller), x, y, t_ms)
                return True
        for ball in reversed(self.balls):
            cap = self.caps[ball.hwnd]
            if math.hypot(x - ball.x, y - ball.y) <= ball.r and cap.visible(x):
                self.lift()
                ball.vx = 0.0
                self._samples.append((float(x), float(y), float(t_ms)))
                self._pushing = _Push(cap.hwnd, x, y, t_ms, x, t_ms, ball=ball)
                return True
        return False

    def _drag(self, push: _Push, x: float, y: float, t_ms: float) -> bool:
        """The hand moved with a ball held by its press: the ball rolls along under it."""
        cap, ball = self.caps.get(push.hwnd), push.ball
        if cap is None or not any(b is ball for b in self.balls) or not cap.visible(x):
            self._end_push()                  # it tipped off, or the window did something
            return False
        s = cap.scale
        if y < (ball.y - ball.r if push.dir else push.y) - LIFT_PX * s:
            self._lift_ball(ball, x, y, t_ms)
            return True
        if not push.dir:
            if abs(x - push.x) < GRAB_START_PX * s:
                return False
            push.dir, push.grip = 1 if x > push.x else -1, ball.x - x
            self._pending.gestures.append(Gesture("push", cap.hwnd, x, ball.y, 0.0, t_ms))
        dt = max(1.0, t_ms - push.t)
        push.vx += ((x - push.px) / dt * 1000.0 - push.vx) * min(1.0, dt / PUSH_SPEED_MS)
        push.since_crumb += abs(x - push.px)
        push.px, push.t = x, t_ms
        to = x + push.grip
        if abs(to - ball.x) < _EPS:
            return False
        push.dir = d = 1 if to > ball.x else -1
        top = ROLL_MAX_PX_S * s
        ball.held, ball.t, ball.vx = True, t_ms, max(-top, min(top, push.vx))
        self._rolled(cap, push, ball, self._roll_to(cap, ball, to), d, t_ms)
        return True

    def _end_push(self) -> None:
        """The hand is off the snow: whatever it was pushing rolls on by itself."""
        self._pushing = None
        for ball in self.balls:
            ball.held = False

    def _snow_under(self, x: float, y: float) -> Cap | None:
        """The pile a push could start in from ``(x, y)``: the point is inside its snow, or level
        with a ball on it and close enough to be on the way to it."""
        for cap in self.caps.values():
            i = cap.column_at(x)
            if i is None or not cap.visible(x):
                continue
            bottom = cap.top + cap.lip(i) + BRUSH_REACH_PX * cap.scale
            if y > bottom:
                continue
            if cap.heights[i] > _EPS and y >= cap.top - cap.heights[i]:
                return cap
            for ball in self.balls_on(cap.hwnd):
                if (ball.y - ball.r <= y
                        and abs(x - ball.x) <= ball.r + 2 * PUSH_START_PX * cap.scale):
                    return cap
        return None

    def _in_reach(self, cap: Cap, x: float, y: float) -> bool:
        """May a push already under way carry on at ``(x, y)``?"""
        s = cap.scale
        if not cap.x0 <= x < cap.x1 or not cap.visible(x):
            return False
        above = cap.top - cap.grown_px - PUSH_ABOVE_PX * s
        for ball in self.balls_on(cap.hwnd):
            if abs(ball.x - x) <= ball.r:
                above = min(above, ball.y - ball.r)
        return above <= y <= cap.top + PUSH_BELOW_PX * s

    def _push(self, x: float, y: float, t_ms: float, speed: float = 0.0) -> bool:
        """One sample of a movement too slow to be a swipe (``speed`` in px/ms). Until it has gone
        ``PUSH_START_PX`` sideways inside one pile it does nothing at all; from then on it pushes
        the snow, or the ball it has hold of. Returns whether it moved any."""
        push = self._pushing
        if push is not None and push.ball is not None:
            return self._drag(push, x, y, t_ms)
        if push is not None and push.dir:
            cap = self.caps.get(push.hwnd)
            if cap is not None and self._in_reach(cap, x, y):
                return self._push_on(cap, push, x, y, t_ms)
            self._end_push()
            return False
        cap = self._snow_under(x, y)
        if cap is None:
            self._pushing = None
            return False
        s = cap.scale
        if (push is None or push.hwnd != cap.hwnd or speed >= BRUSH_SPEED * s
                or abs(y - push.y) > PUSH_DRIFT_PX * s or t_ms - push.t0 > PUSH_ARM_MS):
            self._pushing = _Push(cap.hwnd, x, y, t_ms, x, t_ms)
            return False
        gone = x - push.x
        d = 1 if gone > 0 else -1
        if (abs(gone) >= BALL_START * PUSH_START_PX * s
                and abs(y - push.y) + 0.5 <= BALL_START * PUSH_DRIFT_PX * s):   # whole px
            push.met = self._ball_ahead(cap, x, d, push.x)
        if push.met is not None or abs(gone) >= PUSH_START_PX * s:
            push.dir = d
            push.vx = gone / max(1.0, t_ms - push.t0) * 1000.0
            self._pending.gestures.append(Gesture("push", cap.hwnd, x, y, 0.0, t_ms))
        push.px, push.t = x, t_ms
        return False

    def _push_on(self, cap: Cap, push: _Push, x: float, y: float, t_ms: float) -> bool:
        s, d = cap.scale, push.dir
        moved, dt = (x - push.px) * d, max(1.0, t_ms - push.t)
        push.vx += ((x - push.px) / dt * 1000.0 - push.vx) * min(1.0, dt / PUSH_SPEED_MS)
        last, push.px, push.t = push.px, x, t_ms
        if moved <= 0.0:
            # Stopped, or going back: what it pushed keeps the speed it had.
            for ball in self.balls:
                ball.held = False
            push.back -= moved
            if push.back > PUSH_TURN_PX * s:
                self._pushing = _Push(cap.hwnd, x, y, t_ms, x, t_ms)
            return False
        if push.back > 0.0:           # making up what it wobbled back is not new ground
            slack = min(push.back, moved)
            push.back -= slack
            moved -= slack
            last += slack * d
            if moved <= 0.0:
                return False
        push.since_crumb += moved
        ball = self._ball_ahead(cap, last, d)
        if push.met is not None:
            if ball is None and any(b is push.met for b in self.balls):
                ball = push.met               # behind the hand still: it rolls up to it
            else:
                push.met = None
        for other in self.balls:
            if other is not ball:
                other.held = False
        if ball is None:
            did = self._plough(cap, push, last, x, t_ms)
        else:
            push.before, push.ploughed = None, 0.0
            did = self._push_ball(cap, push, ball, last, x, t_ms)
        return did

    def _ball_ahead(self, cap: Cap, x: float, d: int, since: float | None = None) -> Ball | None:
        """The ball a hand at ``x`` going ``d`` has hold of, if any: the nearest. With ``since``,
        any it came to on its way from there, however far past it is by now."""
        best, best_off = None, 0.0
        past = 0.0 if since is None else (x - since) * d
        for ball in self.balls_on(cap.hwnd):
            off = (ball.x - x) * d
            if (-GRIP_REACH * ball.r - past <= off <= ball.r * GRIP + GRIP_SLACK_PX * cap.scale
                    and (best is None or off < best_off)):
                best, best_off = ball, off
        return best

    def _push_ball(self, cap: Cap, push: _Push, ball: Ball, last: float, x: float,
                   t_ms: float) -> bool:
        d = push.dir
        off = min(ball.r * GRIP, (ball.x - last) * d + GRIP_EASE * abs(x - last))
        ball.held, ball.t = True, t_ms
        ball.vx = d * max(0.0, min(ROLL_MAX_PX_S * cap.scale, push.vx * d))
        to = x + d * off
        if (to - ball.x) * d > 0.0:
            self._rolled(cap, push, ball, self._roll_to(cap, ball, to), d, t_ms)
        return True

    def _rolled(self, cap: Cap, push: _Push, ball: Ball, ate: float, d: int, t_ms: float) -> None:
        """The hand rolled a ball on and it took ``ate`` in: what that does to its neighbours."""
        ball.melts_ms = None                 # yours now, whoever started it
        self._shove(cap, t_ms, ball)
        if ate > _EPS and push.since_crumb >= CRUMB_EVERY_PX * cap.scale:
            push.since_crumb = 0.0
            self._crumb(cap, ball, d, t_ms)
        self._tip(cap, t_ms)

    def _crumb(self, cap: Cap, ball: Ball, d: int, t_ms: float) -> None:
        """A bit of the snow the ball just took in breaks off instead, thrown a little ahead."""
        r, s = self.rng, cap.scale
        size = r.uniform(*CRUMB_PX) * s
        mass = min(math.pi * size * size / 4.0, ball.mass * 0.02)
        ball.mass -= mass
        self._air(Chunk(self._next_id, ball.x + d * ball.r * r.uniform(0.5, 0.9),
                        min(ball.y, cap.top - REST_PX * s), d * r.uniform(40.0, 160.0) * s,
                        -r.uniform(80.0, 200.0) * s, mass, size, s, t_ms, cap.hwnd, False, "lump",
                        self._new_stroke(), mode="crumb"), t_ms)

    def _air(self, chunk: Chunk, now_ms: float) -> None:
        """Put a chunk made outside :meth:`_spawn` in the air."""
        self._next_id += 1
        if self._last_step is None or not self.chunks:
            self._last_step = now_ms
        chunk.monitor = self._monitor_of(chunk.x, chunk.y)
        self.chunks.append(chunk)
        self._enforce_budget(self._pending)

    def _cut(self, cap: Cap, x: float, d: int, start: float, behind: float,
             room: float, slope: float = PLOUGH_SLOPE) -> tuple[dict[int, float], float]:
        """Cut the pile down in front of something at ``x`` going ``d``: to its ``rest_px`` from
        ``behind`` px back up to ``start`` px ahead, then along a face rising at ``slope``.
        Takes at most ``room`` px^2, evenly less of everything if there is more. Returns the px
        taken per column, and the mass."""
        s = cap.scale
        rest = cap.rest_px
        far = max(0.0, start) + cap.max_px / slope
        a, b = sorted((x - d * behind, x + d * far))
        take: dict[int, float] = {}
        for i in range(max(0, math.floor((a - cap.x0) / cap.col)),
                       min(cap.n, math.ceil((b - cap.x0) / cap.col))):
            cx = cap.column_center(i)
            ahead = (cx - x) * d
            if ahead < -behind or not cap.visible(cx):
                continue
            over = cap.heights[i] - rest - slope * max(0.0, ahead - start)
            if over > _EPS:
                take[i] = over
        mass = sum(take.values()) * cap.col
        if mass <= _EPS or room <= _EPS:
            return {}, 0.0
        if mass > room:
            take = {i: v * room / mass for i, v in take.items()}
            mass = room
        for i, v in take.items():
            cap.heights[i] -= v
        cap.touch(min(take), max(take))
        self._pending.caps.add(cap.hwnd)
        return take, mass

    def _loosen(self, cap: Cap, t_ms: float) -> None:
        """Icicles whose overhang was just pushed away fall."""
        loose = [ic for ic in cap.icicles if ic.length > _EPS
                 and cap.heights[ic.column] < ICICLE_SUPPORT_PX * cap.scale]
        if loose:
            self._snap_icicles(cap, loose, t_ms, (0.0, 0.0), "drop", self._new_stroke())

    def _plough(self, cap: Cap, push: _Push, last: float, x: float, t_ms: float) -> bool:
        """No ball yet: move the snow the hand went through into a heap ahead of it, and roll the
        heap into a ball once there is enough. What finds no room ahead stays where it was, but at
        the end of the pile it is pushed off."""
        s, d = cap.scale, push.dir
        if push.before is None:
            push.before = list(cap.heights)
        push.ploughed += abs(x - last)
        take, mass = self._cut(cap, x, d, PLOUGH_AHEAD_PX * s, abs(x - last), math.inf)
        if mass <= _EPS:
            return False
        reach = HEAP_REACH_PX * s
        limit = cap.max_px
        near = (PLOUGH_AHEAD_PX + 3.0) * s
        weight = {}
        for i in range(cap.n):
            ahead = (cap.column_center(i) - x) * d
            if near <= ahead < reach and cap.visible(cap.column_center(i)):
                weight[i] = 1.0 - ahead / reach
        left = mass
        while left > _EPS:
            room = {i: (limit - cap.heights[i]) * cap.col for i in weight
                    if cap.heights[i] < limit - _EPS}
            if not room:
                break
            total, share = sum(weight[i] for i in room), left
            for i, free in room.items():
                give = min(free, share * weight[i] / total)
                cap.heights[i] += give / cap.col
                left -= give
        if weight:
            cap.touch(min(weight), max(weight))
        if left > _EPS:
            end = cap.x1 if d > 0 else cap.x0
            if (not cap.ground and (end - x) * d < reach
                    and left >= TYPICAL_CHUNK_MASS * s * s / 4.0):
                size = max(CHUNK_PX[0] * s, min(CHUNK_PX[1] * s, 2 * math.sqrt(left / math.pi)))
                self._air(Chunk(self._next_id, end, cap.top - size / 2.0,
                                d * TIP_MIN_PX_S * s, 0.0, left, size, s, t_ms, cap.hwnd, False,
                                "lump", self._new_stroke(), mode="push"), t_ms)
            else:
                back = left / mass
                for i, v in take.items():
                    give = min(v * back, limit - cap.heights[i])
                    cap.heights[i] += give
                    left -= give * cap.col
                for i in take if left > _EPS else ():   # a column the heap has filled since
                    give = min(left / cap.col, limit - cap.heights[i])
                    cap.heights[i] += give
                    left -= give * cap.col
        heap = {i: cap.heights[i] - push.before[i] for i in range(cap.n)
                if (cap.column_center(i) - x) * d > 0.0
                and cap.heights[i] > push.before[i] + _EPS}
        gathered = sum(heap.values()) * cap.col
        r = BALL_MIN_PX * s / 2.0
        if (gathered >= ball_mass(r, s) and push.ploughed >= PLOUGH_MIN_PX * s
                and len(self.balls_on(cap.hwnd)) < MAX_BALLS
                and not self._at_feet(cap, x + d * r * GRIP, r)):
            for i in heap:
                cap.heights[i] = push.before[i]
            push.before, push.ploughed = None, 0.0
            ball = Ball(x + d * r * GRIP, 0.0, ball_radius(gathered, s), 0.0, push.vx, cap.hwnd,
                        gathered, self._next_id, s, True, self._next_id, t_ms)
            self._next_id += 1
            self.balls.append(ball)
            # The last of the snow between the hand and the ball's middle goes into it too, or it
            # would be left standing as a spike.
            _took, more = self._cut(cap, ball.x, d, 0.0, ball.x * d - x * d + near, math.inf)
            ball.mass += more
            ball.r = ball_radius(ball.mass, s)
            self._place(cap, ball, 1.0)
            self._pending.balls_moved.add(cap.hwnd)
            self._shove(cap, t_ms, ball)
            self._tip(cap, t_ms)
        self._unsettle(cap, t_ms)
        self._loosen(cap, t_ms)
        return True

    def _kick(self, cap: Cap, a: tuple[float, float], b: tuple[float, float], vx: float,
              t_ms: float) -> bool:
        """A swipe through a ball sends it rolling."""
        hit = False
        top = ROLL_MAX_PX_S * cap.scale
        for ball in self.balls_on(cap.hwnd):
            if not (min(a[0], b[0]) - ball.r <= ball.x <= max(a[0], b[0]) + ball.r
                    and cap.visible(ball.x)):
                continue
            y = _y_on_segment(a, b, min(max(ball.x, min(a[0], b[0])), max(a[0], b[0])))
            man = self._man_on(ball)
            high = ball.y - ball.r if man is None else man.head_y - man.r
            if not high <= y <= cap.top + BRUSH_REACH_PX * cap.scale:
                continue
            speed = max(-top, min(top, vx * 1000.0 * KICK))
            if ball.vx * speed <= 0.0 or abs(speed) > abs(ball.vx):
                if ball.vx == 0.0:
                    ball.t = t_ms
                ball.vx = speed
            ball.held = False
            hit = True
        return hit

    # --- balls on a pile ---------------------------------------------------------------------

    def _roll_to(self, cap: Cap, ball: Ball, x: float) -> float:
        """Roll a ball to ``x``, turning it by the distance and taking the snow in its way in, up
        to ``BALL_MAX_PX``. A small ball rides on the ramp it cuts and a bigger one sinks through
        to the rest it leaves (``LOW_BALL_PX``). Stops at Nib's feet. Returns the mass it took."""
        s = cap.scale
        x = self._stop_at_feet(cap, ball, self._stop_at_wall(cap, ball, x))
        dx = x - ball.x
        if abs(dx) < _EPS:
            return 0.0
        man = self._man_on(ball)
        if man is not None:
            self._topple(man, ball.vx or math.copysign(TIP_MIN_PX_S * s, dx), ball.t)
        d = 1 if dx > 0 else -1
        ball.x = x
        ball.angle = (ball.angle + dx / ball.r) % math.tau
        big = BALL_MAX_PX * s / 2.0
        low = min(1.0, max(0.0, (2.0 * ball.r / s - BALL_MIN_PX) / (LOW_BALL_PX - BALL_MIN_PX)))
        start = ball.r * (1.05 * low - 0.5)
        _take, mass = self._cut(cap, x, d, start, abs(dx) - min(0.0, start),
                                ball_mass(big, s) - ball.mass,
                                RAMP_SLOPE + (PLOUGH_SLOPE - RAMP_SLOPE) * low)
        if mass > _EPS:
            ball.mass += mass
            ball.r = min(big, ball_radius(ball.mass, s))
            self._unsettle(cap, ball.t)
            self._loosen(cap, ball.t)
        self._place(cap, ball, min(1.0, abs(dx) / ball.r))
        self._pending.balls_moved.add(cap.hwnd)
        return mass

    def _support(self, cap: Cap, ball: Ball) -> float:
        """The y of a ball's middle when it lies on the snow under it: as low as a disc goes
        before it touches a column, and ``BALL_SINK`` deeper, but never into the window."""
        y = cap.top - ball.r
        i0 = max(0, math.floor((ball.x - ball.r - cap.x0) / cap.col))
        i1 = min(cap.n, math.ceil((ball.x + ball.r - cap.x0) / cap.col))
        lowest = y
        for i in range(i0, i1):
            dx = abs(cap.column_center(i) - ball.x)
            if dx < ball.r:
                lowest = min(lowest, cap.top - cap.heights[i] - math.sqrt(ball.r ** 2 - dx * dx))
        return min(y, lowest + BALL_SINK * ball.r)

    def _place(self, cap: Cap, ball: Ball, share: float) -> None:
        """Move a ball ``share`` of the way up or down to where the snow puts it."""
        if cap.ground:         # it may have grown up against the side of the screen
            ball.x = max(cap.rect[0] + ball.r, min(cap.rect[2] - ball.r, ball.x))
        want = self._support(cap, ball)
        if share >= 1.0 or abs(want - ball.y) <= SETTLED_PX * cap.scale:
            ball.y, ball.settled = want, True
        else:
            ball.y = min(ball.y + (want - ball.y) * share, cap.top - ball.r)
            ball.settled = False

    def _rest_balls(self, cap: Cap) -> None:
        """The snow under resting balls changed a little, with no timer to settle them by."""
        for ball in self.balls_on(cap.hwnd):
            self._place(cap, ball, 1.0)

    def _unsettle(self, cap: Cap, now_ms: float) -> None:
        """The snow changed: any ball no longer lying on it sinks or climbs over the next steps."""
        for ball in self.balls_on(cap.hwnd):
            if ball.settled and abs(self._support(cap, ball) - ball.y) > SETTLED_PX * cap.scale:
                if not ball.moving:
                    ball.t = now_ms
                ball.settled = False

    def _feet(self, cap: Cap) -> tuple[float, float] | None:
        """Where Nib's feet are on this pile's line, if they are: where the app says he stands
        (:meth:`set_dent`), or the middle of his rectangle while he is on the taskbar in front of
        it."""
        return cap.dent if cap.dent is not None else self._stands(cap)

    def _stands(self, cap: Cap) -> tuple[float, float] | None:
        if self.nib is None:
            return None
        left, top, right, bottom = self.nib
        if not top + NIB_FEET_FROM * (bottom - top) <= cap.top <= bottom + 2:
            return None
        return (left + NIB_FEET[0] * (right - left), left + NIB_FEET[1] * (right - left))

    def feet_on(self, hwnd: int) -> tuple[float, float] | None:
        """The span of pile ``hwnd`` Nib's feet are on, going by his rectangle alone."""
        cap = self.caps.get(hwnd)
        return self._stands(cap) if cap is not None else None

    def _at_feet(self, cap: Cap, x: float, r: float) -> bool:
        """Would a ball at ``x`` be where Nib stands?"""
        feet = self._feet(cap)
        return feet is not None and feet[0] - r < x < feet[1] + r

    def _stop_at_feet(self, cap: Cap, ball: Ball, x: float) -> float:
        """Nib's feet stop a ball rolling into them, which is news for him (once per contact);
        one he came down on may still roll away."""
        feet = self._feet(cap)
        if feet is None:
            ball.at_nib = False
            return x
        # A ball that touches him may still have grown a little: it stays where it is.
        left = max(ball.x, feet[0] - ball.r)
        right = min(ball.x, feet[1] + ball.r)
        if ball.x <= feet[0] and x > left:
            x = left
        elif ball.x >= feet[1] and x < right:
            x = right
        else:
            if max(feet[0] - x, x - feet[1]) - ball.r > NIB_CLEAR_PX * cap.scale:
                ball.at_nib = False
            return x
        ball.vx, ball.held = 0.0, False
        if not ball.at_nib:
            ball.at_nib = True
            self._pending.landed.append(Landing("nib", x, ball.y, ball.mass, "ball", cap.hwnd,
                                                "roll", ball.id))
        return x

    def _stop_at_wall(self, cap: Cap, ball: Ball, x: float) -> float:
        """The ground ends at the sides of the screen, and so does a ball rolling along it."""
        lo, hi = cap.rect[0] + ball.r, cap.rect[2] - ball.r
        if not cap.ground or lo <= x <= hi:
            return x
        if ball.vx * (x - ball.x) > 0.0:
            ball.vx = 0.0 if ball.held else -WALL_BOUNCE * ball.vx
        return max(lo, min(hi, x))

    # --- what Nib does with them, and snowmen (R4) --------------------------------------------

    def kick(self, ball_id: int, direction: int, now_ms: float) -> bool:
        """Nib kicks a ball lying on a pile (``Landing.ball``) off to the right (``direction``
        above 0) or the left. Returns whether there was one he could be seen to kick."""
        ball = next((b for b in self.balls if b.id == ball_id), None)
        if ball is None or not direction:
            return False
        cap = self.caps[ball.hwnd]
        if not cap.visible(ball.x) or self._monitor_of_edge(cap.rect) in self.fullscreen:
            return False
        if self._pushing is not None and self._pushing.hwnd == ball.hwnd:
            self._end_push()                 # he takes it off the hand that rolled it to him
        if not ball.moving:
            ball.t = now_ms
        ball.held, ball.vx = False, math.copysign(NIB_KICK_PX_S * cap.scale, direction)
        return True

    def nib_push(self, hwnd: int, x: float, direction: int, now_ms: float) -> bool:
        """Nib, standing at ``x`` on pile ``hwnd`` (a window's handle or :func:`ground_key`), sends
        a small ball rolling off from his feet, made of the snow just ahead of them. Returns
        False, and nothing happens, when there is no room, too little snow or nothing to see."""
        cap = self.caps.get(hwnd)
        if (cap is None or not direction or len(self.balls_on(hwnd)) >= MAX_BALLS
                or self._monitor_of_edge(cap.rect) in self.fullscreen):
            return False
        s, d = cap.scale, 1 if direction > 0 else -1
        feet = self._feet(cap)
        edge = x if feet is None else feet[1] if d > 0 else feet[0]
        r = NIB_BALL_PX * s / 2.0
        at, to = edge + d * r, edge + d * (2.0 * r + NIB_BALL_ROOM_PX * s)
        if (not cap.rect[0] <= min(at, to) <= max(at, to) <= cap.rect[2]
                or not cap.visible(at) or not cap.visible(to)
                or any(b.x - b.r < max(at - r, to) and b.x + b.r > min(at + r, to)
                       for b in self.balls_on(hwnd))):
            return False
        over = {}
        for i in range(cap.n):
            cx = cap.column_center(i)
            if (0.0 <= (cx - edge) * d < NIB_BALL_REACH_PX * s and cap.visible(cx)
                    and cap.heights[i] > cap.rest_px + _EPS):
                over[i] = cap.heights[i] - cap.rest_px
        have, need = sum(over.values()) * cap.col, ball_mass(r, s)
        if have < need:
            return False
        for i, v in over.items():
            cap.heights[i] -= v * need / have
        cap.touch(min(over), max(over))
        self._pending.caps.add(cap.hwnd)
        ball = Ball(at, 0.0, r, 0.0, d * NIB_ROLL_PX_S * s, cap.hwnd, need, self._next_id, s,
                    id=self._next_id, t=now_ms, at_nib=True, melts_ms=now_ms + NIB_BALL_MS)
        self._next_id += 1
        self.balls.append(ball)
        self._place(cap, ball, 1.0)
        self._pending.balls_moved.add(cap.hwnd)
        self._unsettle(cap, now_ms)
        self._loosen(cap, now_ms)
        return True

    def _man_on(self, ball: Ball) -> Snowman | None:
        return next((man for man in self.snowmen if man.body is ball), None)

    def _set_on(self, head: Chunk, now_ms: float) -> bool:
        """A ball let go of gently: if it was held right on top of one at rest, it stays there."""
        for ball in self.balls:
            cap = self.caps[ball.hwnd]
            gap = (ball.y - ball.r) - (head.y + head.r)
            if (abs(head.x - ball.x) > SET_DOWN_W * ball.r or head.r > 1.02 * ball.r
                    or not -1.5 * head.r <= gap <= SET_DOWN_PX * ball.scale or ball.moving
                    or not cap.visible(ball.x) or self._man_on(ball) is not None):
                continue
            self.ball, self._ball_samples = None, []
            ball.melts_ms = None             # it lasts as long as he does now
            self.snowmen.append(Snowman(ball, head.r, head.mass, head.seed, head.id, now_ms,
                                        head.roller))
            self._pending.balls_moved.add(cap.hwnd)
            self._pending.snowman = True
            self._refit(cap.hwnd)
            return True
        return False

    def _refit(self, hwnd: int) -> None:
        """Make the pile's extent as tall as the tallest snowman on it needs."""
        cap = self.caps.get(hwnd)
        if cap is None:
            return
        room = max((2.0 * man.r for man in self.snowmen if man.key == hwnd), default=0.0)
        if room != cap.headroom:
            cap.headroom = room
            self._pending.caps.add(hwnd)
            self._pending.moved.add(hwnd)

    def _take_apart(self, man: Snowman) -> None:
        self.snowmen.remove(man)
        self._pending.balls_moved.add(man.key)
        self._refit(man.key)

    def _topple(self, man: Snowman, vx: float, now_ms: float) -> None:
        """The head comes off, going the way he was hit; the body is a ball like any other."""
        self._take_apart(man)
        s = man.body.scale
        self._air(Chunk(self._next_id, man.x, man.head_y, vx, -TIP_MIN_PX_S * s, man.mass,
                        2.0 * man.r, s, now_ms, man.key, True, "ball", self._new_stroke(),
                        mode="topple", r=man.r, spin=vx / man.r, seed=man.seed,
                        roller=man.roller), now_ms)

    def _forget(self, ball: Ball) -> None:
        """A ball, and any head on it, simply goes."""
        man = self._man_on(ball)
        if man is not None:
            self._take_apart(man)
            self.ledger["vanished"] += man.mass
        self.balls.remove(ball)
        self.ledger["vanished"] += ball.mass

    def _melt(self, now_ms: float) -> set[int]:
        """Snowmen towards the end of their hour shrink, and at the end of it go; so do the balls
        Nib rolled and nobody touched since. Returns the piles they are on."""
        changed: set[int] = set()
        for man in list(self.snowmen):
            age = now_ms - man.born_ms
            if age < 0:
                man.born_ms = now_ms             # the clock was put back
                continue
            if age >= SNOWMAN_MS:
                self._forget(man.body)
                changed.add(man.key)
                continue
            if self._shrink(man, age - (SNOWMAN_MS - MELT_MS), (man, man.body)):
                self._place(self.caps[man.key], man.body, 1.0)
                changed.add(man.key)
        for ball in [b for b in self.balls if b.melts_ms is not None and not b.moving]:
            ball.melts_ms = min(ball.melts_ms, now_ms + NIB_BALL_MS)   # the clock was put back
            if now_ms - ball.melts_ms >= MELT_MS:
                self._forget(ball)
                changed.add(ball.hwnd)
            elif self._shrink(ball, now_ms - ball.melts_ms, (ball,)):
                self._place(self.caps[ball.hwnd], ball, 1.0)
                changed.add(ball.hwnd)
        return changed

    def _shrink(self, what: Snowman | Ball, melting_ms: float, parts: tuple) -> bool:
        """Take the melting steps ``what`` is due after ``melting_ms`` of it. Returns whether
        there were any."""
        due = int(melting_ms * (MELT_STEPS + 1) / MELT_MS)
        if due <= what.melted:
            return False
        for part in parts:
            k = MELT_SHRINK ** (due - what.melted)
            self.ledger["vanished"] += part.mass * (1.0 - k ** 3)
            part.mass, part.r = part.mass * k ** 3, part.r * k
        what.melted = due
        return True

    def _shove(self, cap: Cap, now_ms: float, held: Ball | None = None) -> None:
        """Balls push balls. The one in hand gives way to nobody, so it is worked outwards from;
        between free ones the heavier gives way less, and they go on at about a common speed."""
        row = sorted(self.balls_on(cap.hwnd), key=lambda ball: ball.x)
        if len(row) < 2:
            return
        at = row.index(held) if held in row else -1
        pairs = [(k, k + 1) for k in range(len(row) - 1)]
        if at >= 0:
            pairs = pairs[at:] + pairs[:at][::-1]
        for _ in range(1 if at >= 0 else 2):
            for i, j in pairs:
                a, b = row[i], row[j]
                over = _touching(a, b) - (b.x - a.x)
                if over <= _EPS:
                    continue
                for ball in (a, b):
                    if not ball.moving:
                        ball.t = now_ms
                total = a.mass + b.mass
                share = a.mass / total               # how much of the overlap ``b`` makes up
                if at >= 0:
                    share = 1.0 if i >= at else 0.0
                if a.vx > b.vx:                      # closing: one mostly inelastic bump
                    common = (a.mass * a.vx + b.mass * b.vx) / total
                    kick = BALL_BOUNCE * (a.vx - b.vx)
                    if at >= 0:
                        if i >= at:
                            b.vx = a.vx
                        else:
                            a.vx = b.vx
                    else:
                        a.vx = common - kick * b.mass / total
                        b.vx = common + kick * a.mass / total
                self._roll_to(cap, b, b.x + over * share)
                if at < 0:                           # ``b`` may be up against Nib's feet
                    share = max(0.0, over - _touching(a, b) + (b.x - a.x)) / over
                self._roll_to(cap, a, a.x - over * (1.0 - share))
                if at < 0:                           # ...or ``a``
                    self._roll_to(cap, b, max(b.x, a.x + _touching(a, b)))
        if at >= 0 and (cap.ground or self._feet(cap) is not None):
            # A row pushed up against Nib's feet, or the side of the screen, stops, the hand's own
            # ball included.
            for i, j in pairs[::-1]:
                a, b = row[i], row[j]
                over = _touching(a, b) - (b.x - a.x)
                if over > _EPS:
                    back = a if i >= at else b
                    self._roll_to(cap, back, back.x - over if back is a else back.x + over)
                    back.vx = 0.0

    def _tip(self, cap: Cap, now_ms: float) -> None:
        """Balls whose middle has passed the window's side fall off it."""
        left, _top, right, _bottom = cap.rect
        s = cap.scale
        for ball in self.balls_on(cap.hwnd):
            d = 1 if ball.x > right + TIP_PX * s else -1 if ball.x < left - TIP_PX * s else 0
            if d:
                if not cap.visible(ball.x):
                    # Behind another window: it would fall in front of it, out of nowhere.
                    self._forget(ball)
                    self._pending.balls_moved.add(cap.hwnd)
                    continue
                speed = max(TIP_MIN_PX_S * s, min(ROLL_MAX_PX_S * s, ball.vx * d))
                self._ball_falls(ball, d * speed, now_ms, "push")

    def _ball_falls(self, ball: Ball, vx: float, now_ms: float, mode: str) -> None:
        man = self._man_on(ball)
        if man is not None:
            self._topple(man, vx, now_ms)
        self.balls.remove(ball)
        self._pending.balls_moved.add(ball.hwnd)
        self._air(Chunk(self._next_id, ball.x, ball.y, vx, 0.0, ball.mass, 2.0 * ball.r,
                        ball.scale, now_ms, ball.hwnd, False, "ball", self._new_stroke(),
                        mode=mode, r=ball.r, angle=ball.angle, spin=vx / ball.r, seed=ball.seed,
                        roller=True), now_ms)

    def _drop_balls(self, cap: Cap, now_ms: float) -> int:
        """The pile's window went: the balls you could see fall. The rest go with the cap."""
        made = 0
        for ball in self.balls_on(cap.hwnd):
            if cap.visible(ball.x):
                self._ball_falls(ball, 0.0, now_ms, "drop")
                made += 1
        return made

    def _ball_lands(self, c: Chunk, cap: Cap, now_ms: float) -> bool:
        """A falling ball came down on a pile: it lies there, a ball still, if there is room."""
        there = self.balls_on(cap.hwnd)
        left, _top, right, _bottom = cap.rect
        # Its size goes by the pile's scale: the same ball, on a monitor with another DPI.
        r = c.r if cap.scale == c.scale else min(BALL_MAX_PX * cap.scale / 2.0,
                                                 ball_radius(c.mass, cap.scale))
        x = c.x if not cap.ground else max(left + r, min(right - r, c.x))
        ball = Ball(x, min(c.y, cap.top - r), r, c.angle, 0.6 * c.vx, cap.hwnd, c.mass, c.seed,
                    cap.scale, id=c.id, t=now_ms, settled=False)
        if (len(there) >= MAX_BALLS or not left <= c.x <= right or self._at_feet(cap, x, r)
                or any(abs(o.x - x) < _touching(o, ball) for o in there)):
            return False
        self._remove(c)
        self.balls.append(ball)
        return True

    def _burst(self, c: Chunk, now_ms: float) -> None:
        """A ball that came down where it cannot lie breaks into lumps, which hop and then land
        like any others: they carry its snow, so it is they that are reported and booked."""
        self._remove(c)
        r, s = self.rng, c.scale
        n = max(3, min(BURST_CHUNKS, math.ceil(c.mass / (TYPICAL_CHUNK_MASS * s * s))))
        size = max(CHUNK_PX[0] * s, min(CHUNK_PX[1] * s, 2.0 * c.r / math.sqrt(n)))
        group = self._new_stroke()
        for k in range(n):
            side = 2.0 * (k + 0.5) / n - 1.0
            self._air(Chunk(self._next_id, c.x + side * c.r * 0.8, c.y + r.uniform(-0.4, 0.4) * c.r,
                            c.vx * 0.4 + (side + r.uniform(-0.3, 0.3)) * BURST_PX_S * s,
                            -r.uniform(0.3, 1.2) * BURST_PX_S * s, c.mass / n,
                            size * r.uniform(0.7, 1.1), s, now_ms, 0, True, "lump", group,
                            mode="burst"), now_ms)

    def _roll(self, now_ms: float) -> None:
        """Move every ball that moves on to ``now_ms``. Each keeps its own clock (``Ball.t``),
        because the hand moves the ball it has between two steps."""
        if not self.rolling:
            return
        piles: set[int] = set()
        for ball in list(self.balls):
            if not ball.moving:
                continue
            cap = self.caps[ball.hwnd]
            piles.add(ball.hwnd)
            dt = max(0.0, min(float(MAX_STEP_MS), now_ms - ball.t)) / 1000.0
            if ball.held and 0.0 <= now_ms - ball.t <= HOLD_MS:
                continue                      # the hand is moving it
            ball.held, ball.t = False, now_ms
            if self._pushing is not None and self._pushing.ball is ball:
                ball.vx = self._pushing.vx = 0.0     # held still under the hand, not let go of
            if ball.vx != 0.0:
                s = cap.scale
                slow = ROLL_FRICTION_PX_S2 * s * dt
                speed = max(0.0, abs(ball.vx) - slow)
                to = ball.x + math.copysign((abs(ball.vx) + speed) / 2.0 * dt, ball.vx)
                ball.vx = math.copysign(speed, ball.vx) if speed > ROLL_STOP_PX_S * s else 0.0
                self._roll_to(cap, ball, to)
            if not ball.settled:
                self._place(cap, ball, 1.0 - math.exp(-dt * 1000.0 / SETTLE_MS))
                self._pending.balls_moved.add(cap.hwnd)
        for hwnd in piles:
            cap = self.caps[hwnd]
            held = next((ball for ball in self.balls_on(hwnd) if ball.held), None)
            self._shove(cap, now_ms, held)
            self._tip(cap, now_ms)

    # --- releasing snow into the air ---------------------------------------------------------

    def _release(self, cap: Cap, keeps: dict[int, float], now_ms: float,
                 velocity: tuple[float, float], mode: str, lands_on_source: bool,
                 group: int) -> int:
        """Cut columns down to their ``keeps`` height and send what came off up as chunks.

        The removed snow is split, left to right, into runs of about equal mass, one chunk each,
        so mass is conserved exactly and the chunks come from where the snow was."""
        removed: list[tuple[int, float, float]] = []   # (column, mass, band centre y)
        for i in sorted(keeps):
            h = cap.heights[i]
            k = min(h, keeps[i])
            if h - k <= _EPS:
                continue
            removed.append((i, (h - k) * cap.col, cap.top - (h + k) / 2.0))
            cap.heights[i] = k
        if not removed:
            return 0
        cap.touch(removed[0][0], removed[-1][0])
        self._unsettle(cap, now_ms)
        self._pending.caps.add(cap.hwnd)
        total = sum(m for _i, m, _y in removed)
        n = max(1, min(MAX_PER_RELEASE, math.ceil(total / (TYPICAL_CHUNK_MASS * cap.scale ** 2))))
        per = total / n
        made = 0
        acc_m = acc_x = acc_y = 0.0
        for idx, (i, m, y) in enumerate(removed):
            acc_m += m
            acc_x += cap.column_center(i) * m
            acc_y += y * m
            last = idx == len(removed) - 1
            if acc_m >= per - _EPS or last:
                self._spawn(cap, acc_x / acc_m, acc_y / acc_m, acc_m, now_ms, velocity, mode,
                            lands_on_source, group, "lump")
                made += 1
                acc_m = acc_x = acc_y = 0.0
        # Icicles lose their hold when the overhang above them goes.
        loose = [ic for ic in cap.icicles if ic.length > _EPS
                 and cap.heights[ic.column] < ICICLE_SUPPORT_PX * cap.scale]
        made += self._snap_icicles(cap, loose, now_ms, velocity, mode, group)
        return made

    def _snap_icicles(self, cap: Cap, icicles: Iterable[Icicle], now_ms: float,
                      velocity: tuple[float, float], mode: str, group: int) -> int:
        made = 0
        for ic in icicles:
            if ic.length <= _EPS:
                continue
            self._spawn(cap, ic.x, cap.top + ic.length / 2.0, ic.mass, now_ms, velocity, mode,
                        False, group, "shard")
            ic.length = 0.0
            cap.touch(ic.column, ic.column)
            made += 1
        if made:
            self._pending.caps.add(cap.hwnd)
        return made

    def _spawn(self, cap: Cap, x: float, y: float, mass: float, now_ms: float,
               velocity: tuple[float, float], mode: str, lands_on_source: bool, group: int,
               kind: str) -> None:
        r, s = self.rng, cap.scale
        vx, vy = velocity
        if mode == "brush":
            vx = vx * r.uniform(0.6, 1.1) + r.uniform(-1.0, 1.0) * JITTER_PX_S * s
            vy = -r.uniform(*BRUSH_POP_PX_S) * s
        elif mode == "flick":
            vx = vx * r.uniform(0.85, 1.05) + r.uniform(-1.0, 1.0) * JITTER_PX_S * s
            vy = vy * r.uniform(0.85, 1.05)
            speed, top = math.hypot(vx, vy), MAX_THROW_PX_S * s
            if speed > top:
                vx, vy = vx * top / speed, vy * top / speed
        else:   # dropped, or released by the window stack with a velocity of its own
            vx += r.uniform(-1.0, 1.0) * JITTER_PX_S * s * 0.75
            vy += r.uniform(-0.5, 1.0) * JITTER_PX_S * s
        x += r.uniform(-0.5, 0.5) * cap.col
        size = max(CHUNK_PX[0] * s, min(CHUNK_PX[1] * s, 2.0 * math.sqrt(mass / math.pi)))
        if self._last_step is None or not self.chunks:
            self._last_step = now_ms   # the flight starts now, not at the last flight's end
        chunk = Chunk(self._next_id, x, y, vx, vy, mass, size, s, now_ms, cap.hwnd,
                      lands_on_source, kind, group, mode=mode)
        self._next_id += 1
        chunk.monitor = self._monitor_of(chunk.x, chunk.y)
        self.chunks.append(chunk)
        self._enforce_budget(self._pending)

    # --- the flight --------------------------------------------------------------------------

    @property
    def airborne(self) -> bool:
        """True while anything is in the air: run the animation timer only then."""
        return bool(self.chunks)

    @property
    def rolling(self) -> bool:
        """True while any ball is pushed, rolls or settles: the animation timer is needed then
        too. Balls at rest need none."""
        return any(ball.moving for ball in self.balls)

    @staticmethod
    def frame_ms(on_battery: bool = False) -> int:
        return 1000 // (FPS_BATTERY if on_battery else FPS)

    @property
    def mass_in_caps(self) -> float:
        """The snow on the windows: the piles and the balls lying on them."""
        return sum(cap.mass for cap in self.caps.values()) + self.mass_in_balls

    @property
    def mass_in_balls(self) -> float:
        return (sum(ball.mass for ball in self.balls)
                + sum(man.mass for man in self.snowmen))

    @property
    def mass_in_air(self) -> float:
        held = self.ball.mass if self.ball is not None else 0.0
        return sum(c.mass for c in self.chunks) + held

    def step(self, now_ms: float, pointer: tuple[float, float] | None = None) -> Changes:
        """Advance the airborne snow and the balls to ``now_ms`` (feeding one pointer sample
        first, if given); return what changed since the last call. Empty, and falsy, when
        nothing moved."""
        if pointer is not None:
            self.pointer(pointer[0], pointer[1], now_ms)
        self._roll(now_ms)
        out, self._pending = self._pending, Changes()
        out.balls_moved.intersection_update(self.caps)
        out.caps.intersection_update(self.caps)   # belt and braces: remove_cap sees to it
        out.moved.intersection_update(self.caps)
        if not self.chunks:
            self._last_step = now_ms
            return out
        last = self._last_step if self._last_step is not None else now_ms
        elapsed = max(0.0, min(float(MAX_STEP_MS), now_ms - last))
        self._last_step = now_ms
        dirty: dict[tuple[int, int], list[Rect]] = {}

        def mark(chunk: Chunk, rect: Rect | None) -> None:
            if rect is not None:
                dirty.setdefault((chunk.monitor, chunk.group), []).append(rect)

        # Every chunk's last reported spot is dirty whatever happens to it now.
        for c in self.chunks:
            mark(c, c.rect)
        substeps = max(1, math.ceil(elapsed / SUBSTEP_MS))
        dt = elapsed / substeps / 1000.0
        for _ in range(substeps):
            for c in list(self.chunks):
                self._advance(c, dt, now_ms, out)
        for c in list(self.chunks):
            if now_ms - c.born > MAX_AIR_MS:
                self._fade(c, out)
        self._enforce_budget(out)
        for c in self.chunks:
            c.rect = _chunk_rect(c)
            mark(c, c.rect)
        grouped = [r for rs in out.boxes.values() for r in rs]   # faded at spawn, from the pointer
        for rects in dirty.values():
            box = rects[0]
            for r in rects[1:]:
                box = _union(box, r)
            grouped.append(box)
        # Each monitor's flight layer repaints every box that touches it: a chunk crossing from
        # one monitor to the other is erased on the first and drawn on the second.
        out.boxes = {}
        for box in grouped:
            for idx, mon in enumerate(self.monitors):
                if box[0] < mon[2] and mon[0] < box[2] and box[1] < mon[3] and mon[1] < box[3]:
                    out.boxes.setdefault(idx, []).append(box)
        for monitor in out.boxes:
            out.boxes[monitor] = _merge_boxes(out.boxes[monitor])
        return out

    def _advance(self, c: Chunk, dt: float, now_ms: float, out: Changes) -> None:
        s = c.scale
        x0, y0 = c.x, c.y
        c.vy = min(TERMINAL_PX_S * s, c.vy + GRAVITY_PX_S2 * s * dt)
        c.vx *= math.exp(-(SNOWBALL_DRAG if c.kind == "ball" else AIR_DRAG) * dt)
        c.x += c.vx * dt
        c.y += c.vy * dt
        c.angle += c.spin * dt
        c.monitor = self._monitor_of(c.x, c.y)
        if (not c.misses_nib and self.nib is not None
                and _segment_hits_rect((x0, y0), (c.x, c.y), self.nib, c.size / 2.0)):
            self._land(c, "nib", out)
            return
        if c.kind == "ball" and c.mode == "throw":
            for man in self.snowmen:
                if (self.caps[man.key].visible(man.x)
                        and _segment_hits_rect((x0, y0), (c.x, c.y), man.rect(), c.r)):
                    man.body.t = now_ms              # a hit: he loses his head, and rolls
                    man.body.vx = max(-1.0, min(1.0, c.vx / (600.0 * s))) * 150.0 * s
                    self._topple(man, c.vx * 0.4, now_ms)
                    self._burst(c, now_ms)
                    return
        if c.vy > 0 and self._land_on_cap(c, y0, now_ms, out):
            return
        if c.monitor < 0:
            self._land(c, "floor", out)   # off every screen: gone
            return
        # A floor is landed on from above, so snow knocked off a window just under a taskbar (on
        # the monitor stacked above) is not lifted onto it. And a screen's bottom edge is no floor
        # where another monitor carries on below it: the snow keeps falling down that one.
        r, floor = c.size / 2.0, self.floors[c.monitor]
        if y0 + r < floor <= c.y + r and not self._continues_below(c.monitor, floor, c.x):
            c.y = floor - r
            if c.roller:
                self._burst(c, now_ms)
            else:
                self._land(c, "floor", out)

    def _land_on_cap(self, c: Chunk, y_before: float, now_ms: float, out: Changes) -> bool:
        """A falling chunk whose bottom crossed a cap's surface this substep settles into it. A
        rolled ball stays a ball there if there is room, and bursts if there is not."""
        best: tuple[float, Cap, int] | None = None
        sink = c.r * (1.0 - BALL_SINK) if c.roller else c.size / 4.0
        for cap in self.caps.values():
            if cap.hwnd == c.source and not c.lands_on_source:
                continue
            i = cap.column_at(c.x)
            if i is None or not cap.visible(c.x):
                continue
            surface = cap.top - cap.heights[i]
            if y_before + sink <= surface < c.y + sink and (best is None or surface < best[0]):
                best = (surface, cap, i)
        if best is None:
            return False
        surface, cap, i = best
        if c.roller:
            c.y = surface - sink
            if self._ball_lands(c, cap, now_ms):
                out.balls_moved.add(cap.hwnd)
                out.landed.append(Landing("cap", c.x, surface, c.mass, c.kind, cap.hwnd, c.mode))
            else:
                self._burst(c, now_ms)
            return True
        spread = GROUND_SPREAD_COLS if cap.ground else 2
        if not self._deposit(cap, i, c.mass, spread):
            return False   # no room left on that pile: it keeps falling past
        c.y = surface - sink
        self._remove(c)
        out.landed.append(Landing("cap", c.x, surface, c.mass, c.kind, cap.hwnd, c.mode))
        cap.touch(i - spread, i + spread)
        self._unsettle(cap, now_ms)
        out.caps.add(cap.hwnd)
        return True

    def _deposit(self, cap: Cap, i: int, mass: float, spread: int = 2) -> bool:
        """Spread ``mass`` over the columns around ``i`` (a little mound, 1-2-3-2-1), never past
        the pile's ``max_px``. False, and nothing changed, if there is not room for all of it -
        but the ground takes what it has room for, and the rest is gone."""
        cols = [j for j in range(i - spread, i + spread + 1)
                if 0 <= j < cap.n and cap.visible(cap.column_center(j))]
        limit = cap.max_px
        room = {j: max(0.0, limit - cap.heights[j]) * cap.col for j in cols}
        free = sum(room.values())
        if free < mass - _EPS:
            if not cap.ground or free <= _EPS:
                return False
            self.ledger["floor"] += mass - free
            mass = free
        weight = {j: spread + 1 - abs(j - i) for j in cols}
        left = mass
        while left > _EPS:
            open_cols = [j for j in cols if room[j] > _EPS]
            if not open_cols:
                break
            total_w = sum(weight[j] for j in open_cols)
            share = left
            for j in open_cols:
                give = min(room[j], share * weight[j] / total_w)
                room[j] -= give
                cap.heights[j] += give / cap.col
                left -= give
        return True

    def _land(self, c: Chunk, where: str, out: Changes) -> None:
        self._remove(c)
        self.ledger[where] += c.mass
        out.landed.append(Landing(where, c.x, c.y, c.mass, c.kind, mode=c.mode))

    def _fade(self, c: Chunk, out: Changes) -> None:
        self._remove(c)
        self.ledger["faded"] += c.mass
        out.faded += 1

    def _remove(self, c: Chunk) -> None:
        self.chunks.remove(c)

    def _enforce_budget(self, out: Changes) -> None:
        """At most ``budget`` chunks per monitor; the oldest fade first."""
        counts: dict[int, int] = {}
        for c in self.chunks:
            counts[c.monitor] = counts.get(c.monitor, 0) + 1
        for monitor, count in counts.items():
            if count <= self.budget:
                continue
            on = sorted((c for c in self.chunks if c.monitor == monitor),
                        key=lambda c: (c.born, c.id))
            for c in on[:count - self.budget]:
                if c.rect is not None:   # it was drawn: erase it
                    out.boxes.setdefault(c.monitor, []).append(c.rect)
                self._fade(c, out)

    def _monitor_of(self, x: float, y: float) -> int:
        """The monitor under a point; above the top of the screens (thrown high), the one whose
        columns it is over; -1 when it is beside every screen."""
        for idx, (left, top, right, bottom) in enumerate(self.monitors):
            if left <= x < right and top <= y < bottom:
                return idx
        for idx, (left, top, right, _bottom) in enumerate(self.monitors):
            if left <= x < right and y < top:
                return idx
        return -1

    def _continues_below(self, idx: int, floor: float, x: float) -> bool:
        """Is ``floor`` monitor ``idx``'s own bottom edge, with another monitor right under it at
        ``x``?"""
        bottom = self.monitors[idx][3]
        return floor >= bottom and any(
            j != idx and left <= x < right and top <= bottom < bot
            for j, (left, top, right, bot) in enumerate(self.monitors))


# --- geometry helpers ----------------------------------------------------------------------------


def _y_on_segment(a: tuple[float, float], b: tuple[float, float], x: float) -> float:
    if abs(b[0] - a[0]) < _EPS:
        return b[1]
    t = (x - a[0]) / (b[0] - a[0])
    return a[1] + (b[1] - a[1]) * max(0.0, min(1.0, t))


def _x_on_segment(a: tuple[float, float], b: tuple[float, float], y: float) -> float:
    if abs(b[1] - a[1]) < _EPS:
        return b[0]
    t = (y - a[1]) / (b[1] - a[1])
    return a[0] + (b[0] - a[0]) * max(0.0, min(1.0, t))


def _segment_hits_rect(a: tuple[float, float], b: tuple[float, float], rect: Rect,
                       pad: float) -> bool:
    """Liang-Barsky: does the segment ``a``-``b`` touch ``rect`` grown by ``pad``? A segment, not
    the end point, so a fast chunk cannot step over him between two frames."""
    left, top, right, bottom = rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - left), (dx, right - a[0]), (-dy, a[1] - top), (dy, bottom - a[1])):
        if abs(p) < _EPS:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


def _chunk_rect(c: Chunk) -> Rect:
    r = c.size / 2.0
    return (math.floor(c.x - r) - 1, math.floor(c.y - r) - 1,
            math.ceil(c.x + r) + 1, math.ceil(c.y + r) + 1)


def _touching(a: Ball, b: Ball) -> float:
    """How far apart the middles of two balls are, sideways, when they just touch: a small one
    tucks in a little under a big one. By their sizes, as on level snow, not by how high each lies
    just now: the snow growing under two at rest evens that out, and would leave them overlapping."""
    reach = (a.r + b.r) * BALL_TOUCH
    return math.sqrt(max(0.0, reach * reach - (a.r - b.r) ** 2))


def _union(a: Rect, b: Rect) -> Rect:
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _area(r: Rect) -> int:
    return max(0, r[2] - r[0]) * max(0, r[3] - r[1])


def _intersect(a: Rect, b: Rect) -> Rect | None:
    r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
    return r if r[0] < r[2] and r[1] < r[3] else None


def _covers(r: Rect, monitor: Rect) -> bool:
    """Does a window cover a whole monitor? With ``is_fullscreen_on_monitor``'s 1 px of slack."""
    slack = 1
    return (r[0] <= monitor[0] + slack and r[1] <= monitor[1] + slack
            and r[2] >= monitor[2] - slack and r[3] >= monitor[3] - slack)


def _merge_spans(spans: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for a, b in sorted(s for s in spans if s[1] > s[0]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _shown_width(rect: Rect, band: float, front: Iterable[tuple[int, Rect, bool]]) -> float:
    """How much of a window's top edge the windows ``front`` of it leave showing, by the rule
    ``Cap.covered`` goes by: one covers the columns it spans if it reaches into the ``band`` px
    above the edge. What the pool ranks windows by - it is where the pile would be."""
    left, top, right, _bottom = rect
    spans = [(float(max(r[0], left)), float(min(r[2], right))) for _h, r, _z in front
             if r[1] < top and r[3] > top - band]
    return (right - left) - sum(b - a for a, b in _merge_spans(spans))


def clip(rect: Rect, occluders: Iterable[Rect]) -> list[Rect]:
    """What of ``rect`` the ``occluders`` leave showing, as rectangles that do not overlap: the
    view's clip for a cap strip (``rect`` its :meth:`Cap.extent`, ``occluders`` its
    :attr:`Cap.occluders`), as a ``QRegion`` or a mask. Empty when it is all hidden. Pure, and
    small: a strip has a few windows in front of it at most."""
    pieces = [tuple(rect)] if _area(rect) > 0 else []
    for o in occluders:
        out: list[Rect] = []
        for p in pieces:
            if _intersect(p, o) is None:
                out.append(p)
                continue
            if p[1] < o[1]:
                out.append((p[0], p[1], p[2], o[1]))     # the band above it
            if o[3] < p[3]:
                out.append((p[0], o[3], p[2], p[3]))     # the band below it
            top, bottom = max(p[1], o[1]), min(p[3], o[3])
            if p[0] < o[0]:
                out.append((p[0], top, o[0], bottom))    # beside it, left
            if o[2] < p[2]:
                out.append((o[2], top, p[2], bottom))    # beside it, right
        pieces = out
    return pieces


def _merge_boxes(boxes: list[Rect]) -> list[Rect]:
    """Merge any two boxes whose union is barely bigger than the pair (``guard_fx._Dirty.rects``'s
    rule): every separate repaint has a fixed cost, but a union of two far-apart boxes is a near
    full-window flush. There are only ever a few, one per stroke."""
    out = list(boxes)
    merged = True
    while merged and len(out) > 1:
        merged = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                u = _union(out[i], out[j])
                if _area(u) <= (_area(out[i]) + _area(out[j])) * 1.25 + 4096:
                    out[i] = u
                    del out[j]
                    merged = True
                    break
            if merged:
                break
    return out
