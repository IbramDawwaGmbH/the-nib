# How it works

The parts that are not obvious, and why they are the way they are.

[← back to the README](../README.md)

---

## How it works

### The feet do not slide

The sheet declares `walk_step_px` — how far one walk frame of leg travel covers — and the cycle is
drawn so a planted leg's offset steps back by exactly that much per frame. So he must advance
exactly one stride per animation frame.

Rather than integrate a velocity separately from the animation (the classic moonwalk bug),
`behavior._walk` derives the distance from the animation's own progress: one scaled delta drives
both. Easing then works by slowing the *animation*, which is how a real gait slows — less time per
step, same stride length.

This is verified to hold to exactly `walk_step_px × sprite_scale` per stride — **6.000000px** at
scale 2 (the default at 96 DPI) and **9.000000px** at scale 3 — independent of tick rate, tested at
8, 16, 30 and 50ms.

### Qt runs in physical pixels

`QT_ENABLE_HIGHDPI_SCALING=0` is set before Qt is imported. Qt's own scaling would put widget
coordinates in device-independent pixels while Win32 reports physical ones, making the taskbar
alignment error-prone — and Qt would resample the sprite at a fractional factor and blur it.
Instead the app picks an **integer** scale from monitor DPI and scales the art itself with
nearest-neighbour. Ordinary chrome is scaled manually via `ui_scale` to compensate.

Crossing to a monitor with a different DPI re-picks the scale and rebuilds the art, so he stays the
same physical size — unless you pin `sprite_scale` yourself.

### Clicks pass through empty space

A translucent Qt window still swallows mouse events over fully transparent pixels, which would
block a 96×96 chunk of your taskbar. So each frame installs a `QRegion` mask taken from the
sprite's alpha. That mask is pixel-exact *only because* the art contract bans partial alpha.

### The clock adapts to what is about to happen

A fixed 33fps tick spends most of its budget recomputing a frame nobody can see — an idle breathing
frame lasts 450ms. `behavior.next_tick_ms` returns the time until the next frame flip or pending
timer, and the app sets its timer to that: standing, sitting or sleeping drop to the 250ms ceiling,
about **4 ticks a second instead of 33**. Movement is paced at ~20fps, which is safe because the
gait is tick-rate independent and 20fps is finer than the sprite's own 2px grid.

Measured cost: **~1.3% of one core on average, ranging 0.7%–2.8%** across 45-second samples. That
spread is noise in *him*, not in the measurement — it depends on how much of the sample he spent
walking, so short samples are useless for comparing builds and the tick-count reduction is the
number worth trusting. Being busy ~90% of the time genuinely costs more than the scheduling saves:
"always moving" and "cheap" pull against each other, and the adaptive clock claws back most of it.

While paused, snoozed, or hidden behind a fullscreen app, the tick drops to 250ms outright.

### His lines have their own bubble

Everything with words over his head used to be `bubble.Toast`, a plain rectangle with no tail,
and nobody read it as *him* talking. Now it all comes out of his mouth: `main._say` (his own
lines) and `main._tell` (update progress, the calculator's answer, tips, **You're muted**) both go
to `speech_bubble.SpeechBubble` through `main._speak`. A message can carry a smaller second line
(`sub`, such as "Click to copy") and its own click action; a click on one of his own lines counts
as noticing him instead. The toast widget is still built but nothing shows it.

The bubble is drawn as horizontal runs of bubble pixels (`speech_bubble.pixel_rows`, pure, so the
shape can be checked without a screen) at his integer sprite scale: one bubble pixel is one of his.
Outline, fill and a row of shade, corners clipped in steps like his head, a tail aimed at the top of
his head rather than the top of his frame. Like his window, it installs a `QRegion` mask, so it is
click-through everywhere but the bubble itself, and it never activates. The text is an ordinary
anti-aliased font: pixel text at that size is a puzzle, and the bubble is only worth having if it is
read.

It knows nothing about behaviour, sound or the config — it emits `clicked`, `blip`, `typed` and
`finished`, and `main` decides what they mean: a click is noticing him, a blip is `Sounds.play`
(so the sound setting and volume govern it), and `typed` shuts his mouth (`Behavior.stop_talking`).
Each tick `main._sync_speech` moves it only when his rect actually changed, and takes it down if he
should no longer be talking — guard, fullscreen, snooze, ghost mode, hidden, or the ask bubble or
the wheel coming up over the same spot. One of his own lines also ends when he is picked up, falls
asleep or gets cross; a message you asked for stays and follows him. While a line types, the
tick ceiling drops to 40ms (`SPEECH_TICK_MS`): the blips are spaced on the sound clock, which only
moves on a tick, and at the 250ms idle rate most of them would be dropped as too soon.

### Maximized is not fullscreen

The auto-hide check rejects maximized windows via `IsZoomed` before comparing rectangles. This
matters more than it looks: Windows reports a maximized window's rect as its *work area inflated by
the frame border* — measured at 8px on every side, so a work area of `(0,0,2560,1392)` becomes
`(-8,-8,2568,1400)`. On any monitor whose work area equals its full rect (an auto-hiding taskbar,
or a display carrying no taskbar) a merely maximized window would satisfy the covering test, and the
mascot would vanish for as long as anything was maximized.

The check errs toward staying visible, because the costs are lopsided: a false positive hides him
during ordinary work, whereas a false negative just leaves him over a game, which the tray can fix.
Screen-covering overlays (the Windows input experience, the NVIDIA overlay) are excluded by class.

### The rest of the Win32 layer

Pure `ctypes` — no pywin32. Taskbar geometry via `SHAppBarMessage`, monitors via
`EnumDisplayMonitors`, DPI via `GetDpiForMonitor`, idle time via `GetLastInputInfo`, the login entry
via `winreg`. Every call is wrapped so a failure degrades to a documented fallback and logs at debug
level rather than taking the app down.

Geometry (taskbar edge, monitor, DPI, auto-hide state) is re-derived every 700ms, so resolution,
monitor and taskbar changes are picked up without a restart. A bottom taskbar gives its top edge as
the walk line; anything else falls back to the monitor's work area, which already accounts for a
secondary monitor's own taskbar and keeps him out from behind a side-docked one.

`WindowStaysOnTopHint` is not permanently honoured — other apps take the slot — so a 3-second timer
calls `SetWindowPos` to take it back.

The global hotkey is registered against the mascot's **own window** rather than the thread, so Qt
routes `WM_HOTKEY` to that one widget. A thread-level registration would need an application-wide
native event filter: a Python call for every Windows message the app pumps.

### Snow on your windows, without a full-screen window

The obvious way to draw snow on every window is one transparent window over each monitor. It is
also the expensive way: flushing a full-monitor layered window costs 4-9 ms, and a visible
full-screen layered window can cost a game its direct path to the display. So the piles
and balls are two kinds of window instead (`snow_overlay.py`; the model, `snow.py`, never touches Qt):

- **Strips**: one small window per visible pile, sized to the pile's full extent so a growing
  pile never resizes it. Each paints one pre-rendered picture of its pile and the balls lying on
  it, clipped to what the windows in front leave showing. A strip repaints only when its pile
  changes shape or a ball on it moves, and moves only when its window does: at rest, balls and
  all, it paints nothing.
- **A flight layer** per monitor, created only when snow is knocked into the air there, repainted
  at 30 FPS in small dirty boxes rather than whole, and destroyed about 2 seconds after the last
  lump lands. **Play in the snow** borrows one per monitor as its input surface for 30 seconds,
  painted with an invisible alpha-1 fill (a layered window only takes a click where it has
  painted, the same trick as the ruler), and destroys it when play ends, so it cannot go on
  taking clicks.

Every one of them is click-through from the moment it is created, excluded from screen capture,
and *not* topmost: a non-topmost tool window lands at the top of the ordinary windows, above the
one you are using and below everything always-on-top, so the snow is under Nib, his bubble and
the taskbar by construction and nothing of his ever needs re-raising.

**Pushing** has to follow the pointer, and redrawing a whole pile is too slow for that (3 ms for a
700 px pile, 10 ms for one as wide as a 2560 px screen). So a pile is drawn in fixed 64 px tiles,
each depending only on the snow near it, and a push redraws just the tiles it touched: about
1.5 ms, and pixel for pixel what a full redraw would give. A ball is a small cached picture whose
grain turns with it while its light stays at the top left. The pointer is only ever read, so
outside play mode the cursor cannot become a hand.

**The taskbar's snow** is a strip like the others, ending exactly at the taskbar's top edge. It has
to stay above maximised windows, or a desktop full of them would show no snow, and each one you
click comes up over it. So while that strip shows, Windows tells Nib when the front window changes
(`SetWinEventHook`, with nothing loaded into any other program) and the strip goes straight back
up, instead of a timer asking all day.

**The falling flakes** (`snow_flakes.py`, off by default) are the one full-monitor window that
stays. Drawing them with Qt took 45 % of a core over two monitors, so nothing is drawn: each flake
is a tiny picture with an animation handed to Windows once, through DirectComposition, and Windows
moves them. Nib's own process then does nothing for them, but Windows does: `dwm.exe` took 12-14 %
of a core more on `"light"` and 27 % on `"full"`, on two 143 Hz monitors, because it composes every
frame instead of resting. That is why they are off by default, and why the whole layer is
destroyed, not just hidden, whenever they should not fall.

What the snow sits on comes from one pass over the window stack (`list_window_stack`: rectangles
and class names, never titles), **twice a second** while anything is changing. At rest it backs
off to one full pass every 2 seconds, with a glance of a few microseconds at the front window and
the pointer in between that snaps it back the moment anything moves. The taskbars' rectangles are
read along with them. The pointer is only sampled at 60 Hz while it is near a pile, the animation
runs only while snow is in the air, being pushed or rolling, and every timer stops while the snow
is not showing.

What it costs, flakes off, in % of one core on two 2560x1440 monitors:

| | CPU |
| --- | --- |
| At rest | **0.18-0.35 %** a run |
| Pointer moving near the snow | about 4 % |
| A fast swipe, snow in the air | about 8 % |
| Pushing a ball | about 18 % (30 frames a second, 3.5 ms each, 9.5 ms at worst) |

The budget for snow at rest is 0.14 %, measured when it was first built, and this is over it. So
was the version before rolling snow when measured again on the same desktop (0.17-0.28 %); the
taskbar's snow adds about 0.014 points of its own.

---

## Project layout

```
the-nib/
  main.py               entry point, timers, wiring, tray/window/bubble glue
  behavior.py           state machine: wander, gait, antics, annoyance, sleep (Qt-free)
  world.py              clock, calendar, season and CPU load (Qt-free, no network or files)
  snow.py               the Christmas snow: piles, icicles, brushing, pushing, balls, snowmen (Qt-free)
  mood.py               how the day went - one number, kept across a restart (Qt-free)
  needs.py              energy, affection and boredom - leans on what he does, two moments (Qt-free)
  memory.py             what he remembers: counts, a 7-day window, tastes, memory.json (Qt-free)
  voice.py              whether he may say a line now - the gap, the daily cap - and which (Qt-free)
  phrases.py            shuffle bags and phrase-file loading, for the guard and for voice.py (Qt-free)
  animator.py           sprite slicing, skins, costume compositing, frame clock
  mascot_window.py      frameless translucent always-on-top window, drops, drags, the shadow
  bubble.py             the ask bubble, prompt history recall, and the failure toast
  speech_bubble.py      his own pixel speech bubble: pop-in, typewriter, follows him, voice blips
  billboard.py          the snippet billboard he holds up when you grab the clipboard
  focus_timer.py        the floating countdown/progress readout shown during a focus session
  snow_overlay.py       draws the snow: a strip per pile, a flight layer, play mode
  snow_flakes.py        the falling flakes, animated by Windows itself (no Qt)
  tray.py               tray icon and menu
  settings.py           the settings window, built from the config schema
  sound.py              plays the generated blips; silent about every possible failure
  win_integration.py    taskbar, monitors, DPI, fullscreen, idle, hotkeys, ghost mode, Run key
  launcher.py           builds the prefill link for whichever assistant you chose
  config.py             load/save/migrate config.json
  updater.py            Update and restart: git fast-forward or release zip, then the hand-over (Qt-free)
  version.py            the version a release build compares itself against
  assets/
    nib_sheet.png     the sprite sheet
    frames.json         state -> frames, durations, per-frame anchors
    costumes.png        costume sprites
    costumes.json       costume anchors and attach points
    guard_phrases.json  the screen guard's lines
    nib_phrases.json    the lines he says in his speech bubble now and then
    sounds/*.wav        generated by tools/gen_sounds.py; absent until you run it
    preview.png         zoomed contact sheet of every frame (review aid)
    banner.png          the costume showcase in the README
    gifs/               README demo GIFs, rendered from the sheet by gen_demo_gif.py
  tools/
    gen_sprites.py      renders the sheet, manifest and costumes from code
    gen_sounds.py       synthesises the sound effects from code
    validate_sheet.py   checks a sheet against the art contract
  nib.spec            PyInstaller build
  requirements.txt
  tests/
    run_all.py          runs every suite - this is the whole test command
    smoke_*.py          the correctness suites
    *_rate.py           slow behavioural rate measurements (--rates)
  docs/                 this documentation
  .github/workflows/    CI: sheet is in sync, art contract, suites, docs, build
```

`behavior.py`, `world.py`, `mood.py`, `needs.py`, `memory.py`, `voice.py` and `phrases.py` are
deliberately **free of Qt**, so the whole state machine can be reasoned about and tested
headlessly without a display. `mood.py`, `needs.py`, `memory.py` and `voice.py` also take an
injectable clock, so a week of moods can be simulated in a millisecond.

Your data lives in `%APPDATA%\NibMascot`: `config.json` (settings and the little state he writes
for himself) and, next to it, `memory.json` (the counts and learned tastes `memory.py` keeps;
see [Privacy](PRIVACY.md) for every key). Both are written atomically, from the same ten-second
flush, and only when something in them changed.

`behavior.py` never touches the audio layer either — it raises named *events* into a small queue
and something else decides whether that makes a noise. Things worth a line (a greeting, a
milestone) go into a second queue the same way; `main.py` drains it every tick and asks
`voice.py` whether, and what, he says.

### The state machine

`IDLE`, `WALK`, `INJURED`, `ANTIC`, `HOVER_WAVE`, `ASK`, `WORKING`, `ANGRY`, `SLEEP`, `WAKE`,
`HIDDEN`, `DRAG`, `PEEK`, `PET`.

Key transitions: `IDLE ⇄ WALK` on the wander beat and at the strip bounds; `IDLE/WALK → ANTIC` for a
weighted random antic; `→ HOVER_WAVE` when the cursor is close; `→ PET` when it comes to rest *on*
him, which the wave defers to; `→ ASK` on click; `ASK → WORKING` on send, and `WORKING → ANTIC` if
the prompt had a shape worth commenting on; pokes over the threshold → `ANGRY` → storm-off `WALK` →
`SLEEP` → `WAKE` → `IDLE`; worn out and away late at night, the away-sit `ANTIC` → `SLEEP` with
`_napping` set (the nap: no clock) → `WAKE` when you're back → the greeting `ANTIC`; fullscreen or
snooze → `HIDDEN`; mouse-down → `DRAG`, release → tumbling gravity fall → `INJURED` if it was a
real drop, else `IDLE`.

---

## Packaging

```bash
pip install pyinstaller
pyinstaller nib.spec
```

The result lands in `dist/Nib/Nib.exe`, windowed, with `assets/` bundled. If you enable
"Launch on Windows startup" from a frozen build, the registry entry points at the executable rather
than at `pythonw`.

Run `python tools/gen_sounds.py` **before** building if you want sound in the frozen app —
`nib.spec` bundles the whole `assets/sounds` directory, and a build made without it has no sounds
and fails completely silently, since the feature is off by default anyway.
