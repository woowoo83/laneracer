# CLAUDE.md — Baanracer (repo: laneracer)

Guide for Claude (or any developer) working on this repository in a later session.
Read this fully before changing anything.

## What this is

**Baanracer** is a phone-first swimming race game, built as an installable web app (PWA)
for an 11-year-old swimmer, **Alice**, of the Belgian club **BZK – Brugse Zwemkring**.
It was first built in English under the name "Lane Racer", then translated fully into
Dutch (Flemish swimming terms). The repository is named `laneracer`; the app is called
`Baanracer`.

- Live: GitHub Pages from the `main` branch, repository root →
  `https://woowoo83.github.io/laneracer/`
- No build step, no framework, no dependencies. Plain HTML/CSS/JS in one file.
- Installed on the phone via "Add to Home Screen" (iOS Safari) / "Install app" (Android
  Chrome). Works offline through a service worker.

The owner's stated plans: **add a language setting** (Dutch/English, maybe more) and
**fine-tune gameplay**. See the two dedicated sections below.

## Files

```
index.html               The whole game: markup, styles, script (≈560 lines)
manifest.webmanifest     PWA manifest (name, icons, fullscreen, portrait, navy theme)
sw.js                    Service worker: page network-first (no-cache revalidation),
                         other files cache-first; cache name 'baanracer-vN'
snd/*.mp3                10 sound clips cut from a real BZK race video (see Sounds)
fonts/*.woff2            Montserrat (500–800, 800/900 italic) + Kaushan Script, self-hosted
icons/*.png              App icons 192/512, maskable 512, apple-touch-icon 180, favicon
README.md                Short Dutch install guide for the family
CLAUDE.md                This file
tools/smoke_test.py      Headless browser smoke test (Playwright)
.nojekyll                Stops GitHub Pages from running Jekyll
```

## Golden rules

1. **Bump the cache.** After *any* change to a file the app ships, raise `CACHE` in
   `sw.js` (`baanracer-v1` → `baanracer-v2` …). Installed phones only pick up new
   assets when the cache name changes. The page itself is fetched network-first, but
   sounds/fonts/icons are cache-first.
2. **New shipped file → add it to `FILES` in `sw.js`**, or it won't work offline.
3. **Never break saved data.** `localStorage` key is `laneRacer.v1`. Keep the key and
   field names; if a shape changes, migrate on load (see the existing migration of old
   `pb['50']` keys to `pb['free50']`, and the `S.bzk` one-time cap reset).
4. **Keep it one self-contained `index.html`** with no build step and no external
   network requests (fonts are local on purpose, so it works at the pool offline).
5. **Check syntax before committing**:
   `python3 -c "import re;s=open('index.html').read();open('/tmp/g.js','w').write(re.findall(r'<script>(.*?)</script>',s,re.S)[0])" && node --check /tmp/g.js`
   then run `tools/smoke_test.py` (see Testing).
6. **BZK branding:** use the club colours and the name "BZK" only. Do **not** draw or
   copy the BZK logo (crown + interlocking rings).
7. The repository is **public**. It contains family voice clips that say Alice's full
   name; the owner explicitly chose to keep them. Don't add more personal data
   (birthdate, school, address, photos).

## How index.html is organised

Top to bottom:

1. `<head>`: viewport (with `viewport-fit=cover`), PWA/Apple meta tags, manifest, icons,
   `@font-face` rules, shared CSS variables.
   Colours: `--navy #121a3d` (uniform), `--blue #2347c0` (BZK cap), `--coral #e1251b`
   (club red; the variable name is historical), `--sun #ffd23f` (focus ring only).
   Dark mode is supported via `prefers-color-scheme` and `data-theme` on `<html>`.
   Type scale (kept deliberately compact, owner asked for smaller text): body 15 px,
   menu labels/buttons 13 px, instructions 13.5 px, header stats 16 px with 11 px
   captions, menu title 28 px, arm buttons 19 px, toasts 14 px. Text inputs stay 16 px
   so iOS doesn't zoom. Menu controls are 38 px tall, game buttons much larger.
   The instructions sit in a collapsed `<details class="how">` to keep the menu short.
   **The whole menu must fit on one screen without scrolling** (owner's request):
   Zwemmer and Afstand share a row (`.row2`), title and "Allez BZK!" share the band,
   and a `@media (max-height:680px)` block tightens spacing further. Verified to fit at
   360×640, 360×780, 375×667, 390×844 and 412×915. If you add a menu control, check
   this again (`card.scrollHeight <= card.clientHeight`).
2. `.board` header: BZK pill, title, stats `#tm` (time), `#lp` (length), `#pl` (place),
   `#snd` sound toggle. Uses `env(safe-area-inset-*)` padding for the iPhone notch.
3. `#stage`: `<canvas id="pool">`, `#count` (start-sequence text), `#toast` (coaching
   messages), and two overlay sheets: `#menu` (settings) and `#res` (results).
4. `.meter`: speed bar `#spd` and rhythm word `#rw`.
5. `.pad`: three big buttons — `#bL` (Links), `#bT` (middle: dolphin kick / frog kick /
   turn, label changes by state), `#bR` (Rechts).
6. One `<script>` block wrapped in `{ … }`.

### Script map

| Area | Names | Notes |
|---|---|---|
| Constants | `CAPS` (cap colours, `[0]` = BZK blue), `RIV` (rival caps), `LV` (levels with rival 50 m target times), `STK` (strokes), `L=25` pool length, `N=6` lanes, `ME=3` player lane index (lane 4), `VMAX=2.5` m/s | |
| Settings | `S = {name, cap, lv, dist, pbs, pb, snd, stroke, sw, bzk}` — `sw` is the swimmer type, `'g'` girl (default) or `'b'` boy | Saved with `save()` to `localStorage['laneRacer.v1']`. Personal bests are **per player name**: `S.pbs[pk()][stroke+dist]`, where `pk()` is the lower-cased trimmed name (`'_'` when empty), e.g. `pbs.alice.free50`. Read them with `myPB()`. `S.pb` is the legacy per-phone record object: on first load it is copied into `S.pbs` under the current name; it is kept but no longer written. |
| Stroke helpers | `STK` keys: `free`, `fly`, `breast`, `back`, `im` (medley). `strokeAt(pos)` = stroke swum at a race position (for `im`: `IMO=['fly','back','breast','free']`, one quarter of the distance each; otherwise `S.stroke`). `cs()` = current stroke of the player (`strokeAt(R.pos)`). `bk()`, `fly()`, `brs()`, `two()` (fly or breast = two-arm strokes) and `flipT()` all use `cs()`, so every rule follows the stroke of the current length. `im()` = medley selected. | `flipT()` uses the `flip:true` flag on `STK.free`/`STK.back` and is always false in medley (medley turns are touch turns). Use `S.stroke` only for settings (records key, rival factor, menu); use `cs()`/`strokeAt()` for gameplay and drawing. |
| Audio | `SND` list, `raw`/`buf` (fetched → decoded on first tap), `sfx(name, vol, loop)`, `crowdStart/Level/Stop`, `audio()` (creates AudioContext in a user gesture), fallbacks `beep()` and `splash()` when a clip isn't loaded | iOS needs the AudioContext created inside a tap: `audio()` runs from the Start button. |
| Race | `newRace(idle)` builds `R`; `step(dt)` physics; `hud()` updates DOM each frame; `draw()` renders canvas; `frame()` is the rAF loop | `R.idle=true` = preview behind the menu. |
| Input | `stroke(side)` for Left/Right (side 1/2), `kick()` for the middle button, `dive()`, `doTurn()`, `flyPull()`, `brPull()`, `brKick()` | Two-arm strokes pair Left+Right if within 0.15 s (`R.pend`). |
| Results | `finish()` → place, PB, sounds, fills `#res` after 1.1 s | |
| Menu | `menu()` renders swimmer-type/stroke/level/distance/cap pickers, instructions `#how`, PB line | Event delegation on `#swr`, `#stk`, `#lvs`, `#dst`, `#caps`. |
| Drawing | `swimmer()` (surface; per-stroke arms/legs; backstroke draws a face), `diver()` (underwater, translucent), `torso()` (body: girl = navy swimsuit with red stripe; boy = bare torso with navy jammers and red waistband; rivals use grey; all six swimmers follow `S.sw`, so a boy races boys), `tag()` (name pill), `draw()` (deck, water, caustics, lane lines, flags, ropes with white 10/15 m beads, swimmers, particles, blocks) | Positions: `vis(pos)` maps race distance to the lane, alternating direction per length. |

### Race state `R` (main fields)

`t` race clock (negative during start sequence), `ev` start-sequence events, `pos`/`v`
player distance (m) and speed (m/s), `dove` has started, `uw` underwater, `uwFrom` wall
the underwater phase started from, `zone` in turn zone, `turned` last length turned,
`fin` finish time, `place`, `q` last rhythm quality 0–1, `n` strokes, `side` last arm,
`lt` last arm time, `kn`/`lk` kick count/time, `po` breaststroke pullout done,
`last` breaststroke 'pull'|'kick', `fk` butterfly kick done this cycle, `pend` pending
half of a two-arm pull, `ai[]` rivals `{lane,cap,pos,v,va,ph,ul,uw,fin}`,
`near` in last 10 m, `nc`/`lv`/`ml` timers for family voice clips, `btn` cached label of
the middle button, `parts[]` splash particles.

## Gameplay rules as implemented (tuning reference)

All numbers live in `step()`, `stroke()`, `kick()`, `flyPull()`, `brPull()`, `brKick()`,
`doTurn()`, `dive()` and `newRace()`.

- **Start sequence** (`newRace`): short whistle → long whistle ("Op de startblok!",
  or "In het water!" for backstroke) → "Op uw plaatsen" clip → random hold 1.0–1.8 s →
  start beep = START. Tapping before the beep shows "Wacht op de piep!".
- **Dive / push-off** (`dive`): first tap after the beep. `v = 1.8`, +0.5 if within
  0.45 s of the beep. Starts the underwater phase.
- **Drag:** `v -= v * k * dt`, k = 1.0 on the surface, 0.7 underwater.
- **Underwater dolphin kick** (free, fly, back): impulse 0.5 × q. Gap between kicks:
  <0.2 s q=0.3, <0.28 s 0.7, ≤0.6 s 1.0, ≤0.9 s 0.8, else 0.7.
  **15 m rule:** still underwater 15 m from the wall → forced up, `v *= 0.6`.
- **Freestyle / backstroke arms:** alternate Left/Right. Same arm twice → `v *= 0.7`.
  Gap: <0.14 s q=0.12, <0.2 s 0.45, ≤0.45 s 1.0, ≤0.75 s 0.85, else 0.7.
  Impulse 0.55 × q (backstroke 0.52).
- **Butterfly:** Left+Right together = pull. Gap: <0.3 s q=0.25, <0.42 s 0.6,
  ≤0.85 s 1.0, ≤1.2 s 0.85, else 0.7. Impulse 0.9 × q. One middle-button kick between
  pulls adds +0.25. Unpaired arm → `v *= 0.85`.
- **Breaststroke:** underwater: max **one** dolphin kick (+0.35; a second → `v *= 0.8`),
  one pullout (both arms, +0.7), then a frog kick surfaces. Surface cycle must alternate
  pull → kick. Pull impulse 0.45 × q (glide gap since last kick: <0.15 s 0.4,
  ≤0.7 s 1.0, ≤1.2 s 0.8, else 0.6). Kick impulse 0.6 × q (gap since pull ≤0.45 s = 1.0).
- **Turns:** turn zone = last 2.6 m before the wall. Distance to the wall at tap:
  ≤1.3 m q=1, ≤2.0 m 0.7, else 0.45. Push-off `pos = wall + 0.8 + 1.6q`,
  `v = max(v, 1.3) + 0.6q`, then underwater again. Missing the turn → `v *= 0.3`.
- **Rivals:** each gets a target time from `LV[level].t` (50 m), × `STK[stroke].k`,
  × 2.12 for 100 m. Speed wobbles ±8 %; underwater for the first 6–10 m of each length.
  Levels: Club 44–50 s, Regio 35–39 s, Kampioen 28.5–31 s (freestyle 50 m).
  `va = dist / (target − 0.6)` compensates for the 1.2 s start ramp.
- **Adaptive rivals** (owner's request: "harder as the player gets faster"): when the
  current player has a record for this stroke + distance, rival targets become
  `min(level time, max(floor, record × factor))`, so rivals only ever get harder.
  Factors spread the five rivals from fastest to slowest: `ADAPT` =
  Club `[1.03, 1.12]`, Regio `[1.00, 1.08]`, Kampioen `[0.98, 1.05]` (± 0.5 % noise).
  So on Club you win by swimming close to your record, on Regio you must match it, on
  Kampioen you must beat it by about 2 %. `floor = dist / 2.3 × STK[stroke].k` stops
  impossible rivals. The menu text tells the player rivals follow their record.
  Tune difficulty by changing `ADAPT`.
- **Medley (`im`, "Wisselslag")**: always 100 m (the 50 m button is disabled and
  `newRace` forces `S.dist=100`). 25 m each of butterfly → backstroke → breaststroke →
  freestyle. Every wall is a touch turn (`Keren`); `doTurn()` and the missed-turn branch
  reset per-stroke state (`side`, `pend`, `fk`, `po`, `last`, `kn`) and announce the next
  stroke in the toast on a second line (`Nu rugslag!`). Underwater rules after each turn
  are those of the new stroke (breaststroke pullout included). Rivals swim the same
  order (`strokeAt(a.pos)`); `STK.im.k = 1.09`. Records key: `im100`.
- **Place** during the race = 1 + rivals ahead; final place counts rivals who finished
  first.

Tuning tips: to make it easier for a younger player, lower the `LV` times' difficulty
(raise the seconds) or raise the impulses slightly. Keep `VMAX` as the safety cap.
Test changes by playing all four strokes at 50 m on Club and Kampioen.

## Language (current state and how to add a setting)

**Current state:** everything the player sees is hard-coded **Dutch**. There is no
translation layer yet. `<html lang="nl">`, manifest `lang: "nl"`.

Where user-facing text lives (all must move into a dictionary):

1. Static HTML: header stats labels, sound button, menu labels (`Zwemslag`,
   `Zwemmer`, `Naam zwemmer`, `Kleur badmuts`, `Niveau`, `Afstand`), buttons (`Start de race`,
   `Nog een race`, `Instellingen`), `Snelheid`, `Links`/`Rechts`, script lines
   `Allez BZK!` / `Goed gezwommen!`, the `Hoe speel je?` summary of the instructions
   box, input placeholder, all `aria-label`s, `<title>`.
2. `LV[].n` (level names) and `STK[].n` / `STK[].turn` (stroke names and turn names).
3. `newRace()` → `R.ev[].x` (start-sequence texts).
4. Every `say('…')` call (coaching toasts) in `step`, `dive`, `kick`, `flyPull`,
   `brPull`, `brKick`, `stroke`, `doTurn`.
5. `hud()` → `#rw` rhythm words and the middle-button label `lb`.
6. `finish()` → medal title, result message, PB message.
7. `menu()` → the five `#how` instruction texts (one per stroke incl. medley) plus the appended sentence
   `Hoe sneller je record, hoe sneller de tegenstanders.`, swimmer-type labels `Meisje`/`Jongen`, PB line (`–` when there is no record yet).
8. `pbLine()` (`Records {stroke} van {name}: …`), `sndLabel()`, `tag()` default name `'Jij'`, `ord()` (Dutch: 1ste, 2de …; English:
   1st, 2nd, 3rd, 4th …).
9. `index.html` `<meta name="claude:search">` is English on purpose (search metadata).

**Do not translate the sound clips.** "Op uw plaatsen" and the family cheers are real
recordings; keep them in every language. The start-sequence text for the marks step can
stay "Op uw plaatsen…" or show a translation next to it.

**Recommended implementation:**

1. (Done) `flipT()` already uses the `flip` flag instead of the Dutch label.
2. Add `S.lang` (default `'nl'`, migrate missing → `'nl'`).
3. Add `const I18N={nl:{…},en:{…}}` and a helper
   `const t=(k,v={})=>(I18N[S.lang]?.[k]??I18N.nl[k]??k).replace(/\{(\w+)\}/g,(_,x)=>v[x]??'')`.
   Use keys like `menu.stroke`, `toast.switchArms`, `rw.smooth`, `stroke.free`,
   `turn.flip`. Use `{name}`, `{place}`, `{time}` placeholders.
4. Static HTML: add `data-i18n="key"` (and `data-i18n-aria`, `data-i18n-ph`) and an
   `applyLang()` that fills them, sets `document.documentElement.lang`, and re-renders
   `menu()` and `sndLabel()`. Call it on load and when the language changes.
5. Add a language picker to the menu (a `.seg` like the stroke picker; flags are not
   needed). Strings that contain HTML (`#how`) go through `innerHTML`: keep them
   developer-authored, never user input.
6. Make `ord()` language-aware.
7. Bump the `sw.js` cache. Leave `manifest.webmanifest` in Dutch (or ship one per
   language; not needed for a family app).

**English reference** (the original wording before translation, for the `en` table):

| Dutch (current) | English |
|---|---|
| Baanracer | Lane Racer |
| tijd / baan / plaats | time / length / place |
| Geluid aan / uit | Sound on / off |
| Zwemslag, Zwemmer, Naam zwemmer, Kleur badmuts, Niveau, Afstand | Stroke, Swimmer, Swimmer's name, Cap color, Race level, Distance |
| Meisje / Jongen | Girl / Boy |
| Vrije slag, Vlinderslag, Schoolslag, Rugslag, Wisselslag | Freestyle, Butterfly, Breaststroke, Backstroke, Individual medley |
| Nu {stroke}! (medley turn toast, second line) | Now {stroke}! |
| Club, Regio, Kampioen | Club, Regional, Champs |
| Koprol / Keren | Flip turn / Turn |
| Dolfijnslag / Beenslag | Dolphin kick / Frog kick |
| Start de race / Nog een race / Instellingen | Start race / Race again / Change settings |
| Snelheid; Links / Rechts; arm / samen | Speed; Left / Right; arm / together |
| Maak je klaar… / Op de startblok! / In het water! | Get ready… / Step up! / Into the water! |
| START! | GO! |
| Wacht op de piep! | Wait for the beep! |
| Goede start! / Afzetten! / Mooie duik! / Duik! | Great start! / Push off! / Great dive! / Dive! |
| Wissel van arm! / Beide armen samen! | Switch arms! / Both arms together! |
| Te snel! Zoek je ritme | Too fast! Find a rhythm |
| 15 m-grens! Kom sneller boven | 15 m mark! Come up sooner |
| Perfecte koprol! / Perfect keerpunt! / Mooi keerpunt! / Keer dichter bij de muur | Perfect flip turn! / Perfect turn! / Nice turn! / Turn closer to the wall |
| Traag keerpunt! Tik op Koprol vóór de muur | Slow turn! Tap Flip before the wall |
| Te vroeg! Wacht op de muur | Too early! Wait for the wall |
| Sterk boven gekomen! | Strong breakout! |
| Trager! Grote, sterke halen | Slower! Big strong pulls |
| Haal + beenslag: perfecte vlinder! | Pull + kick: perfect fly! |
| Trager, rustige beenslagen | Slower, smooth kicks |
| Maar één dolfijnslag bij schoolslag! | Only one dolphin kick in breaststroke! |
| Grote onderwaterhaal! Nu beenslag naar boven | Big pullout! Now kick up |
| Beenslag na elke armhaal! / Eerst trekken, dan beenslag | Kick after every pull! / Pull first, then kick |
| Even glijden voor je trekt / Naar boven! | Glide a moment before you pull / Up you come! |
| Mooi zo! / Goed bezig / Te snel / Doorgaan! / Tik om te zwemmen | Smooth! / Steady / Too fast / Keep going / Tap to swim |
| Goud! / Zilver! / Brons! / Xde plaats | Gold! / Silver! / Bronze! / Xth place |
| Knap gezwommen, {name}! Je werd {place} van de 6. | Great swim, {name}! You finished {place} of 6. |
| Nieuw persoonlijk record! Vorig record: {time} s | New personal best! Old best: {time} s |
| Eerste race: dit is je record om te verbreken! | First race: that's your personal best to beat! |
| Allez BZK! / Goed gezwommen! | Go BZK! / Well swum! |
| Hoe speel je? | How to play |
| Hoe sneller je record, hoe sneller de tegenstanders. | The faster your record, the faster your rivals. |
| Records {stroke} van {name}: 50 m … · 100 m … | {name}'s {stroke} records: 50 m … · 100 m … |

## Sounds

All clips come from one phone video of a BZK race (a backstroke heat filmed on
29 Nov 2026, likely at the Herfstcriterium in Gent; file `20261129_151021.mp4`, kept by
the owner, not in the repo).
They were cut with ffmpeg + numpy, peak-normalised, high-passed at 90 Hz, mono 96 kbps
MP3. Timestamps in the source video:

| File | Source | Used for |
|---|---|---|
| `whistle_short.mp3` | 0.00–1.45 s | Referee short whistles |
| `whistle_long.mp3` | 6.20–8.95 s | Long whistle (onto blocks / into water) |
| `marks.mp3` | 18.10–19.95 s | Starter: "Op uw plaatsen" |
| `beep.mp3` | 20.55–21.33 s | Start signal |
| `dive.mp3` | 21.30–23.40 s | Dive / push-off splash |
| `crowd_loop.mp3` | 48.0–65.0 s, crossfaded loop | Neutral crowd during every race |
| `claps.mp3` | 112.3–113.1 s | Applause for a top-3 finish |
| `grandpa_allez.mp3` | 23.85–27.60 s | Grandpa: "Allez Alice Verdimme" |
| `mom_komaan.mp3` | 44.10–46.50 s | Mom: "Komaan Alice" |
| `mom_finish.mp3` | 87.20–91.20 s | Mom cheering at the finish |

**Family clips play only when the swimmer name is "Alice"** (whatever the swimmer type) (`alice()`,
case-insensitive, trimmed). The family asked for this. Rules in `step()`:
grandpa when she is **behind** (place > 1), mom's "Komaan" when she leads, plus once in
the last 10 m, but mom's "Komaan" plays **at most once per 25 m length** (`R.mlen`,
owner's request; the finish cheer `mom_finish` is separate); at least 3.8 s between clips, 7–11 s between random calls. At the finish
Alice gets `mom_finish`; everyone else gets a crowd swell. Parts of the video not listed
above contain family voices too: do not use them as neutral sound.

To add a clip: put the MP3 in `snd/`, add its name to `SND`, play it with `sfx(name)`,
add it to `FILES` in `sw.js`, bump the cache.

## Testing

```bash
python3 -m http.server 8765        # in the repo root
pip install playwright && python3 -m playwright install chromium   # once
python3 tools/smoke_test.py        # plays a short race per stroke, reports JS errors
```

The service worker only registers on `https:` (GitHub Pages), not on `http://localhost`,
so local testing always loads fresh files. To check offline behaviour, deploy and use
the phone, or register `sw.js` manually in the test (see the script).

Things to check by hand on a real phone after visual changes: iPhone notch/home-bar
spacing, buttons ≥ 44 px, two-thumb taps register as "together", sound starts after the
first tap (iOS), and dark mode.

## Deploying

Push to `main`. GitHub Pages (Settings → Pages → Deploy from branch → `main` / root)
publishes within a minute or two. Remember to bump the `sw.js` cache first. Phones get
the update the next time the app is opened with internet (sometimes a second launch is
needed).
