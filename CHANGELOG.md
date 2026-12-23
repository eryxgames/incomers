# Changelog

Notable changes to INCOMERS. A tag `vX.Y.Z` with a section here is released by
`.github/workflows/release.yml` (GitHub, and itch.io).

## 0.6.0 - 2026-12-23

A hall of fame, and buttons that can be pressed.

- **Hall of fame**: a table for both arcade runs and all six modules. Three letters for whoever comes in, your own or
  ones that IN/CO picks. The house is in it already, and there is room for a first run.
- **Codes**: every run in it has one, such as `KX7-M781-77R5-Z9CR`. Give it to somebody (C copies it) and put in
  theirs (E): they stand in your table as guests. `tools/hall.py` puts codes into the game itself, for everyone.
- **What you chose stays**: scores, the story's progress, the soundtrack and the picture are there on the next visit.
  Until now a browser forgot them all when the page was closed.
- **The buttons after a game in the browser work.** With xterm.js they lay under an invisible layer of the terminal and
  took no click. *Play again* also takes Enter now. In place of *All games* and *Back*, which led nowhere here, there is
  a way into the editor.
- For the itch.io page: a social image, a wide cover, an icon and a logo (`tools/itch_art.py promo`), and pictures
  and texts for sharing (`itch/posts/`, `itch/SHARE.md`).

## 0.5.0 - 2026-12-23

A longer way through space, and music to go there with.

- **ARCADE: The long way.** Seven sectors and three planets, about five minutes, beside the short run, which stays as
  it was. On the way: belts of rock with a gap in them, swarms, a home fleet; an outpost with one sleepy gun, and a
  relay station behind a wall. Whoever lands on a planet comes back up when it is pacified, and somebody from there
  comes along. All four ways to grow work in it (*Test lab -> Arcade: to grow*). Arcade has its own place in the
  console now.
- **Soundtracks**, seven of them (*Options -> Soundtrack*, and *Listen to* plays a part in the menu): Legion (an
  orchestra with a choir; the game's own), Incoming (guitars and an orchestra), Machine (industrial, acid), Cartridge
  (the plain chip), Classics (Grieg, Wagner, Dies irae), the House band (CLIo's composer) and As before. The music
  follows the game: a wave, its last stretch, the way through space, a planet. Written with eigenchip from the tunes in
  `soundtrack/tunes/`, played by CLIo's synthesiser. Under music the formation's march is quieter.
- **The melody comes nearer as you go.** Every song has three versions: without its lead, which is darker; with it far
  off; with it in front. The first modules and the first leg of the long way are without, the last ones have it.
  *Options -> Melody* sets one of them for everything.
- **The browser version opens from a disk**: a double click on `index.html`, in a browser of 2025 or newer (Chrome or
  Edge 137) or late 2026 (Firefox 153, Safari 27). It fetches a song when it is wanted, not all of them at the start.
- The last incomer over a planet keeps to its orders. It used to go rogue there and end the run by itself.
- A run won with nobody left alive no longer stops the game with an error.
- The release workflow fills in a GitHub release that was made by hand, instead of failing on it: it adds the zips, and
  writes the notes only where there are none.
- In the engine: a planet may stand anywhere among a voyage's sectors; `music_sets` in a game's `game.json`,
  and `melody` in a wave; songs are rendered beside the game, so a first play no longer holds a frame up (`patches/clio-music.patch`).

## 0.4.0 - 2026-12-22

Two ideas on trial, in variants to compare, and a terminal of its own for the browser. The console has a
**Test lab** for them: choose a variant, play it, choose another; the picture behind the menu shows a cover at once.

- **Cover, a trial.** A thin band of bricks between the platform and the incomers, that shots from both sides,
  bombs, rogues and a formation coming down take apart. Under a whole roof the platform is safe and cannot fire: a
  hole is open for both. Five of them (*Test lab -> Cover*), on any module: Bunkers, Wall, City (houses fall when
  half gone, and count), Mending wall (a hole lasts eight seconds) and Convoy (blocks that move). The pilots know
  it: they leave shots alone that it stops, open a way when there is none, and hide while the gun is hot.
- **Arcade, a trial.** One incomer sets out through three sectors of space - rocks, mines, pickets that fire, drones
  that hunt - and takes others along to a planet, where an ace waits behind a city. Four ways to grow (*Test lab ->
  Arcade: to grow*) on one and the same course: Depots (cores buy a formation between sectors), Call in (1-4 buy
  one at once), Docking (touch a stray and it joins on that side) and Gates (fly through the one you want).
- **CLIo's own terminal for the browser, a trial** (`docs/TERMINAL.md`). Keys held and let go are told as such, so
  the platform slides at once and stops at once; blocks and dots are exact at any size; a tube, a gamepad, fingers
  held on the picture; nothing fetched from a CDN but Python. Where the browser can, the page also plays in another
  site's frame with no special headers. The page keeps xterm.js unless asked (`?term=clio`, or
  `tools/build.py --web ZIP --player clio`).
- The editor has forms for a wave's cover and its voyage, and the rocks and drones are sprites like the rest.
- Built on CLIo's main of 2026-12-18 (`22894e7`).

## 0.3.0 - 2026-12-18

- **The story is one file.** `games/incomers/campaigns.json` holds the recruit set: its sets in
  order, each the module it is, with its own name, intro, view, events and the words said when
  it is won or lost. The console's *Story* says how far you are ("set 2 of 3").
- **PACIFY by hand, a trial** (*Options -> PACIFY led -> By hand*). The arrows move the whole
  formation, as the platform is moved in HOLD; it comes on a little every beat; Space fires the
  gun that is ready nearest over the platform; Down (or Up) brings it on a rank. A step aside
  lets a shot through between two columns. The modules have a larger requisition that way.
- **Things happen in a set.** In set 2 the feed is "corrected" when your first incomer is
  through: the picture turns over. A locked gun shows red; scan lines run while a jammer lives.
- **What is said between screens is seen.** A set passed or failed, a module won: the line is
  now on the next screen, over the next set's intro or along the top of the menu. It used to be
  written to the text screen hidden behind them.
- The simulator's list says the best score of each module.
- The pilots no longer walk to and fro past what they aim at (the sniper and the camper are
  sharper for it).
- Releases as CLIo's: a tag builds the game with its engine, tests it, and pushes it to GitHub
  and itch.io. Run by hand, the workflow says whether butler is set up for itch.io. Built on
  CLIo's main of 2026-12-11.
- The itch.io page, ready to fill in: `itch/PAGE.md` field by field, the description, install
  instructions and first devlog post, seven screenshots, the cover, banner and two GIFs
  (`tools/itch_art.py` draws those from the game).

## 0.2.0 - 2026-12-08

- The console is a menu over a wave that plays itself: Story, Simulator, Options.
- The picture in half blocks, braille dots or letters; on a green, amber or white tube; with
  scan lines. V changes it in a wave.
- PACIFY seen from behind (`flip`): your formation at the foot of the screen, going up.
- A story of three sets; the formation you send in the second is the one you hold in the third.

## 0.1.0 - 2026-12-06

- The prototype: HOLD and PACIFY, six modules, seven kinds of incomer, two platforms, three
  pilots, on CLIo with a wave engine written for it.
