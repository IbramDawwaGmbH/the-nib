# Rolling snow: push it, roll it, tip it off the edge

> **Status:** approved by the owner on 2026-12-23 and built on `feat/rolling-snow`; all
> 42 suites passed on 2026-12-28. Two targets were missed: CPU at rest
> (R3) and the cost of the flakes (R0, R5), which are therefore off by default. Builds on
> `CHRISTMAS-SNOW-PLAN.md` (its ground rules in section 0 and its measurements in 1.6 still apply).
>
> - [x] R0 measure two unknowns
> - [x] R1 the model: pushing and rolling
> - [x] R2 the look
> - [x] R3 snow on the taskbar
> - [x] R4 Nib joins in
> - [x] R5 falling flakes - built, off by default; the owner to decide
> - [x] R6 docs and release - docs done, not released

## 1. The reference (a 14 s screen recording of a holiday web page)

Read frame by frame at 15 FPS with the contrast raised.

1. A smooth, rounded pile about 24 px high lies on the top edge of a box.
2. Over the snow the pointer becomes an open hand. The hand stays open throughout, so moving
   appears to be enough; the recording cannot show whether a button was held.
3. The hand ploughs: snow in front is pushed up, a thin rest stays behind, and the pile stays soft.
4. After a short push the snow gathers into a ball just ahead of the hand.
5. The ball rolls along the pile and grows from about 18 to about 54 px as it takes snow in.
6. A ball that is left alone rests where it is. Several can lie on the pile at once.
7. Balls push each other. Pushed over the end, they tip off and fall outside the box.
8. Crumbs break off while pushing. Small flakes drift down over the whole page all the time.
9. In 14 seconds the edge was cleared and had not visibly regrown.

## 2. Nib today, side by side

| | Recording | Nib today |
| --- | --- | --- |
| Slow push | Ploughs the snow | Nothing (needs over 0.8 px/ms) |
| Fast swipe | Not shown | Knocks lumps into the air |
| Balls | Roll, grow, rest, collide | Only in the 30 s play mode, fixed 16 px, thrown |
| Surface | Smooth, matt, fine grain | Bumpier, glossy, sparkles, icicles |
| Falling flakes | Always | None (owner's decision, November) |
| Where | One box | Every window that is not maximised |

Fast swipes, icicles, landing on other windows and Nib's reactions stay.

## 3. Rules

- **Never in the way of work.** Outside play mode all snow stays click-through. The pointer is only
  read, never captured, so the real cursor cannot become a hand there. In play mode the layer owns
  the input, so it can: open hand over snow, closed hand while holding a ball.
- **Crossing is not pushing.** People cross a window's top edge all day to reach tabs and the close
  button. A push starts only after about 24 px of mostly sideways travel inside the snow. Going
  straight through leaves the pile alone.
- **Idle stays idle.** A ball at rest is painted into its pile's strip. Timers run only while
  something moves. The accepted 0.14 % of one core at rest must not rise (flakes excepted, R5).
- **Snow is conserved**, as now: what a ball gains, the pile loses.

## 4. Packages

### R0 - Measure two unknowns
- Re-rendering a whole pile takes 9-25 ms, too slow for a pile that follows the pointer. Measure
  re-rendering only the changed columns. Target: under 4 ms.
- Flakes drawn by Qt over two monitors cost 45 % of one core at 30 FPS. Measure a DirectComposition
  layer, where Windows moves a pre-drawn flake texture on the graphics card. Target: under 1 %.
  If it misses, R5 falls back to section R5's lighter version.

**Done.** Columns: met. Redrawing a 150 px change takes 1.3-1.4 ms (median; 2.5 ms at worst of 80)
against 3.3 ms for a whole 700 px pile and 10.2 ms for a 2560 px one (96 DPI, offscreen). Flakes:
missed. Nib's own process stays at 0.03-0.05 % with or without them, but `dwm.exe` takes 12-14 % of
a core more for "light" and 27 % for "full" (two 2560x1440 monitors at 143 Hz).

### R1 - The model (`snow.py`, no Qt)
- `_plough`: slow, sideways movement moves snow from the columns behind the pointer to those ahead,
  leaving a thin rest. Above the brush speed today's swipe takes over.
- `Ball`: position, radius, spin, speed, and the pile it lies on. Forms once enough snow is
  gathered (18 px), grows by the snow it takes in, up to 56 px at 96 DPI.
- Rolling with friction, balls pushing balls, resting, and tipping off either end into the
  existing fall code. Spin follows distance rolled.
- A falling ball lands on a lower pile and stays a ball if there is room, otherwise it bursts into
  lumps. A window that moves or closes drops its balls. At most 6 balls per pile.
- Tests: crossing never pushes; pushing does; snow conserved; growth and size cap; collisions;
  tipping both ends; rest means no timer.

**Done**, tests passed 2026-12-28 (42 of 42) (`smoke_snow_roll`). On a full 700 px pile a ball forms after
67-77 px of pushing, about 21 px across, and is 51 px at the far end. A push needs 24 px of nearly
level travel, or 12 px on a ball.

### R2 - The look (`snow_overlay.py`)
- A calmer, matt surface with fine blue-grey grain and wider, softer mounds. Fewer sparkles.
- Balls slightly uneven, with grain that turns as they roll while the light stays top-left. The
  current ball's round craters go: at large sizes it reads as a moon.
- A soft contact shadow under each ball, crumbs while ploughing.
- Partial pile rendering from R0.

**Done**, tests passed 2026-12-28 (42 of 42) (`smoke_snow_roll_overlay`). A pile is drawn in 64 px tiles,
so a partial redraw is pixel for pixel the full one. Pushing a ball: 18 % of a core at 30 frames a
second, 3.5 ms a frame (median), 9.5 ms at worst. A swipe with snow in the air: 8 %. The pointer
moving near the snow: 4 %.

### R3 - Snow on the taskbar
- Maximised windows carry no snow, so a desktop of maximised windows shows none at all. A pile
  along the top of the taskbar gives every screen some, and gives balls ground to land and roll on.
- Lower than window piles (about 12 px), clear of Nib's feet, hidden with an auto-hiding taskbar
  and behind fullscreen apps, and only for a taskbar at the bottom.

**Done**, tests passed 2026-12-28 (42 of 42) (`smoke_snow_ground`). To stay above maximised windows it
asks Windows to say when the front window changes (`win.watch_foreground`). **Idle target missed**:
0.18-0.35 % of a core a run with it, 0.20-0.25 % without it, 0.17-0.28 % for the last commit on the
same desktop, all above 0.14 %. Its own steady share is about 0.014 points. A window that raises
itself twice covers it for about 0.1 s. Not tried: an auto-hiding taskbar for real, a 150 % monitor,
unplugging a monitor.

### R4 - Nib joins in
- A ball rolling into him: he is startled, then kicks it back (the `football` animation exists).
- Now and then, standing on a pile or the taskbar, he rolls a small ball a short way himself.
- Two balls stacked by hand in play mode become a small snowman; he waves at it. It melts after an
  hour, or when knocked over.
- Behind the shared moment cooldown. `fidget_rate` and `quirk_rate` must not move.

**Done**, tests passed 2026-12-28 (42 of 42) (`smoke_snow_nib_roll`, `smoke_snow_ground`; the two rates
were not run in the final review). Left alone for two simulated hours he rolled 5 balls. Added
beyond the plan: a ball of his that nobody touches melts after 20 minutes, over 5 more, or his own
would fill the taskbar's six places within hours. His drawn football is always on his right, and he
walks past resting balls.

### R5 - Falling flakes
- Setting `snow_flakes`: `"off" | "light" | "full"`. Off under fullscreen apps, focus sessions, the
  guard, snooze, ghost mode and on battery.
- If R0's graphics-card layer works: about 100 small flakes per monitor at different depths.
- If not: a few flakes near each growing pile only, and none once the piles are full.

**Done, with a different default**, tests passed 2026-12-28 (42 of 42). `snow_flakes.py`: "light" is about
35 flakes on a 1920x1080 monitor, "full" about 100. The graphics-card layer works but missed R0's
target, so the default is `"off"`; the lighter version near growing piles was not built. Flakes can
stay up to about 0.7 s over a new fullscreen app, and 2-3 s after a monitor change. 30 snoozes in a
row took memory from 83 to 89 MB, level over the last 20. A graphics driver restart was not tried.

### R6 - Docs and release
- USING-HIM, BEHAVIOUR, HOW-IT-WORKS, PRIVACY, SETTINGS, CHANGELOG, suite counts.

**Done** for the docs (42 suites, `check_docs` agrees). The release waits for the owner's word.

## 5. Decisions (owner, 2026-12-23)

1. Falling flakes: yes, `"light"` by default, provided R0 shows they are cheap enough. (It did not,
   so they are `"off"` by default until the owner decides.)
2. Snow on the taskbar: yes.
3. Order: R1 and R2 first, then the rest.
