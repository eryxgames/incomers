# INCOMERS

**They're just incoming.**

An invaders game for the terminal, played from both sides, on the [CLIo](https://github.com/eryxgames/CLIo) engine.

- **HOLD**: you are the platform. A formation marches down to a beat that quickens as its ranks thin. Your gun
  heats with every shot and locks when it is too hot. An invader left with nobody beside it goes rogue and comes
  for you.
- **PACIFY**: you send the incomers. Spend a requisition on a formation, set it out on the grid, then lead it down:
  choose the leader, fire, and give four orders (Shift, Drop, Volley, Break) against a platform flown by a pilot
  with a habit you can use.
- **ARCADE**: you are one incomer, a long way from anywhere. Fly through space, take others along, and reach a planet
  where somebody is at home. There is a short run (about two minutes) and a long one (about five, with three planets).

![Twelve pictures from the game: the five kinds of cover, the wall seen from PACIFY's side, four ways to grow in the
arcade, a sector of pickets and drones, and the planet](docs/variants.png)

A conditioning simulation by IN/CO, the Instruction & Neuro-Conditioning Office. Please remain in formation.
Survival is optional. Not an invasion. Enjoy the simulation.

This is a prototype (0.6.0): six modules, a story of three sets, two arcade runs, seven kinds of incomer, two
platforms, five pilots, five kinds of cover, seven soundtracks.

- **Story**: a recruit set. It starts in PACIFY, seen from behind: your column is at the foot of the screen and
  goes up it. The formation you send in the second set is the one you must hold in the third.
- **Simulator**: any module, in any order.
- **Arcade**: *One incomer*, three sectors and a planet; *The long way*, seven sectors and three planets. Whoever
  lands on a planet on the way comes back up, and somebody from there comes along.
- **Hall of fame**: a table for each run and module. See below.
- **Test lab**: variants on trial, to compare. *Cover* puts bunkers, a wall, a city, a mending wall or a convoy
  between the platform and the incomers, in every module (it stays until you set it back); *Arcade: to grow*
  changes how others join, in both runs: depots, calling in, docking, gates.
- **PACIFY by hand** (a trial; *Options → PACIFY led*): instead of giving orders to a formation that marches by
  itself, you move the whole formation with the arrows and fire its nearest gun.

The console's menus lie over a wave that plays itself, and what you change under *Options* shows behind them at
once: the picture in half blocks, braille dots or letters, in colour or on a green, amber or white tube, with scan
lines, and PACIFY from above or from behind.

## The hall of fame

A run or a module that ends with a score good enough asks for three letters; *Tab* lets IN/CO pick them. The tables have
the house in them from the start (pilots for HOLD, incomers for the rest) and some free places.

**Other players come in by code.** Under each table stands the code of your best run there, such as
`KX7-M781-77R5-Z9CR`. *C* copies it. Give it away, in the comments of the itch.io page for instance; whoever puts it in
(*E*) has you in their table. Codes that the author adds with `tools/hall.py` come with the next version, for everyone.
A code's check finds a wrong sign, not a cheat.

The hall is kept on your computer, or in your browser, and with it what you chose under *Options* and how far you are in
the story. A run under one of the Test lab's covers does not count.

## The soundtracks

*Options → Soundtrack* chooses one, *Melody* how much of its tune is heard, and *Listen to* plays a part of it in the
menu.

| | |
| --- | --- |
| **Legion** | An orchestra: horns, strings, a choir, kettledrums, and a trumpet when it is time. The one it starts with. |
| **Incoming** | Guitars with an orchestra behind them, in step. The same theme, louder. |
| **Machine** | Industrial, and acid under way. |
| **Cartridge** | The plain chip: square, triangle, noise. |
| **Classics** | Grieg's *Mountain King*, Wagner's *Valkyries* and the *Dies irae*, all out of copyright. |
| **House band** | CLIo's own composer. |
| **As before** | The one quiet tune the game had until 0.4. |

**The melody comes nearer as you go.** Every song can be heard without its lead, the instrument on top, which is darker;
with it far off; or with it in front. The first modules are without. In the second ones it is heard from afar when the
wave comes to its end, in the third ones it is there. The story, the short arcade and the long one go the same way: on
the long way it is absent up to the first planet, far off up to the second, and in front from there. *Classics* always
have theirs. *Options → Melody* sets it to one of the three everywhere.

Each has five parts, and the game goes between them: the menu, a wave, its last stretch (few left, or low), the way
through space, a planet. The first five are written with [eigenchip](https://github.com/eigensoundlab/eigenchip) from
the tunes in `soundtrack/tunes/`, and played by CLIo's synthesiser: no samples. A song is worked out the first time it
is wanted, in the background (some seconds), and kept.

## Play

Needs Python 3.8 or newer, and nothing else.

```
python incomers.py                 # the console: Story, Simulator, Options
python incomers.py --level h1      # straight into a wave: h1 h2 h3 (hold), p1 p2 p3 (pacify)
                                   # or a run: arcade, arcade_long
```

In the repository the first run fetches CLIo (a pinned commit) into `build/clio` and adds the wave engine to it.
A release zip has the engine in it already.

| | Keys |
| --- | --- |
| HOLD | Left / Right: a tap is half a slot, held it slides. Space fires (held: keeps firing). |
| PACIFY, the draft | Arrows move the cursor. Space sets down, Z takes back. 1-7 or Tab picks the kind. R fills the row, C clears. Enter launches. |
| PACIFY, the descent | Left / Right choose the leader, Space makes it fire. 1 Shift, 2 Drop, 3 Volley, 4 Break. |
| PACIFY by hand | Left / Right move the formation (a tap is half a slot). Space fires the nearest ready gun. Down or Up: Drop. 3 Volley, 4 Break. |
| ARCADE, in space | The arrows fly, Space fires. A depot: as PACIFY's draft. Called in: 1-4 buy one. Over a planet: as PACIFY by hand. |
| All | Esc: the menu (options, keys, leave). V: the picture another way (pixels, dots, letters). |
| Menus | Arrows and Enter; a digit goes to an item; Left / Right change a value; Esc goes back. |

On a phone (Termux, or the web page) the picture takes taps: its sides move and its middle fires; in a draft a
tap sets or takes an invader, and a tap on a kind's name picks it.

Every CLIo option works: `--style`, `--no-sound`, `--ascii`, `--glyphs safe`, `--width`, `--keys`,
`--get-picture`, `--get-motion` (`python incomers.py --help`).

**In the browser, without itch.io.** Unpack the `html5` zip and open its `index.html`: a double click is enough in
Chrome or Edge 137 and newer, Firefox 153 and newer, and Safari 27 and newer (it needs the internet, for Python).
In an older one serve the folder instead: `python -m http.server` in it, then `http://localhost:8000`.

## Change it

The game is data: `games/incomers/`.

| File | Holds |
| --- | --- |
| `invaders.json` | The kinds of incomer: sprite, hits, cost, fire, **skills** (`armor`, `bomb`, `dive`, `jam`, `split`, `mark`), what it drops. |
| `waves.json` | The waves: side (`hold` / `send`), formation, field, platform, budget and roster, pilot, rules of the beat, `view` (style, tint, scan lines, flip), `cover`, and `voyage` (the arcade's sectors, and planets among them). A story set is `"as"` a module, with its own words and view. |
| `sprites.json` | The pictures, as letters and a palette: 11×8 for a big window, 6×4 and 3×2 (`lod`) for smaller ones; `frames` are the steps. |
| `campaigns.json` | The story: its sets in order, each `"wave"` a module, with its own name, intro, `view`, `events` (what happens in it, and when), `formation_of` (the draft sent in an earlier set), and the words for a win and a loss. |
| `menus.json` | The console: Story, Simulator, Arcade, Test lab, Options (in CLIo's `terminal` look; `"look"` there changes it: `bar`, `line`, `cards`, `ring`, `wheel`). |
| `scenes.json` | The console scene (`wave_menu`: the menu, and the waves that play behind it), the story's scene (`campaign`), and what follows each wave. |
| `music.json` | The songs, as notes and instruments (written by `soundtrack/make.py`, below). |
| `sounds.json`, `texts.json`, `game.json` | Sounds, the words, the game's own settings, the hall of fame (`invaders.hall`), and the soundtracks (`music_sets`: which song plays when; `music_melody`: with how much of its melody, where a wave's own `melody` does not say). |

```
python incomers.py --edit          # the CLIo editor, a page in your browser: forms for all of it, a pixel editor
python incomers.py --check         # what the engine finds wrong
```

The editor has *Invaders* and *Waves* among its kinds, and *Sprites* opens the pixel editor. Its **Play** button
plays the game as edited. The rules are written up in CLIo's guide once built: `build/clio/docs/AUTHORING.md`,
"Waves of invaders".

## Build

```
python tools/build.py                                   # build/clio: CLIo + waves
python tools/build.py --test                            # the wave engine's tests and the game's
python tools/build.py --web dist/incomers-html5.zip     # the upload for itch.io (plays in the browser)
python tools/build.py --web dist/own.zip --player clio  # the same in CLIo's own terminal (docs/TERMINAL.md)
python tools/build.py --zip dist/incomers-desktop.zip   # engine + game + launcher, to unpack and play
```

```
python tools/hall.py KX7-M781-77R5-Z9CR ...             # players' codes into the game's hall of fame (or a text with
                                                        # codes in it: python tools/hall.py < comments.txt)
```

The songs come from `soundtrack/`: `python soundtrack/make.py --eigenchip PATH` writes `music.json` from the tunes, and
`--bake` the sound files the browser version carries (with ffmpeg). Neither is needed to build.

**Releasing** is as CLIo's: raise `"version"` in `games/incomers/game.json`, add a `## x.y.z` section to
`CHANGELOG.md`, and push the tag (`git tag -a vx.y.z -m "INCOMERS x.y.z" && git push origin vx.y.z`).
`.github/workflows/release.yml` then builds the game with CLIo, runs the tests, makes the GitHub release with that
section as its notes (or, where you have made the release by hand already, adds the zips to it and leaves your words
alone), and pushes both zips to itch.io with butler: channel `win-linux-mac` (unpack, `python
incomers.py`) and channel `html5` (played in the browser). It needs the itch.io project to exist (`ITCH_PROJECT` in
the workflow, now `eryxgames/incomers`; `WEB_PLAYER` beside it is the browser version's terminal) and the repository secret `BUTLER_API_KEY`; without the secret the itch.io
step is skipped, with a warning. From the Actions tab the workflow can be run by hand: its first step says whether
butler is set up (the secret is there, and itch.io takes it for the project), then it builds and tests and keeps the
zips, without releasing. What goes on the itch.io page, and how, is in `itch/PAGE.md`.

**itch.io**, by hand: make an HTML project, upload `incomers-html5.zip`, tick *This file will be played in the browser*
and, under embed options, *SharedArrayBuffer support*. `index.html` goes straight to the game; with `?edit` it
opens the editor on it. It is CLIo's own play page, so it behaves as CLIo's games do there.

## What is where

```
incomers.py                 the launcher
games/incomers/             the game (data only)
engine/invaders.py          the wave engine: a new kind of CLIo scene ("wave"), written to go into CLIo
engine/bricks.py            what stands between the two sides (a wave's cover)
engine/voyage.py            the way to a wave through space (the arcade)
engine/hall.py              the hall of fame: tables, letters, codes
engine/editor/web/term.mjs  CLIo's own terminal for a web page (docs/TERMINAL.md), of no game in particular
patches/clio-waves.patch    the lines that tell CLIo's loader, scenes, editor and guide about waves
patches/clio-music.patch    soundtracks: a player's choice of music, songs worked out in the background
patches/clio-terminal.patch the play page's switch between the two terminals, and its start from a disk
soundtrack/                 the tunes, what makes songs of them, and the browser's sound files (baked/)
tests/test_invaders.py      the wave engine's tests; test_voyage.py: cover and voyages; test_term.py: the terminal;
                            test_soundtracks.py: the music; test_hall.py: the hall of fame
tests/test_incomers.py      the game's: every wave can be won and lost, the pictures fit, it plays on the web page
tools/build.py              fetches CLIo at a pinned commit, adds the above, packs
.github/workflows/          the release: a tag builds, tests, and pushes to GitHub and itch.io
itch/                       the itch.io page: PAGE.md (field by field), page.html (its texts), SHARE.md (posts), pictures
tools/itch_art.py           draws the cover, banner, promo images and GIFs from the game (needs Pillow)
tools/hall.py               players' codes into the game's hall of fame
CHANGELOG.md                what each version brought (a release's notes are its section)
docs/DESIGN.md              the rules and the numbers behind them
docs/variants.png           the picture above
docs/TERMINAL.md            the two terminals of the play page, and how to take the new one into CLIo
```

When the engine's files and the patches are in CLIo itself, set `CLIO_HOME` to that checkout (or raise the pin
in `tools/build.py`) and this repository is the game folder and a packer.

**CLIo's optional libraries.** The game runs inside a whole CLIo, so CLIo Picture, CLIo Motion's C core and
Ballistic are found as in any CLIo game (`--get-picture`, `CLIO_PICTURE_LIB`, ...). A wave does not need them:
its picture is a few thousand pixels, drawn in Python in 0.5 to 3 ms a frame against a tick of 50 ms. They
start to matter if the game grows a first-person level, a vector display or a crowd of bodies.

## Licence

Apache-2.0 (see `LICENSE` and `NOTICE`), the music too. Copyright 2026 Dan Sandner.
