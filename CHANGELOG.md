# Changelog

Notable changes to INCOMERS. A tag `vX.Y.Z` with a section here is released by
`.github/workflows/release.yml` (GitHub, and itch.io).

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
