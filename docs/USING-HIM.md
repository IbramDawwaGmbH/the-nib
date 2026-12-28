# Using him

The launcher half: asking things, dropping things, and getting him out of the way.

[← back to the README](../README.md)

---

## What he does for you

| Action | Result |
| --- | --- |
| **Click him** | Opens the ask bubble above his head |
| **Ctrl+Alt+C** (anywhere) | Opens the bubble at your pointer — no hunting for him |
| **Ctrl+Alt+G** (anywhere) | [Guards the screen](#the-screen-guard): fog over every monitor until you unlock — background work keeps running |
| **Ctrl+Alt+P** (anywhere) | Puts the clipboard up on a sign he holds — grab more to add to it, click him to use it |
| Type + **Enter** | Launches Claude with the prompt prefilled |
| Type a sum or conversion + **Enter** | Answered inline with a toast next to him — nothing is sent |
| **↑ / ↓** in the bubble | Walks back through your recent prompts |
| **Shift+Enter** | Newline inside the prompt |
| **Esc** / click away | Dismisses the bubble (and counts as a poke) |
| **Double-click him** | Sends your `quick_prompt`, or repeats your last prompt |
| **Right-click him** | His [tool wheel](#the-tool-wheel) fans out around him — flick toward a tool and let go |
| **Shift+right-click him** | The full menu instead: ask, send-again, Chat/Cowork, hide for 10 minutes, then the whole [tray menu](#tray-menu) |
| **Drop a file on him** | Opens Claude asking about that file — no typing at all |
| **Shift+drop an image on him** | Reads its text locally and opens the bubble prefilled with it |
| **Drop selected text on him** | Opens the bubble with the text prefilled |
| **Come here** (tray) | He walks over to your pointer |
| **Give a treat** (tray or wheel) | He eats a biscuit — three a day count; see [Treats](#treats) |
| **Start focus** (tray) | He plants himself and holds the working pose for a set length, then celebrates |
| **Measure** (tray) | Drag anywhere on screen for a live px/in/cm readout — click it to copy |
| **Mute microphone** (tray) | Mutes or unmutes your default mic; bind `mic_toggle_hotkey` to do it from anywhere |
| **Rest your pointer on him** | He leans into it — see [Petting him](BEHAVIOUR.md#petting-him) |
| **Scroll the wheel over him** | He spins. No reason at all |
| **Swipe fast through the snow on a window** | Knocks it off (in December; see [Christmas snow](#christmas-snow)) |
| **Push slowly along the snow** | Rolls it up into a ball that grows as you push it, no button needed |
| **Drag him** | Pick him up; he scowls and squirms, then tumbles back down to the taskbar |
| **Drop him on a window** | He stands on it and rides along as you move or resize it — grab him again to end it |
| **Flick him** | He flies, bounces off the ends of the strip, and rolls to a stop |
| **Drop him from a height** | He lands on his head — upside down, bandaged, dazed, seeing stars — for a few seconds |

### The first time you run him

He gives you a short tour — five tips, one at a time, over about half a minute — covering the
things that are genuinely undiscoverable: the click, the double-click, dropping a file on him, and
the global shortcut, and last that he has a name you can change. It runs **once**, latched on
`intro_seen`.

That last one is the reason the tour exists at all. The hotkey opens the bubble at your pointer
without going anywhere near him, so nothing on screen ever suggests it is there — and it is the
fastest way to use the whole app. **Show tips** in the tray menu replays the tour whenever you like.

### How he's doing

**Hover over the tray icon.** When nothing more pressing is going on, the tooltip is just his name,
how he is, and how well you two know each other: `Nib — fine, just met`,
`Nib — in good spirits, friends`, `Nib — a bit flat, close`. Pet him and the first word changes
within a second. It is the same word his mood uses everywhere, and the second is
[the bond](BEHAVIOUR.md#the-bond), which only ever grows — words, never numbers. With
`memory_enabled` off there is no bond to speak of, and the tooltip stops after the mood. It steps
aside for the things that matter more right then — a focus countdown, a live microphone or
camera, a pinned window. While he is napping it says `Nib — napping`, though you will rarely
catch it: reaching for the tray is you coming back, and that wakes him.
**Settings → About him** puts the mood in a sentence, followed by a word
each for how rested, how loved and how bored he is — `Nib is fine — tired, loved, busy.` See
[How the day went](BEHAVIOUR.md#how-the-day-went) for what moves the mood, and
[Energy, affection and boredom](BEHAVIOUR.md#energy-affection-and-boredom) for the rest: a long
day leaves him tired by the evening, a lot of petting makes him fond, and nothing happening makes
him bored. They only lean on what he already does, and never nag; `needs_enabled` switches them
off.

**He naps.** Worn out and left alone late at night, he dozes off where he sat waiting for you,
and when you're back he wakes and greets you. It isn't the sulk: there's no clock on it, and
clicking him awake earns no grumble. See [the nap](BEHAVIOUR.md#the-nap); `nap_enabled` switches
it off.

**He has a name, and you can change it.** `name` (Settings → Personality, first on the tab) is
what the tray tooltip, his toasts and the lines he says call him. It applies as soon as you click
Apply — no restart. Window titles and error boxes still say Nib, because those are about the app.

### What he remembers

He keeps count of the time you spend together: the day you first ran him, how many days he has
seen you since, and how many pets, prompts, finished focus sessions and [treats](#treats) there
have been — and how often he has been thrown, or landed hard. The same counts are kept day by day
for the last week, along with how many minutes you were at the machine and how many it was busy —
enough for him to know that yesterday was a long one. If `memory_routine_enabled` is on he also
keeps a tally of which hour you first turn up each day, so he can learn that you are usually in
around eight.
Working past midnight is not an arrival: a day that begins while you are already there is tallied
the first time you come back to it. That is all of it besides his tastes (below): **counts, never app names, times or text**. [Privacy](PRIVACY.md) lists every key in the file.

**He acts on it, quietly.** A party on the 7th, 30th, 100th and 365th day he has seen you and on
your third finished focus session of a day, a coffee at the end of his good-morning after a heavy
day, and heart eyes after the hop once he knows you well — and the better he knows you, the less
he squirms when you pick him up and the faster a pet forgives a poke. See
[The bond](BEHAVIOUR.md#the-bond),
[Moments](BEHAVIOUR.md#moments--things-he-does-once) and
[How he reacts to you](BEHAVIOUR.md#how-he-reacts-to-you).

**Settings → About him** shows it in plain words — `Nib has known you 23 days (since 4 Nov
2026).`, `412 pets · 87 prompts · 12 focus sessions`, `Usually sees you around 08:00.` — under the
line about how he is right now.

**He picks up what you like.** Pet him, or click him open, within ten seconds of something he
chose to do on his own — a hop, a dance, a look around — and he does that a little more often
from then on; ignore him until he gives up waiting, five minutes or less after one, and he does
it a little less.
Only his own picks count, never a reaction to the clock or to you, and each one counts once. Once
a liking is strong enough, **About him** says so in words — `Seems to like hopping and dancing.`,
`Not keen on press-ups.` — and nothing at all until then. Tastes fade by themselves, slowly, day
by day. See [He develops tastes](BEHAVIOUR.md#he-develops-tastes) for the numbers.

**To clear it**, press **Forget everything…** on that tab and confirm. It deletes `memory.json`
and lets his mood start fresh, as if you had just met; today then counts as your first day, the
day milestones are there to be had again, and his tastes are gone with the rest.
Your settings, his costume and your prompt history are not touched — those have their own
controls. **To stop it**, switch off `memory_enabled` (Settings → Personality): nothing more is
counted or learned, a taste already learned stops leaning anything, and no file is written.
Switching it off does not delete what is already there; Forget does that.

### Treats

**Give a treat** in the tray, or **Give him a treat** on the [tool wheel](#the-tool-wheel), and a
biscuit lands beside him: he spots it, holds it up to his mouth, takes a bite, and is pleased with
himself. It is the second kindness he has, after [petting](BEHAVIOUR.md#petting-him) — it lifts
his mood a little less than a pet does (see [How the day went](BEHAVIOUR.md#how-the-day-went)),
leaves him a little more rested and fonder of you, and is counted in **About him**. With sound on
it goes *nom, nom*, and now and then he has [something to say](#he-says-things-rarely) about it.

**Three a day count.** Offer a fourth and he is full: he sits down, politely, and it does nothing
for his mood and is not counted. The count starts again the next day; with `memory_enabled` off it
is still kept, but only until he is restarted. He never eats one on his own, and Do something
never hands him one. He won't take one while he is in your hand, in the air, behind a fullscreen
app or the guard, paused or cross — asleep after a sulk he grumbles at it exactly as he would at a
click. If he is only [napping](BEHAVIOUR.md#the-nap), the biscuit wakes him, with no grumble, and
he eats it; during **Hide for 10 minutes** it brings him back for it.

### He says things, rarely

Now and then he says one short line in his speech bubble above his head — `Morning. I kept the desk
warm.` when you come in, `Oh, you're back.` after a break of ten minutes or more, `30 days
together. That's something.` on a milestone, `Big week. You asked a lot of me.` on a Friday
after one, a word when he is tired in the evening, feeling fond, or bored, or over a
[treat](#treats). Woken from a [nap](BEHAVIOUR.md#the-nap), he may insist he was only resting
his eyes. After a heavy day he may mention it once the next morning, and once he has learned when
you usually arrive he may notice that you're in early, or late — once a day each, and never as a
question or a telling-off. Click the line to make it go away; he likes that.

**His lines have a bubble of their own.** It is drawn in his pixel art — hard edges, his dark
outline, a light fill, blocky corners, at his own size so its pixels match his — with a tail
pointing down at his head. It pops in over a few quick steps, the words type out letter by letter
in an ordinary readable font, and his mouth moves while they do. If he walks off mid-sentence the
bubble goes with him, and near the edge or the top of the screen it slides over or flips its tail
to stay in view. It stays up for a few seconds, longer for a longer line so there is time to read
it, then pops away. Pick him up, open the ask bubble or the wheel, or let a toast go up, and the
line is put away at once; it never takes the focus from what you are typing in.

With [sound](#sound) on, a line comes with a soft, quiet murmur of blips — one every few letters,
none on spaces or punctuation, each a little higher or lower than the last. They follow the sound
setting and the volume like every other sound, so with sound off he talks silently.

Everything else he shows you comes out of the same bubble — an update's progress, the
calculator's answer, the first-run tips, **You're muted** — with a smaller second line when there
is something to click ("Click to copy", "Click to unmute").

**How often** is `chatter_level` (Settings → Personality):

| Level | Most in a day | At least this far apart |
| --- | --- | --- |
| `rare` (the default) | 6 | 45 minutes |
| `normal` | 14 | 20 minutes |
| `off` | none | — |

A greeting when you come back may skip the gap — it's owed when you walk in — but it still
counts toward the day's total. Nothing is said in the first minute after he starts, and never
when it would be in the way: not over the screen guard or a fullscreen app, not during a focus
session, not while the ask bubble or the tool wheel is open, not in ghost mode, not while he is
asleep, cross, held or hidden, and never on top of a toast or another of his lines that is already up. A line he could
not say then is simply not said. The count lives only in memory, so a restart starts the day's
count again — after that quiet first minute.

Measured over simulated ten-hour days (`tests/chatter_rate.py`): an ordinary day with a few
breaks gets about **4** lines at `rare` (never more than 6); a day built to make him talk — back
from a break every half hour, every remark due — gets exactly the cap, **6** at `rare` and
**14** at `normal`, and **0** at `off`.

**The lines are a table, not a model.** They come from `assets/nib_phrases.json`, picked at
random without repeats. To add your own, put a `nib_phrases.json` next to `config.json`, in the
same shape — one list per category, `{name}` for his name, `{days}` for the days he has seen
you, `{pets}` for the pets so far:

```json
{"greeting_short": ["Back! I counted the pixels while you were gone."]}
```

Yours are added to the built-in ones, never replace them, and a file with a mistake in it is
skipped rather than stopping him. The categories are `greeting_short`, `greeting_overnight`,
`heavy_yesterday`, `early_today`, `late_today`, `milestone_days`, `focus_streak`, `big_week`,
`tired`, `fond`, `bored`, `nap_wake`, `treat`, `treat_full`, and one for a thing still to come
(`milestone_pets`). Restart him to pick up a change to the file.

### The ask bubble

![Clicking Nib opens a prompt bubble above him with a typed prompt and "Enter to send"](../assets/media/images/features/01-ask.png)

![Ctrl+Alt+C opens the same prompt bubble at the pointer over a code editor, while Nib stands at the far end of the taskbar](../assets/media/images/features/02-hotkey.png)

A **Chat / Cowork** toggle, a text field that grows to four lines and then scrolls, and a
**Paste clipboard** chip that appears only when your clipboard actually has text. Your last mode
choice is remembered. An empty send does nothing and keeps the bubble open.

The mode picker shows whatever the selected assistant offers — Claude has Chat and Cowork, the
others have one mode and so get no picker at all. See [Providers](PROVIDERS.md).

The prompt is **prefilled, not sent** — you review it and press send inside the assistant. That is
expected behaviour for every provider, not a limitation of one. Prompts are capped at the selected
provider's own limit: 14,000 characters for Claude, 6,000 for the ones that travel as browser
URLs.

### The tool wheel

![Nib's tool wheel fanned out above him with "Measure the screen" highlighted](../assets/media/images/features/10-tool-wheel.png)

Right-click him and his tools fan out in an arc around him, the way a game character's weapon wheel
does: **Ask**, **Send again**, **Measure**, **Read text from an image**, **Focus**, **Pin the
clipboard**, **Mute microphone**, and **More…**.

Two ways to use it:

- **Hold and flick.** Press the right button on him, move toward a tool, let go. Aiming is by
  *direction*, not by landing on the icon, so a flick is enough. Let go back over him to cancel.
- **Click, then click.** A quick right-click leaves the wheel open; click a tool to pick it.
  Clicking anywhere else, **Esc**, or right-clicking again puts it away.

**He watches you choose.** While the wheel is open his eyes follow whichever tool you're aiming at,
by mouse or arrow keys, and he still blinks in between. Putting it away without choosing — **Esc**,
a click elsewhere, letting go back over him — gets a head scratch, and it's still not a poke.

The keyboard works too: **1**–**8** pick a tool by position, and the arrow keys plus **Enter** walk
round it.

**Scroll for more.** The arc shows eight tools at a time, and there are more on the ring than
that. Each notch of the mouse wheel steps it round by exactly one tool — the tools slide along
their slots, one leaving at one end as the next arrives at the other — and it wraps, so there's
no end to scroll back from. Scroll down (or right) for the next tools, up (or left) to go back;
**PageDown**/**PageUp** or **]**/**[** do the same from the keyboard. A trackpad's small deltas
add up to a notch before it steps, so one swipe is one step. Little arrowheads beyond the ends of
the arc mean there's more round the ring, and with nothing pointed at, the label says which part
you're in.

Scrolling turns the ring under the pointer rather than moving the pointer, so whatever slot you're
aiming at simply becomes the next tool along — and it works mid-gesture: hold the right button,
scroll to the tool, flick, let go. **1**–**8** always mean the eight tools showing right now.

The ring, in order:

| Group | Tools |
| --- | --- |
| **Tools** | Ask · Send again · Measure · Read text from an image · Focus · Pin the clipboard · Mute microphone · More… |
| **Him** | Do something · Give him a treat · Surprise costume · Wardrobe… · Hide for 10 minutes · Guard the screen · Wander on/off · Pause/Resume · Ghost mode |
| **App** | Switch Chat/Cowork · Settings · Show tips · Send him home · Update and restart |

While there is snow, **Play in the snow** joins the Him group; see
[Play in the snow](#play-in-the-snow).

It always opens at the start, with every tool from the first group on the arc. That's deliberate:
the hold-and-flick is muscle memory, and muscle memory needs the same tool in the same direction
every time — a wheel that reopened wherever you left it would put Ask somewhere new each time.

Ghost mode can only be switched **on** from here: once it's on he's click-through, so nobody can
be right-clicking him — switch it off from the tray, which the wheel's label says. **Quit** is
deliberately not on the ring, because one stray flick should never close the app; it's in
**More…** and the tray.

Each tool is labelled with what it will do *right now* — **Stop focus** during a session, with a
ring round it; **Unmute microphone** while muted, with the same red or amber ring as the tray dot.
Tools that can't do anything are left off rather than greyed out: **Send again** only appears once
you've sent something, and the mic only when you have one. A wheel is aimed by direction, and a
direction that does nothing is worse than a shorter arc.

**Nearly every pick gets a reaction.** The tools that give him nothing to do get a short beat of
their own:

| Tool | His beat |
| --- | --- |
| Wander on/off | a hop |
| Ghost mode | a wink |
| Measure · Send him home | a look around |
| Mute/Unmute microphone | a foot tap |
| Switch Chat/Cowork | a sparkle |
| Settings | a bit of typing |
| Show tips | a wave |
| Resume | a stretch |

Pausing gets nothing, because it freezes him on the spot, and neither does **Stop focus**: a session
you end early earns nothing, by design. Ask, Send again, Read, starting a focus session, Pin the
clipboard, Do something, a treat and Surprise costume already have reactions of their own — though
a Read whose file picker you cancel leaves him as he was, and so does a treat he won't take; Hide
and Guard take him off screen, Update and restart says how it went, and More… and Wardrobe… open
something else. Right-click him while he's asleep and the wheel still
opens — nothing on it needs him awake — but he grumbles the way a click would, and won't react to
picks until he's up. If he is only [napping](BEHAVIOUR.md#the-nap), the right-click wakes him
instead, with no grumble. Standing on a window he isn't held by the wheel, so he doesn't watch it or
react to picks there either.

**He lives on the taskbar, so the wheel opens toward the middle of the screen** — straight up with
him mid-taskbar, tilted inward at either end, downward on a top taskbar — and in a corner it widens
into a broader arc rather than pushing tools off the edge or crowding them together.

**More…** opens the full menu — costumes, colour, personality, settings, quit, and the extras that
only live there, like the Chat/Cowork picker and **Hide for 10 minutes** — so nothing is out of
reach. **Shift+right-click** goes straight to that menu, and `tool_wheel_enabled` set to `false`
makes it the right-click again, exactly as before.

### The wardrobe

**Wardrobe…** in the wheel's Him group opens the wheel again, with his costumes on it instead of
tools — each one as its own picture, cropped from the costume sheet. The ones you put on him last
come first, then **Take it off** while he's wearing something, then the rest by category: hats,
head pieces, eyewear, neckwear, body, and things on his back. The one he's wearing has a ring
round it.

It works like the wheel: scroll, flick or click, **1**–**8** for the ones showing, **Esc** or a
click elsewhere to put it away. With nothing pointed at, the label says roughly where on the ring
you are. He holds still and watches while it's open.

Pick one and he does a [quick-change](ART.md#costumes-and-colours): he crouches, hops, the outfit
swaps at the top of the hop, and he lands and gives his opinion. Your choice is saved straight
away, so it sticks even if something interrupts him.

### The calculator

![Typing 12 * 7 shows "= 84" and "Enter to calculate"; after Enter, a toast beside Nib shows "= 84, Click to copy"](../assets/media/images/features/06-calculator.png)

!["200 ml flour to grams" answered as "= 105.669 grams of flour", and "12 / 0" answered with "Can't divide by zero"](../assets/media/images/features/07-conversions.png)

Type an arithmetic expression — `12 * 7`, `(1+2)*3`, `sqrt(16)`, `2 * pi` — or a unit conversion —
`3 miles in km`, `98.6 f to c`, `10 kg to lb`, `200 ml flour to grams` — into the bubble instead of
a question, and he answers it himself.

**You see it before you press anything.** The moment what you've typed is a recognised calculation,
a small answer line appears under the box in his accent colour, and the hint text switches from
"Enter to send" to "Enter to calculate" — a live preview, purely visual, and nothing is sent while
you type. Press **Enter** on it and the bubble closes the way it always does, but nothing launches:
instead his speech bubble shows the answer. Click it and just the number is copied
to the clipboard. He also plays a short "counting" animation — borrowed as-is from the reaction he
already has to Calculator itself having focus — so answering a sum cost no new art.

Get one wrong on purpose and he still tells you, rather than asking your assistant about it:
`12 / 0`, `sqrt(-1)`, or `3 miles in kg` come back with a plain-English reason ("Can't divide by
zero", "Can't convert length to weight") inline in the bubble. There's no counting animation for
these and no copy chip — nothing about a wrong answer is worth celebrating or keeping. Anything
that only resembles a calculation — "why is the sky blue", "call John in 5 min", a bare "42" on its
own — is left completely alone and goes to your assistant exactly as before; the conversion grammar
only engages when both sides of it name a real, known unit.

It covers twelve dimensions — length, mass, volume, time, speed, digital storage (decimal `kb`/
`mb`/`gb`/`tb` and binary `kib`/`mib`/`gib`/`tib` are kept genuinely separate, not treated as the
same thing), area, pressure, energy, power, angle, and temperature — with every ratio bundled
directly in the code.

**Volume and mass convert too, but only when you say what's being measured.** `200 ml` of flour and
`200 ml` of honey are not the same weight, so `200 ml flour to grams` or `1 cup sugar in g` works —
a small kitchen density table covers water, milk, honey, oils, flour, both sugars, butter, cocoa
powder, rice and salt — while a bare `200 ml to grams` with nothing named stays quiet and goes to
the assistant, the same as an unrecognised unit does. Guessing water for everything would get most
of that table wrong.

Currency conversion is left out on purpose, for the same reason: "3 dollars in euros" is sent like
any other prompt. Every other conversion here is a fixed, physical-constant ratio, true forever and
safe to bundle; an exchange rate isn't — it's either a live network call, and Nib makes none of its
own (bar fetching its own update when you ask), or a bundled table that goes stale. It may become its own, clearly opt-in feature later; it
isn't promised.

Nothing about a calculation counts as a prompt: it doesn't join your prompt history, doesn't
become `last_prompt`, doesn't move his mood, and doesn't clear pokes or count as one — though it
does still reset the being-ignored clock, the same as everything else you do with him. And nothing
about it is ever logged, at any level — see [Privacy](PRIVACY.md#privacy). Set `calculator_enabled`
to `false` to turn off both the preview and the interception; with it off, a sum you type is just
sent as text, the same as before this existed.

### The pixel ruler

![A ruler line across a window with the locked reading "184 px · 1.92 in · 4.87 cm"](../assets/media/images/features/08-ruler.png)

Pick **Measure** from his tool wheel, or from the tray icon's menu. A full-screen overlay appears over
whichever monitor your cursor was on; drag anywhere and a line follows you with a live reading in
pixels, inches and centimetres, converted using that monitor's own reported DPI. Release to lock
the reading in place.

**It never takes keyboard focus**, so whatever you're measuring — a dropdown, a tooltip, a panel
you opened just to check its size — stays exactly as it was underneath the overlay. The tradeoff is
that Escape and Enter don't do anything here, since a window that never takes focus never receives
key events either. Everything is mouse-only instead: once a reading is frozen, **any plain click**
— not specifically on the reading itself, anywhere on screen — copies it to the clipboard and
closes; **right-click**, at any point, mid-drag or already frozen, closes without copying anything.
Only a click-and-**drag** from a frozen reading starts measuring again in its place; measuring
several things in a row still doesn't need the menu reopened each time.

It doesn't dim the screen the way a screenshot tool does. The whole point is measuring something
you can already see; darkening it first would work against that.

### Your mic and camera

![During a call with the mic muted, Nib waves in earmuffs beside a "You're muted, Click to unmute" toast; the tray icon has an amber dot](../assets/media/images/features/13-mic-muted.png)

A dot on his tray icon whenever something is listening or watching: **red** while you are being
heard or seen, **amber** for the one state worth its own colour — the microphone is live, and
muted. The tray tooltip spells out which it is, and the dot sits in the opposite corner from the
pinned-window marker so both can be true at once and still read.

**Talk into a muted microphone** for `talking_while_muted_after_s` (2 seconds by default) and he
waves, wearing earmuffs, with a **You're muted** toast beside him — click it to unmute. He then
holds his tongue for a minute, because a mascot that says it every few seconds through a meeting
you muted deliberately is one you turn off within the hour. The delay exists because a microphone
goes live a moment before you actually start speaking, so a tell with no dwell would fire every
time anything so much as touched it.

The message goes up whether or not he is in a state to perform the wave — asleep, in your hand, or
hidden, the message is the point and he is the decoration.

**Mute and unmute** from the tray entry, from his speech bubble, or from `mic_toggle_hotkey`, which is
empty by default so it cannot collide with the push-to-talk or mute key your call app has already
claimed. It changes nothing else about your audio: not the level, not the device, not which app is
using it.

**The camera has no toggle, and that is Windows rather than a decision here.** There is no global
camera mute to call: per-app consent does nothing to an app that is already running, and disabling
the device outright needs admin rights and breaks the camera for every other app. So the camera
gets an honest in-use light and nothing more, and a test asserts the code offers no way to pretend
otherwise.

Nothing here records anything — see [Privacy](PRIVACY.md#privacy). It reads whether the mic is
muted and whether anything is using either device; no audio, no video, and not even which app
(the consent store names them, and that name is used only to answer "any of them?" before being
discarded). `mic_indicator_enabled` and `camera_indicator_enabled` turn either half off; with both
off nothing is read at all.

### The snippet billboard

![Nib braced, holding up a sign with three clipboard snippets](../assets/media/images/features/09-billboard.png)

**Ctrl+Alt+P** grabs whatever is on the clipboard right now and puts it up on a small sign he
stands and holds — readable on your taskbar for as long as you want it there. He braces to hold
it — legs planted, teeth gritted, the same animation as bracing under a window — rather than idling
beside it, and stays that way for as long as it's up, so it reads as an effort rather than a prop
he could wander off and leave behind.

Grab again later and it doesn't replace what's up there — it adds another line underneath, so you
can build up a short running list of things as you go. Whenever you next click him (or press
Ctrl+Alt+C), the bubble opens with everything on the sign already in it, and the sign comes down.

Nothing here ever touches the disk — quitting takes the sign down, the same as closing an app tab.
This is a different thing from the **Paste clipboard** chip above, which pastes into a bubble
that's already open; the billboard is for collecting things *before* you're ready to ask about
them. `""` for `pocket_hotkey` turns it off.

If the clipboard has no text, a toast says so and he has a look round for it. Nothing goes up.

**↑ walks back through what you've asked before**, the way a shell does — the last
`prompt_history_max` prompts, 20 by default, newest first. ↓ comes forward again, and stepping
past the newest puts back whatever you had half-typed before you started browsing, so it is safe
to go looking.

The binding is deliberately **conditional**: ↑ only recalls when the caret is already on the first
line, and ↓ only when it is on the last. Otherwise the arrows move the caret as usual. Stealing
them unconditionally would make the box unusable for editing exactly the long prompts most worth
recalling. Any ordinary keystroke abandons the browse, so the next ↑ starts from the newest again.

Re-sending something moves it to the front rather than storing it twice. Set `prompt_history_max`
to `0` to switch the whole thing off and clear what is already stored, or use **Clear prompt
history** in the settings window. It lives in the same local `config.json` as everything else —
see [Privacy](PRIVACY.md#privacy).

### The focus timer

![Nib in headphones under a 25:00 countdown, then under 0:47 with the bar turned red](../assets/media/images/features/11-focus.png)

**Start focus** in the tray menu (or **Stop focus** once it is running) begins a Pomodoro-style
session, `focus_duration_min` long — 25 by default. He plants his feet, puts on a pair of
headphones — regardless of whatever costume you had picked, so the look means the same thing every
time — and holds the working pose, the same braced stance the snippet billboard uses. Every so
often that gives way to a burst of press-ups instead, existing art rather than a new animation, so
a 25-minute hold reads as sustained effort rather than one frame left running for the duration.

A small floating readout appears above him for as long as the session runs: a countdown and a thin
progress bar that turns from the usual accent colour to red in the last minute. That is on top of,
not instead of, the tray tooltip — the readout is for glancing at the desktop, the tooltip is for
when the tray is already where your eyes are.

He steps out of the pose to react to a poke, a costume change, or petting, same as anywhere else —
but the very next decision snaps him straight back into it, headphones and all, so the hold reads
as sustained rather than a one-off animation. Nothing else is blocked: click him, drop a file, keep
working around him exactly as normal.

Going idle at your `away_after_s` threshold pauses the countdown rather than burning it down while
you are not at the keyboard — a session left running over a coffee break holds where it left off.
Being made angry (four pokes in fifteen seconds by default) or called over with **Come here**
cancels it outright instead: both relocate or interrupt him in ways the hold cannot survive
honestly, so it ends there rather than pretending it is still running - and the readout comes down
the moment it does, whichever way it ended. Neither pays out the completion reward below — only
reaching zero on its own does.

Finishing a session on its own nudges his mood, plays its own completion chime if `sound_enabled`
— calmer than the CPU-driven cheer, deliberately, so the two never sound like the same event twice
— and, if he happens to be in a normal, awake state at that exact moment, plays the same
celebration as a finished task (see
[Behaviour](BEHAVIOUR.md#moments--things-he-does-once)). Nothing here touches the disk beyond the
one setting; there is no history of past sessions.

### Pinning him to a window

![Nib standing on the title bar of a pinned window, with the pinned marker on the tray icon](../assets/media/images/features/14-perch.png)

Set him down gently on any real window — a browser, an editor, a chat — and instead of tumbling
back down he stands on it, planted right on its top edge, and follows it if you move it, resize it,
or drag it to another spot, keeping the same relative place along its width rather than sliding
back to its centre every time. **A real flick still flies through the window like anywhere else** —
the same release speed that decides whether a throw arcs across the taskbar decides here whether he
sticks or sails past, so tossing him across the screen never surprises you by grabbing whatever
happens to be underneath.

Landing on it is not the same moment as pinning it. He has to stand there undisturbed for a few
seconds before the window actually gets pinned on top of everything else — long enough that it
reads as a deliberate perch rather than a drop that happened to land on a window in passing. Once
it does pin, the **tray icon picks up a small marker** and its tooltip says so, because a pinned
window can end up fullscreen and cover him completely — the tray is the one place left that still
shows it.

**This is the one deliberate exception to
[never touching your windows](BEHAVIOUR.md#he-never-moves-your-windows-with-one-named-exception).**
Finding the window under the drop point, and following it afterward, are both still read-only — the
same trick the overhead-window gag already uses. Pinning it is a single `SetWindowPos` call, scoped
as narrowly as Windows allows: it never
moves the window, never resizes it, never steals its focus, and it is the *only* place anything
like it exists anywhere in the codebase outside that one function — a test checks that directly
rather than trusting the docstring.

To take him down, grab him again — the same drag that put him there — and the pin comes off the
window immediately (or, if you grab him back before the dwell finished, nothing was ever pinned in
the first place). That is deliberately the only way off: there is no click, no hotkey, no menu
entry, because the gesture that puts him somewhere should be the same one that takes him back. If
the window closes, or gets minimized, while he's on it, he steps back down on his own rather than
being left standing on nothing - and there's nothing left to unpin at that point, since a closed
window doesn't keep any flags of its own.

A few things that also end it and unpin the window, because each one moves *him* some other way:
getting him properly cross, being called over with **Come here**, or quitting Nib outright while he
is still perched. None of these leave the window stuck on top with nothing left tracking it.

**One honest limit:** all of that cleanup runs from inside Nib. If the process is force-killed
rather than quit normally - Task Manager, a crash, `taskkill /F` - the pin does not get a chance to
come off, and the window stays on top until something else changes it (opening Nib again and
repeating the drag-off gesture works, since a fresh perch's own unpin logic doesn't care how the
last one ended). An ordinary quit, or ending the perch yourself, always cleans up first.

### He reacts to what you asked

If the app doesn't open there's no "on it": he does a double-take and his speech bubble offers the
download page. When the launch goes through, and once the "on it" animation finishes, he has a
brief opinion about the *shape* of what you sent:

| What you asked | What he does |
| --- | --- |
| "thanks", "cheers", "appreciate it" | Heart eyes |
| Code — a fence, `def `, `import `, `SELECT ` | Types along with you |
| "fix", "bug", "error", "crash", "failing" | Braces himself and heaves |
| "email", "reply", "draft" | Sorts the post |
| "why", "how does", "explain" | Looks around, thinking |
| Anything over 420 characters | A double-take |

He already has the text — **you typed it into his own bubble** — so this costs nothing in privacy
and nothing in new art. It is a keyword table over animations that already exist. The text is
matched and discarded: it is never stored beyond the history above, and it is **never logged**, at
any level including `DEBUG`. Set `prompt_reactions` to `false` to switch it off.

### Dropping things on him

![A file dragged onto Nib; the assistant opens with "Take a look at this file and tell me what's in it" and the file path](../assets/media/images/features/04-drop-file.png)

Dropping is the fastest way to use him.

- **Files** go straight through: "look at this file" is unambiguous, so there is nothing to ask.
  Paths are converted to native backslashes, since they end up inside a prompt.
- **Text** only prefills the bubble. He has the content but not the instruction, and guessing what
  you wanted done with it would be worse than asking.
- **Images, with Shift held**, read their text instead of being discussed as a file - see
  [Drop-to-OCR](#drop-to-ocr) below.

### Drop-to-OCR

![Shift-dropping a screenshot on Nib opens the bubble prefilled with the text read from the image](../assets/media/images/features/05-ocr.png)

Hold **Shift** and drop a screenshot or a photo of text on him, instead of an ordinary drop, and
he reads the text out of it - locally, with Windows' own on-device OCR engine - and opens the
bubble prefilled with what he found, the same as dropping plain text does.

The modifier exists because an ordinary drop already means something: it opens your assistant to
discuss the file. Reading its text instead has to be something you ask for, not something that
silently takes over the moment a dropped file happens to be an image. Drop one without Shift and
none of this is involved - it's discussed as a file, exactly as before.

Nothing is sent anywhere to do the reading; `Windows.Media.Ocr` runs entirely on the device, the
same guarantee the calculator and the pixel ruler both make. If that engine is ever unavailable or
fails, a copy of Tesseract bundled inside Nib itself takes over automatically - still fully local,
nothing to install or download. He plays his "look_around" animation on a successful read, either
way - the same one used elsewhere for a *why*/*how*/*explain*-shaped prompt, not new art. An image
with no readable text in it, or both engines being unavailable, gets a plain message and no
animation. Nothing about a read is ever logged - see [Privacy](PRIVACY.md#privacy).

### Picking him up, throwing him, and dropping him

![Nib tumbling through the air after a flick, then hiccuping after a hard landing](../assets/media/images/features/18-throw.png)

Drag him anywhere: he scowls and squirms in your grip. Let go and he **tumbles end over end** all
the way down, eyes wide. Drop him from higher than about 60px and he lands **on his head** — upside
down with his legs in the air, a bandage round his head, crossed eyes and stars going round — for
`injury_duration_s` (3s by default), then rights himself and carries on.

**Flick him and he flies.** The drag's velocity is carried into the fall, so he arcs across the
taskbar, **bounces off the ends** of the strip, and **rolls to a stop** along the ground. Measured
on a real throw: 1,360px of travel in 464ms.

Three details that make it feel right rather than random:

- **Drag him, hold still, let go, and he drops on the spot.** The launch velocity is averaged over
  the last ~140ms rather than taken from the final two positions. A two-sample delta is only zero
  if the very last sample happened to be stationary; a windowed average is reliably zero. That is
  the whole difference between a flick and "he flies every time you let go."
- **The tick runs at full rate while he is in your hand**, because those ticks *are* the velocity
  samples — at the normal 50ms movement rate a flick is only three of them to average.
- **The roll costs no new art.** He is already tumbling in mid-air, so continuing the same frames
  on the ground while friction bleeds off his speed reads as rolling.

Injury is **judged at the impact but shown once he stops**. Entering the dazed state the instant
he touched down froze him mid-skid — and since any throw from a real height hurts, the roll never
appeared at all. Now a hard throw skids to a halt and *then* he sits up seeing stars.

Hitting the **end of the strip** hard enough is its own way to get hurt, separate from the
fall-distance rule: he crumples against it rather than bouncing away. The fall threshold was tuned
against real drops, so rewriting it in terms of impact speed would have meant re-tuning something
already verified — the wall rule was added alongside it instead.

Both the spin and the upside-down landing are **baked into frames** rather than done as runtime
transforms. Quarter turns are exact permutations of the pixel grid, whereas an arbitrary rotation
angle would have to resample and would either blur the art or shred it into jaggies. Each rotated
or flipped frame is then re-seated on the baseline, so the sprite never floats or jumps as he
switches between spinning, landing and standing — and the costume anchors are mapped through the
same transform, so a hat still tracks his head even when his head is the part on the floor.

Shuffling him along the taskbar does not hurt him; the fall has to be a real one. And if you drop
him mid-nap he goes straight back to sleeping rather than being hurt — he was already down.

**Put him down gently and he notices.** Let go slowly — slowly enough that over a window he would
have [stood on it](#pinning-him-to-a-window) — from lower than the ~60px drop that hurts, and he
sparkles as he lands, a little fonder of you for it: about a third of a pet to his
[affection](BEHAVIOUR.md#energy-affection-and-boredom), and not counted as a pet. At most once
every 30 seconds, or shuffling him up and down the taskbar would be a way to farm it. A flick is
never a set-down, however slow; set down on a window he simply stands on it, and mid-nap he just
goes back to sleep.

**Throw him when he's fond of you** — affection over 0.6, which two pets will do from the
starting point — and as long as the landing didn't hurt, he gets up with the same sparkle:
*again!* Every throw, no cooldown; each one is something you did on purpose.

**He squirms less for somebody he knows.** The wriggle in your grip eases as
[the bond](BEHAVIOUR.md#the-bond) grows, down to 40% of a stranger's. It works the other way too:
hurt him five times in a week, more often than you pet him, and he goes **wary** for a while —
fewer heart eyes and sparkles of his own accord — until the hard landings age out of the week or
the pets catch up.

### Double-click and the last prompt

Every successful send is remembered as `last_prompt`. A double-click sends `quick_prompt` if you
have set one, otherwise it repeats that last prompt — a one-gesture "do that again". With neither
set, it just opens the bubble. The same repeat is available from his right-click menu.

### The screen guard

**Guard the screen** — on the wheel, in the tray menu, or **Ctrl+Alt+G** (`guard_hotkey`) — is for
stepping away while agents, builds or downloads keep working. Every monitor fills with a thick fog
of your own desktop (colours and movement only, never readable text), a pair of giant pixel eyes
follows the pointer, and he stands guard on a little stage underneath with a running commentary.
Nothing is paused: the guard is only windows on top, plus a small helper process that holds the
keyboard shortcuts and keeps the machine awake.

**The dark screen.** A guard can also look like a switched-off display: every monitor plain black
and the mouse pointer hidden, with no fog, no eyes, no Nib, none of the effects and none of his
guard sounds, so nothing on it catches anyone's eye. Your work keeps running underneath exactly as
under the fog. The moment someone touches the machine (moves the mouse more than a few pixels,
clicks, turns the wheel or presses any key) it turns into the normal guard page on every monitor,
fog, eyes and Nib, with the PIN field already showing; the key that wakes it is not typed into the
field. After about 30 seconds with nobody touching anything, and only while the PIN field is
empty, it goes back to black. Nothing else changes: the same keys are blocked, wrong PINs and
Ctrl+Alt+Del still black it out with red eyes, and a Peek comes back in the look it left. Start it
with **Guard (dark screen)** in the tray menu, **Dark guard** on the wheel (next to Guard), or
**Ctrl+Alt+Shift+G** (`guard_dark_hotkey`); these always start the dark screen. To make it what
Ctrl+Alt+G, the plain Guard entries and the idle auto-guard use, set **Guard look** to `dark` in
Settings → Guard (`guard_look`).

**Getting back in.** Every guard has a PIN. The first time you guard on any PC he asks you to
choose one (at least four characters, typed twice), even when Windows Hello works; only a scrypt
hash of it is stored. Hello, if this PC has it, is an extra button next to the field that opens the
normal Hello prompt, never a replacement. The PIN field is hidden: **click anywhere** on the guard
(fog or blackout alike, on any monitor) and it appears on the main one with the cursor already in
it; type the PIN and press Enter. Left untouched for 20 seconds it hides again. Once you are in you
get a choice:

- **Peek N min** (`guard_peek_minutes`, 2 by default), the big button in the middle (Enter picks it),
  lifts the guard for a few minutes. A small chip in the corner counts down, with **+N min** and
  **Lock now**; when it runs out the guard comes back by itself.
- **unlock**, a faint little link in the top-right corner, ends the guard and brings him back. It is
  kept small on purpose so a passer-by only notices Peek. If anything happened while you were away, a card
  lists it ("14:02 – 3 wrong PINs"); it is kept in memory only and forgotten when you close it.

Pick neither and after a minute it goes back to fog, so an unlocked screen is never left with an
**Unlock** button on it for whoever walks past.

**What turns the screens black.** While guarded, the Windows key, Alt+Tab, Alt+Esc, Alt+F4 and
Ctrl+Esc are swallowed; pressing one, three wrong PINs (`guard_blackout_after_attempts`),
Ctrl+Alt+Del, or someone clicking another window to the front blacks out every monitor. Only red
eyes stay, and the PIN field. Opening Windows Hello, and a window popping up while it is open or
closing, does not black out; any window other than the Hello prompt is still written to the
"while you were away" log. A window an agent opens on its own (no one at the keyboard) is
pushed back under the fog and only logged. Wrong PINs make you wait 1 s, 2 s, 4 s … up to 30 s
between tries. If some other window has the keyboard while the fog is up (say the guard came back
by itself after a peek), every key is quietly held back rather than typed into it — click the fog
and type your PIN.

**Win+L still locks Windows**, deliberately. Unlocking Windows ends the guard too
(`windows_unlock_clears_guard`, on by default; always, if no guard PIN is stored), which is the
way back in if you forget the PIN or Hello stops working: Ctrl+Alt+Del → Lock → your Windows sign-in. To choose a new PIN, clear `guard_pin_hash` in `config.json`.

**If Nib crashes mid-guard**, the helper process covers every screen in plain black and holds the
keyboard until you unlock Windows; start Nib again and it picks the guard back up, blacked out.

Optional: `guard_auto_after_idle_min` guards by itself after that many idle minutes (off by default,
and only once a guard PIN is set), in the look `guard_look` picks; `guard_lock_fallback` locks Windows after ten wrong PINs;
`guard_scene` picks eyes, Nib or both; `guard_background_fx` switches off the life in the fog (his
little worker bots, the dust, the camera scan line and **REC** clock, the time-of-day glow). Lines
he says come from `assets/guard_phrases.json`; a `guard_phrases.json` in the settings folder adds
your own. See the
[settings](SETTINGS.md#away-guard).

It is a strong deterrent for coworkers, kids and cats, not a vault: Ctrl+Alt+Del cannot be blocked
(it blacks the screens out instead), a touchpad gesture or a toast can show through for a moment
before the fog re-asserts itself, and turn on Do Not Disturb if notifications matter.

### Christmas snow

From 1 December to 6 January, snow piles up on the top edges of your windows: soft, rounded piles
that curl over the corners and, after a while, grow icicles. A low drift lies along the top of the
taskbar too, so there is snow even when every window is maximised. Nothing falls across your screen
unless you [turn the flakes on](#falling-flakes). A pile simply grows, quickly at first and then more slowly: a new window looks snowy within half a
minute and its pile is full after about 3 minutes (the measured rates are in
[What he does](BEHAVIOUR.md#snow-on-your-windows)). The first time it snows he says so, once, and
how to turn it off.

When it snows is the `snow` setting, on the World tab:

| `snow` | Snow on your windows |
| --- | --- |
| `"christmas"` (the default) | 1 December to 6 January, wherever you are |
| `"winter"` | December to February, or June to August with `southern_seasons` |
| `"always"` | Every day |
| `"off"` | Never |

It needs `world_enabled` too, like everything else that follows the calendar.

**Brush it off.** Swipe the pointer fast sideways through a pile and the snow is knocked off and
falls. Flick upward through one and it is thrown into the air and comes back down, onto another
pile, the taskbar or him. On the taskbar's snow only a flat sideways swipe counts, because the
pointer goes down there and back all day.

**Push it.** Move the pointer slowly sideways through a pile, no button needed, and it ploughs: the
snow heaps up ahead of it and soon rolls up into a ball. Keep pushing and the ball rolls along,
taking in the snow in its way, up to about 56 px across on a 100 % display. Let go of it and it
rolls on a little and lies there, ready to be pushed again; up to six can lie on one pile, and they
push each other. Push one over the end of a window and it tips off and falls: onto a pile below,
where it stays a ball if there is room, or to bits. On the taskbar the sides of the screen stop it.

A push starts only after about 24 px of nearly level travel inside the snow (half that on a ball),
so crossing a pile on the way to a tab or the close button leaves it alone. The snow never takes a
click: the title bar under a pile works exactly as if it were not there.

**He notices it.** Snow that lands on him makes him jump, and he wears a snowcap for a minute
after (never over a costume you picked). Brush snow off a window next to him and now and then he
hops or dances in it and kicks a puff of it up. Drop him on a snowy window and he stands in
front of the pile, and shivers now and then. Roll a ball into his feet and he jumps, has a go at
football and kicks it back the way it came. Two or three times an hour, if he is standing on snow,
he rolls a small ball of his own; it melts after about 20 minutes unless you push it or build on
it. None of it while he is asleep, paused, in your hand or focusing.

**It keeps out of the way.** The snow sits under him, his bubble and his wheel, and stays out of
screenshots and screen shares. It goes away while he is snoozed, while the screen guard is up and
behind a fullscreen app. During a focus session, while he is paused and in ghost mode it stays
where it is but stops growing and cannot be brushed or pushed; on battery it stops growing too. A
window you move, maximise or close drops its pile, balls and all, and a window in front hides the
piles behind it. The taskbar's snow needs a taskbar along the bottom of the screen, and slides away
with one that hides itself.

**Turning it off.** **Snow: off for today** in the tray menu (there only while it is snowing)
clears it until midnight or until he restarts, whichever comes first. For good, set `snow` to
`"off"` in Settings → World.

#### Falling flakes

Small flakes can drift down over the whole screen while there is snow. They are off until you set
`snow_flakes` on the World tab to `"light"` (about 35 on a 1920x1080 monitor) or `"full"` (about
100), because they are not free: Windows itself works for them the whole time they fall, about
12-14 % of one processor core on `"light"` and 27 % on `"full"`, measured on two 143 Hz monitors.
They never take a click and stay out of screenshots. They stop on battery, over a fullscreen app on
that monitor, and while you focus, guard, snooze or pause him or he is in ghost mode. They only
fall: they add nothing to the piles.

#### Play in the snow

**Play in the snow** on his tool wheel (there only while there is snow) gives you about 30 seconds
of snowball fights. Press on a pile to scoop a snowball out of it, drag, and let go to throw it: it
flies as fast as you were moving when you let go, and a pointer that had stopped just drops it.
Throw one at him and he startles, then has a game of football.

The pointer is an open hand here, and a closed one while it pushes or holds snow. Moving slowly
through a pile pushes it, as outside play mode. Press on a ball lying there to roll it either way,
or lift your hand to pick it up.

**Build a snowman.** Set a ball down gently on top of another that is no smaller, and the two
become a snowman, with a face, a scarf and twigs. Nib waves at it when he next has a moment. It
stands for an hour, shrinking over the last five minutes; a snowball, a swipe, or anything that
rolls the ball it stands on knocks its head off.

For those 30 seconds your clicks go to the snow, not to your windows. A right-click ends it at
once, and so does **Stop playing in the snow** on his wheel, or anything that hides or freezes the
snow (a snooze, the guard, focus, pause, ghost mode, a fullscreen app); otherwise it ends by
itself. When it ends every click goes back to your windows straight away.

### Update and restart

**Update and restart**, last in the wheel's App group, brings him up to date and starts him again.
Nothing else ever checks: no start-up check, no timer, no "a new version is available" nag. Each
copy updates the way it was installed, decided when you pick it:

- **Running from a git checkout** (`pyw main.py`): `git fetch origin`, then, if his branch is behind
  the one it follows, a fast-forward to it (`git merge --ff-only`). That's all he ever does to the
  repository. He leaves everything alone, and tells you why, if you've changed any of his tracked
  files (untracked ones don't count), if the branch and origin have gone different ways, or if the
  branch follows nothing, or follows a remote other than origin. If `requirements.txt` changed, he
  runs `pip install -r requirements.txt` with the Python he's running under, which downloads the
  changed packages from PyPI; if that fails, the new code is kept and he says so. A fetch that
  stalls, or an ssh remote that would ask for a passphrase, gives up rather than waiting.
- **Running the release build** (`Nib.exe`): he asks GitHub for the latest release. If it's newer
  than his own version, he downloads `Nib-vX.Y.Z-windows-x64.zip`, checks it against the digest
  GitHub publishes for it, checks it's a whole zip with `Nib/Nib.exe` inside and nothing that would
  land outside the folder, and unpacks it to a temporary folder. Then he quits, and a small helper
  waits for him (and his guard helper) to be gone, moves the old `Nib.exe` and `_internal` aside,
  copies the new ones in and starts him again. It's all or nothing: if anything is still running
  from the folder, a file is held open, or the copy fails, the old files go back exactly as they
  were and the old version starts. Nothing an old version left in `_internal` survives an update.
  Anything else you keep in that folder is left where it is, and your settings aren't there at all
  (they're in `%APPDATA%\NibMascot`). If his folder can't be written to — under Program Files, say —
  he says so up front and leaves it to you to extract the new zip by hand.
- **Anything else** (a downloaded source zip, no git installed): he says he can't, and nothing
  changes.

He says how it's going in a small note above him: checking, updating, and then either **I'm up to
date** (no restart), a one-line reason it didn't happen, or **Restarting…**. The restart is the
same as **Quit** from the tray — settings saved, the guard's helper stopped — followed by a fresh
start. He won't start an update while the screen guard is up (or being set up), during a focus
session, or while one is already running. If a guard or focus session starts while a git checkout
is still fetching, he stops before changing anything and you pick it again afterwards. If one starts
after the files have changed (or while the release build is about to swap), he holds the restart
until it's over, says so, and restarts then — and until he has, he won't start a new screen guard,
because the old program would be running a guard from the new files. This is the one network
request Nib ever makes of his own; see [Privacy](PRIVACY.md).

---

## Getting him out of the way

Three different answers, because they solve three different problems:

| | What it does | When you want it |
| --- | --- | --- |
| **Come here** | He walks over to your pointer | You can't find him — he roams every screen |
| **Ghost mode** | Faded to 35% and completely click-through | He is in the way, today |
| **Hide for 10 minutes** | Fades out, comes back on his own and waves | You need the space briefly |
| **Pause** | Freezes him where he stands | You want him still |

**Ghost mode is the important one.** On the day a mascot is in the way, the alternatives are
pausing him — he freezes mid-stride, which looks broken — or uninstalling him. This leaves him
there, doing everything he normally does, and totally inert: `WS_EX_TRANSPARENT` means Windows
skips his window when hit-testing, so every click, hover and drag lands on whatever is behind him,
including the contact shadow. It is one flag rather than an emptied click mask, and it covers every
pixel.

The **hotkey still works** in ghost mode, and that is deliberate: ghost mode is about him being out
of the way of your *mouse*, and a launcher you have switched off by accident is worse than a mascot
in the way. `ghost_opacity` is clamped to a floor of `0.08` — a mascot you can neither see nor click
is indistinguishable from a crashed one, and the tray would be your only way back.

**Come here** is on the tray menu (first, since that is where you look when you cannot find him) and
optionally on a second global shortcut via `come_hotkey`, which is empty by default so it cannot
collide with anything you already use. Being called counts as attention, so it also gets him up
from a nap and ends a sulk — he was put out because you were not paying attention, and you just
did. Only being in your hand refuses outright.

---

## Sound

Off by default. Short blips for opening the bubble, sending, a dismissed bubble, losing his
temper, landing after a drop, being petted, dropping off and waking up, his voice while
[a line types out](#he-says-things-rarely), plus the rarer ones below.

**No audio ships in this repository.** Exactly like the sprites, the WAVs are *synthesised in code*
from a handful of oscillators and envelopes — `tools/gen_sounds.py`, standard library only, about
160 KB of 22kHz mono for the whole set:

```bash
python tools/gen_sounds.py
```

Until you run that there is nothing to play, and that is a silent no-op rather than an error. So is
a machine with no audio device, a Qt build without the multimedia backend, and a missing individual
file. Nothing in the sound layer can raise into the tick — it is decoration on a mascot.

Square and triangle waves rather than sine, because a pure sine at this length reads as a system
beep; the pixel art is made of hard edges and so is this. The sweep direction does most of the
work: **send** is two notes up, **poke** is the same two notes down. Deliberately dull — a mascot
whose noises are interesting is a mascot you mute within the hour.

Nineteen of them, four of which are his voice (below). The involuntary four are each **two
parts**, which is what makes them read as one event happening *to* him rather than a beep: the sneeze is a rising breathy note then a burst of
noise (pitched, it sounds like a bird), the trip is a downward slip then a small thud, the hiccup is
short and pitched *up* because a hiccup is a catch rather than a note, and the spin is a whirr up
and back down. Two of them are deliberately celebratory, and deliberately different from each
other: **cheer**, for the CPU watcher's finished-task celebration, is a rising three-note major
arpeggio with a flourish on the end; **focus_done**, for a completed focus session, is calmer — two
soft notes a fifth apart, closer to a meditation timer's bell than a triumph — so the two
accomplishments never sound like the same event even when they land back to back. **nom**, for a
[treat](#treats), is two short, soft, low notes, the second lower than the first. Everything else
here is quieter by design.

His **voice** is four more: **blip** to **blip4**, the shortest and quietest sounds in the set — a
soft triangle of about 40ms with a small fall at the end, so each ends like a syllable rather than a
beep. They are a couple of semitones apart and taken in turn, so a sentence has a little tune
instead of one note on repeat. They have their own, shorter guard (55ms, shared by all four), and a
blip still ringing is cut off before the next starts, so a fast line is a string of separate blips
and never a buzz.

The same event will not retrigger inside 140ms, because he can bounce three times in half a second
and three thuds in half a second is a bug that sounds like a machine gun.

---

## Tray menu

Hover over the icon for his name and how he is (see [How he's doing](#how-hes-doing)); right-click
it for the menu (a left click opens the same menu — it deliberately does **not** toggle
pause, which used to be an easy way to freeze him by accident). **Right-clicking him directly opens
the exact same menu** — Windows can tuck the tray icon into the overflow area, and he is usually
easier to find than it is — with a few things pinned above it that only make sense right on him:
asking, repeating your last prompt, the mode picker, and hiding him for 10 minutes. Those extras
are only ever shown that way; they close with the menu and never appear on the tray icon's own
copy of it.

- **Come here** — he walks over to your pointer. First on the menu, because this is the menu you
  open when you cannot find him
- **Do something** — plays one of his rarer animations now, rather than whenever it is due
- **Give a treat** — a biscuit, three a day; see [Treats](#treats)
- **Wander** — turn strolling on/off; he still does in-place antics and reacts to you
- **Pause / Resume** — freeze him where he stands
- **Ghost mode** — faded and click-through; see [above](#getting-him-out-of-the-way)
- **Costume** (with **Surprise me** at the top; he hops into whatever you pick) / **Colour** /
  **Personality** — as above
- **Settings…** — the whole settings file, as a form
- **Show tips** — replay the first-run tour
- **Launch on Windows startup** — adds/removes an `HKCU\...\Run` entry
- **Reset position** — send him back to his home spot
- **Measure** — drag anywhere on screen for a px/in/cm reading; see [The pixel ruler](#the-pixel-ruler)
- **Guard the screen** — fog over every monitor until you unlock; see [The screen guard](#the-screen-guard)
- **Snow: off for today** — only there while it is snowing; clears the snow until
  midnight or until he restarts. See [Christmas snow](#christmas-snow)
- **Mute / Unmute microphone** — reflects the live state, and is hidden entirely if you have no
  microphone; see [Your mic and camera](#your-mic-and-camera)
- **Quit**
