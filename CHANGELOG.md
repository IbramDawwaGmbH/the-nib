# Changelog

Every release, newest first. Versions follow [semantic versioning](CONTRIBUTING.md#releases).

## [1.3.0] - 2026-12-28

Christmas snow on your windows and your taskbar, to push, roll into balls and throw; a costume for
every day of the year; and a Nib who remembers you and talks in a speech bubble of his own.

**Download** `Nib-v1.3.0-windows-x64.zip` below, extract it over the old folder (or anywhere), and
run `Nib.exe`. On 1.1.0 or later, pick **Update and restart** on the wheel and he fetches it
himself. Running from source? Pick it there too, or `git pull`.

### Added

- **The screen guard can look like a switched-off display.** In its new dark look every monitor
  stays plain black with the pointer hidden (no fog, eyes, Nib, effects or sounds) while your work
  keeps running underneath. Touch the mouse or keyboard and it turns into the normal guard page
  with the PIN field showing; after about 30 s untouched with the field empty it goes black again.
  Everything that keeps the guard safe is unchanged. Start it with **Guard (dark screen)** in the
  tray, **Dark guard** on the wheel or **Ctrl+Alt+Shift+G** (`guard_dark_hotkey`), or make it the
  default with `guard_look` on Settings → Guard. See
  [The screen guard](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/USING-HIM.md#the-screen-guard).
- **A costume for every day of the year.** 366 of them, February the 29th included, and every
  one moves: he puts the date's on by himself, ahead of the season's, and wears the same one on
  that date every year. Yours still wins. **Costume → Calendar** in the tray has them all, a
  submenu per month; the wardrobe shows today's. A new setting, `daily_costumes` (World tab), turns
  it off. See [The costume of the day](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/ART.md#the-costume-of-the-day).
- **He has a name**, and you can change it: `name`, first on Settings → Personality. It is what
  the tray tooltip, his toasts and his lines call him, and a rename applies on Apply with no
  restart. Window titles still say Nib — that's the app.
- **You can see how he is.** Hover over the tray icon: when nothing more pressing is showing, the
  tooltip is his name and his mood in a word, then the bond's (below) — `Nib — fine, just met`,
  `Nib — in good spirits, just met` — and the mood word changes as soon as you pet him. A new
  **About him** tab in Settings puts the mood in a sentence.
- A fifth first-run tip: that you can rename him, and where to see how he's doing.
- **He remembers you.** He keeps count of the days you've shared and the pets, prompts and focus
  sessions along the way (and the throws and hard landings), plus the same counts day by day for
  the last week — counts, and later his tastes (below), but no app names, times or text — in a
  new `memory.json` next to `config.json`. **Settings → About him** shows it in plain words, and
  **Forget everything…** there deletes it. Two new settings on the Personality tab:
  `memory_enabled`, and `memory_routine_enabled` for the hourly tally of when you usually arrive.
  [Privacy](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/PRIVACY.md) lists every key in the file.
- **He acts on what he remembers.** A party — the task-finished celebration, hat and cheer — on
  the 7th, 30th, 100th and 365th day he has seen you, and on your third finished focus session of
  a day; each once, and a restart does not repeat it. After a heavy day his overnight
  good-morning ends with a coffee, and once he knows you well the greeting hop is followed by
  heart eyes. Two new hidden latches in `config.json`: `last_milestone_days` and
  `last_focus_streak_date`.
- **He says things, rarely.** One short line in his speech bubble (below) now and then — a greeting when you
  come back after ten minutes or more, a word on a milestone, a focus streak or a big week, a
  remark once a day on a heavy yesterday or an early or late start. At most 6 a day, 45 minutes
  apart, by default; never in the first minute, and never over the bubble, the wheel, a focus
  session, the guard, a fullscreen app or another toast. A new `chatter_level` setting on the
  Personality tab: `rare`, `normal` (14 a day, 20 minutes apart) or `off`. The lines are a local
  table, `assets/nib_phrases.json`; add your own in a `nib_phrases.json` next to `config.json`.
  Clicking a line counts as noticing him.
- **Energy, affection and boredom.** Three slow quantities that colour what he already does: a
  long day at the machine leaves him tired by the evening (more sitting, slower, heavier blinks),
  time away rests him, a lot of petting makes him fond (more heart eyes and sparkles), and a long
  stretch of nothing makes him bored (watch-checking, foot-tapping, a peek over the taskbar). Two
  new moments ride on them — a yawn when he is worn out in the evening, heart eyes when he is
  doted on and your pointer is near — each at most every 90 minutes, and he may say a line when
  tired, fond or bored. At the starting point nothing changes at all. **Settings → About him**
  names all three in words. A new `needs_enabled` setting on the Personality tab, and four hidden
  values in `config.json` (`need_energy`, `need_affection`, `need_boredom`, `needs_saved_at`).
  Forget everything resets them.
- **How you handle him matters.** Set him down gently — slowly, and from lower than the drop
  that hurts — and he sparkles as he lands, a little fonder of you for it (at most every 30
  seconds). Throw him while he's fond of you and he lands with the same sparkle, ready to go
  again. Hurt him five times in a week, more often than you've petted him, and he goes wary:
  fewer heart eyes and sparkles of his own accord until the week moves on or the pets catch up.
- **The bond shows.** How well he knows you, in one of five words — *just met*, *warming up*,
  *friends*, *close*, *inseparable* — now ends the tray tooltip: `Nib — fine, friends`. The
  better he knows you, the less he squirms when you pick him up (down to 40% of a stranger's
  wriggle) and the faster a pet forgives a poke (down to every 0.72 seconds from 1.2). With
  `memory_enabled` off both are exactly as before; a new mascot starts a few percent off it.
- **He naps.** Worn out late at night, with you gone ten minutes, he dozes off where he sat
  waiting — and when you come back he wakes and greets you as he would have anyway, maybe with a
  line about it. Sleep that isn't the sulk's: no clock, and no grumble when you click him awake.
  He has to be properly tired — under about 0.17 energy when you leave, since time away rests
  him — and never naps in a focus session or standing on a window. A new `nap_enabled` setting
  on the Personality tab.
- **Give him a treat.** **Give a treat** in the tray, or **Give him a treat** on the tool wheel,
  and a biscuit lands beside him: he picks it up, eats it (a new `eat` animation, four frames) and
  goes *nom, nom* if sound is on (a new `nom` sound). It lifts his mood a little less than a pet,
  rests him and makes him fonder, and counts in **About him**. Three a day count; after that he
  is full and sits down politely, and it neither lifts his mood nor counts — with
  `memory_enabled` off the count is still kept, until he is restarted. Not while he's in your
  hand, in the air, behind a fullscreen app or the guard, paused or cross: asleep after a sulk he
  grumbles at it as at a click, but a biscuit wakes him from a nap, and brings him back from
  **Hide for 10 minutes**.
- **He develops tastes.** Pet him, or click him open, within ten seconds of something he chose to
  do on his own — a hop, a dance, a look around — and he does it a little more often; ignore him
  until he gives up waiting, within five minutes of one, and he does it a little less. Only his own
  picks count, never a moment, a quirk, a treat or a reply to you; each counts once, and a click
  whose bubble you then close without sending counts for less. A lean, never a switch: 0.7× to
  1.4×, which at the ceiling takes hop from about 12% of his own picks to 15% (on a spring
  afternoon). Tastes fade back a little every day, by every calendar day since he last saw you — a
  liking at the ceiling, left alone, is still named about three months later. **About him** names
  the strongest in words (`Seems to like hopping and dancing.`, `Not keen on press-ups.`). Kept in
  `memory.json` as `taste`; Forget everything clears it, and with `memory_enabled` off nothing is
  learned or used.

- **Christmas snow on your windows**, from 1 December to 6 January. Soft, rounded piles grow on
  the top edges of your windows, curl over the corners and grow icicles; nothing falls across the
  screen unless you turn the flakes on (below). A new pile shows within seconds (6 px after about 30) and is full after about
  3 minutes of showing; its icicles start after about a minute and a half and are done by 3. A fast
  sideways swipe of the pointer through a pile knocks it off, an upward flick throws it in the
  air, and it lands on other piles, the taskbar or him. A window you move, maximise or close drops
  its pile (a resize drops only the cut-off end), and windows, menus and tooltips in front hide
  what is behind them. See [Christmas snow](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/USING-HIM.md#christmas-snow).
- **Push the snow and roll it into balls.** Move the pointer slowly along a pile, no button needed,
  and the snow heaps up ahead of it and rolls into a ball, which grows to about 56 px as it takes
  the pile in. Balls roll on when you let go, push each other, lie where they stop (up to six to a
  pile) and tip off the end of the window, to land on a pile below or burst. Crossing a pile on the
  way to a button never pushes it. The snow itself is calmer: matt, finely grained, with wide soft
  mounds and few sparkles.
- **Snow along the taskbar**, so a desktop of maximised windows has some too: a low drift, about
  12 px, on every monitor whose taskbar is at the bottom. It hides with a taskbar that hides itself
  and behind a fullscreen app.
- **Snowmen.** In play mode, set one ball gently on another. Nib waves at it; it melts after an hour,
  or loses its head to a snowball.
- **He joins in.** A ball rolled into his feet startles him, and he kicks it back. Two or three times
  an hour, standing on snow, he rolls a small one himself; those melt after 20 minutes unless you
  push them or build on them.
- **Falling flakes**, off by default: a new setting, `snow_flakes` (World tab: `"off"`, `"light"` or
  `"full"`). Windows moves them, so they cost Nib nothing, but they cost Windows 12-14 % of a
  processor core on `"light"` and 27 % on `"full"` (two 143 Hz monitors). Never on battery, over a
  fullscreen app, or while he is snoozed, paused, focusing, guarding or a ghost.
- **Play in the snow**, on his tool wheel while there is snow: for about 30 seconds your clicks go
  to the snow. Press on a pile to scoop a snowball, drag, and let go to throw it; hit him and he
  startles, then has a game of football. The pointer is a hand there, and a press on a ball rolls it
  or picks it up. A right-click, the time running out, or anything that
  hides or freezes the snow ends it, and the windows that took the clicks are destroyed with it.
- **He notices the snow.** Snow you knock or throw onto him makes him jump, and he wears the
  snowcap for a minute after (not over a costume you picked); brush snow off a window next to him
  and now and then he hops or dances in it, kicking a puff of snow up; dropped on a snowy window
  he stands in front of the pile, which stays whole, and shivers now and then. None of it while he
  is asleep, paused, in your hand, focusing or hidden, and no random number is drawn until there is
  snow on him, beside him or under his feet, so his other rates are unchanged.
- The snow keeps out of the way: it never takes a click outside play mode, sits under him, his
  bubble and his wheel, stays out of screenshots and screen shares, and goes away while he is
  snoozed, while a guard is up and behind a fullscreen app; focusing, pausing him or ghost mode
  freeze it. On battery the piles stay but stop growing, and knocked-off snow animates at 20
  frames a second instead of 30.
- A new setting, `snow` (World tab: `"christmas"`, `"winter"`, `"always"` or `"off"`), and
  **Snow: off for today** in the tray, which puts it away until midnight or a restart. The first
  snow brings a one-time toast saying so (a new hidden latch, `snow_hint_seen`).
- What the snow costs: it reads the desktop as window rectangles and class names, as for
  perching, never titles or contents. At rest it walks the window stack every 2 s, with a
  few-microsecond glance at the front window, the taskbars and the pointer in between that snaps it
  back to twice a second the moment anything moves. While a taskbar has snow, Windows also tells him
  that the front window changed, and nothing about it. At rest it takes 0.18-0.35 % of one core on
  two 2560x1440 monitors; pushing a ball takes about 18 % while you do it. Nothing animates unless
  snow is in the air, being pushed or rolling. New suites: `smoke_snow`, `smoke_snow_stack`,
  `smoke_snow_overlay`, `smoke_snow_nib`, `smoke_snow_play`, `smoke_snow_roll`,
  `smoke_snow_roll_overlay`, `smoke_snow_nib_roll` and `smoke_snow_ground`, and the rate measurement `snow_rate`.
- **His lines have a speech bubble of their own.** Drawn in his pixel art — hard edges, his dark
  outline, a light fill, stepped corners, at his own scale — with a tail pointing at his head. It
  pops in, the words type out letter by letter in a readable font, and it follows him as he walks,
  sliding over or flipping its tail to stay on screen. It stays up longer for a longer line, so
  there is time to read it. Clicking it still counts as noticing him; it never takes the focus,
  and it goes away for the guard, a fullscreen app, a snooze, ghost mode, a drag, and when he
  hides. See [He says things, rarely](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/USING-HIM.md#he-says-things-rarely).
- **His mouth moves while he talks**: a new `talk` animation (45 states, 181 frames), played over
  plain standing-about only, so it never cuts a walk, a nap, a pet or a tantrum short.
- **A soft voice.** With sound on, a quiet blip every few letters while a line types — not on
  spaces or punctuation, and a little higher or lower each time. Four new sounds, `blip` to
  `blip4`, made by `tools/gen_sounds.py`; re-run it to hear them. They follow the sound setting
  and the volume, so with sound off he talks silently. New suite: `smoke_speech`.

### Changed

- **Every message he shows is in his speech bubble now**, not a plain box: update progress,
  the calculator's answer, the tips, **You're muted** and the rest, with a smaller second line
  for what a click does. A message replaces a line of his that is still up; his lines are put
  away when the ask bubble or the wheel comes up over the same spot, and no new line starts while
  one is still up.

- The tray tooltip's focus, microphone and pinned-window lines start with his name instead of a
  fixed "Nib", and so does the focus-complete notification.
- The guard's phrase bag and phrase-file loader moved from `guard_scene.py` to a new Qt-free
  `phrases.py`, shared with his new lines. Nothing changes for a custom `guard_phrases.json`.

### Fixed

- **No snow on invisible windows.** Some programs keep a transparent, click-through window on
  screen (an overlay strip above the taskbar, say); Windows calls it visible, so a pile of snow
  sat on nothing. Click-through and fully transparent windows now carry no snow, and he cannot be
  dropped onto one either.

## [1.2.0] - 2026-11-04

His wardrobe, redone.

### Changed

- **Every costume is shaded now**, lit from the top left as he is, instead of flat colour, and a
  hat worn on his head puts a soft shadow on him, so it looks worn rather than pasted on. Done
  when the sheet is built, so it costs nothing while he runs.
- **22 costumes redrawn**: the top hat, cowboy, witch and wizard hats, the mortarboard, the
  eyepatch (one eye now, not his whole face), Groucho glasses, the monocle, the VR headset, the
  jetpack, backpack, tool belt, cape, wings, scarf, halo, antennae, bunny ears, flower crown,
  leaf and snow cap.
- **Seven new costume colours**: purple, pink, brown, charcoal, silver, flame orange and teal.

### Added

- **Ten costumes move**: the propeller spins, the jetpack's flame flickers, the wings flap, the
  cape and the scarf's tail sway, the halo bobs, the antennae wobble, a bunny ear twitches, the
  mortarboard's tassel swings and the VR headset blinks. They move with him — faster when he
  walks — and take nothing extra to draw.

## [1.1.1] - 2026-11-04

Two small fixes to Update and restart. On 1.1.0, pick **Update and restart** on the wheel and he
fetches this one himself.

### Fixed

- A screen guard started in the same instant a git checkout's update got the go-ahead could slip
  past the check that holds new guards back until the restart. The go-ahead is now decided on the
  same thread every guard starts on, so one or the other wins, never both.
- Quitting from the tray while a downloaded release waited for its restart (held up by a guard or a
  focus session) left the download in your temp folder. It is thrown away now, and any left behind
  by a Nib that crashed or was killed are cleared out the next time he starts.

## [1.1.0] - 2026-11-04

Nib can now update himself: pick **Update and restart** on the tool wheel.

**Download** `Nib-v1.1.0-windows-x64.zip` below, extract it over the old folder (or anywhere), and
run `Nib.exe`. Running from source? `git pull` once more; after that, the wheel does it for you.

### Added

- **Update and restart**, last in the tool wheel's App group, with its own icon. Running from a git
  checkout, it runs `git fetch origin` and fast-forwards the branch (never a merge, rebase, reset or
  stash; local changes or a diverged branch are left alone, with the reason), reinstalls
  `requirements.txt` if it changed, and restarts. Running the release build, it fetches the latest
  release from GitHub if it's newer, checks the zip's digest and contents, and a small helper swaps
  it in after Nib quits — all of it or none of it — and starts him again (the old version, put back
  whole, if the swap fails). Already up to date: he says so and stays put. Not while the screen
  guard is up or during a focus session; one that starts while it runs stops it before anything
  changes, or holds the restart until it's over. See
  [Using him](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/USING-HIM.md#update-and-restart).
- `version.py` holds the version the release build compares itself against, and a release is not
  built from a tag that doesn't match it.

### Changed

- **Nib makes one network request of its own now** — only when you pick Update and restart: to
  GitHub, and, from a git checkout whose update changed `requirements.txt`, to PyPI through pip.
  Nothing checks for updates by itself. [Privacy](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/PRIVACY.md)
  names it as the one exception.

## [1.0.2] - 2026-11-04

The screen guard's PIN field now always takes your typing after a blackout. (1.0.1 was tagged with
these same fixes, but its build stopped on a flaky test, so it has no download; 1.0.2 is that
release.)

**Download** `Nib-v1.0.2-windows-x64.zip` below, extract it over the old folder (or anywhere), and
run `Nib.exe`. Running from source? `git pull`.

### Fixed

- **Every guard has a PIN now, even where Windows Hello works.** Before, a PC with Hello never got a
  guard PIN, so after a blackout there was no field to type into. The next Ctrl+Alt+G asks you to
  set one once; Hello still works alongside it.
- **No key stays stuck down.** A click that swapped windows at the wrong moment could leave Ctrl,
  Shift or Win held for the whole system, so every PIN key arrived as a shortcut and typed nothing.
- **Opening Windows Hello yourself no longer blacks the screen out**, and a Hello prompt left over
  from an earlier guard can't keep the cursor out of the PIN field.
- **A Nib dialog that was open when the guard started** (Settings → Restore defaults, for one) no
  longer freezes every click and key on the guard.
- **Second monitors:** a click or keys on another screen now hand the keyboard to the PIN field.
- **A safety net:** after any click on the guard, Nib checks that the PIN field is visible, focused
  and receiving keys, takes the keyboard back if not, and notes it in `nib.log` (never your PIN).
- A guard rebuilt mid-countdown shows only the time that's left, not a fresh countdown.

## [1.0.0] - 2026-11-03

The first public release.

**Download** `Nib-v1.0.0-windows-x64.zip` below, extract it anywhere, and run `Nib.exe`. No Python
needed. Windows 10 or 11. The build isn't code-signed, so the first time Windows SmartScreen may
say it "protected your PC": choose **More info → Run anyway**. Prefer to run from source? See
[Getting started](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/GETTING-STARTED.md).

### What he does

- **Opens your assistant with the prompt already typed.** Click him, press **Ctrl+Alt+C** anywhere,
  or drop a file on him. Claude (desktop app), ChatGPT or Gemini opens with the prompt in the
  composer, never sent for you.
- **A game-style tool wheel** on right-click: flick toward a tool and let go, scroll for more. His
  eyes follow the tool you aim at, and nearly every pick gets its own little reaction.
- **A wardrobe** of 53 costumes on the wheel, as thumbnails with the ones you wore last first. He
  hops and changes at the top of the hop, then tells you what he thinks of it.
- **Answers sums and unit conversions himself**, inline, without sending them anywhere.
- **A pixel ruler**, **drop-to-OCR** (Shift-drop an image, read locally), and **the snippet
  billboard** (Ctrl+Alt+P pins your clipboard to a sign he holds).
- **The screen guard** (Ctrl+Alt+G): fog over every monitor, giant eyes, a PIN or Windows Hello to
  get back in, while your builds and agents keep running.
- **Focus sessions**, a **mic and camera indicator** with a "you're muted" nudge, and **drop him on
  a window** to pin it on top.
- **A personality**: he knows the time of day and the season, remembers how the day went, notices
  when a long job finishes, and sulks when you pester him.

### Privacy

No window titles, no keystrokes, no files read (one named exception: an image you Shift-drop for
OCR), and no network requests of his own. See
[Privacy](https://github.com/IbramDawwaGmbH/the-nib/blob/main/docs/PRIVACY.md).
