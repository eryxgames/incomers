# INCOMERS on itch.io

What to put where on the project's page, field by field, in the order itch.io's *Edit game* form asks for
it. The rich text (the description, the install instructions and the devlog post for the reveal) is in
[`page.html`](page.html): open it in a browser and copy each box into its field. The pictures are in this
folder; `python tools/itch_art.py` draws the cover, banner, embed image and GIFs again from the game.

## Edit game

| Field | Value |
| --- | --- |
| Title | `INCOMERS` |
| Project URL | `eryxgames.itch.io/incomers` (the release workflow's `ITCH_PROJECT` is `eryxgames/incomers`) |
| Short description or tagline | `An invaders game for the terminal, played from both sides. They're just incoming.` |
| Classification | Games |
| Kind of project | HTML |
| Release status | In development (*Prototype* is offered too, but players tend to read it as a concept rather than a game) |
| Pricing | No payments, or donations if you take them on CLIo |
| Uploads | Pushed by the release workflow; see *Uploads* below |
| Embed options | See *Embed options* below |
| Description | `page.html`, first box, with `hold.gif`, `pacify.gif` and `arcade.gif` put in where it says |
| Genre | Shooter |
| Tags (10 at most) | `Arcade`, `Shoot 'Em Up`, `Retro`, `ascii`, `Terminal`, `termux`, `Pixel Art`, `Sci-fi`, `Strategy`, `Short` |
| AI generation disclosure | Yes: AI assisted, in Code, Graphics, Sounds and Text (as CLIo's page says) |
| App store links | None |
| Custom noun | None |
| Download & install instructions | `page.html`, second box |
| Community | Comments |
| Visibility & access | Draft until a release has been pushed and played on the page, then Public |

**More information** (the *Metadata* part of the form, where it is offered): Inputs *Keyboard, Touchscreen*;
Languages *English*; Average session *A few minutes*; Code license *Apache License 2.0*; Links *GitHub*
(`https://github.com/eryxgames/incomers`) and *Homepage* (as on CLIo's page). Made with: *Python*, if the list
has it; CLIo is linked from the description.

## Uploads

The release workflow pushes them with butler, so nothing is uploaded by hand:

| Channel | Upload on itch.io | Set once |
| --- | --- | --- |
| `html5` | `incomers-html5.zip` | Tick **This file will be played in the browser** |
| `win-linux-mac` | `incomers-win-linux-mac.zip` | Nothing: butler marks it Windows, macOS and Linux from its channel's name |

A later push to a channel updates that same upload ("will update that file, once the build is processed", in
butler's documentation), so the *played in the browser* tick is set once, after the first push.

## Embed options

| Option | Value |
| --- | --- |
| Viewport dimensions | 960 × 600 (more width gives bigger sprites; fullscreen gives the biggest) |
| Automatically start on page load | Off (the first start fetches Python for the web, a few megabytes) |
| Fullscreen button | On |
| Mobile friendly | On, orientation Landscape |
| Enable scrollbars | Off |
| **SharedArrayBuffer support** | **On** - the game needs it, as CLIo's page does |

## Pictures

| Where | File | Size |
| --- | --- | --- |
| Cover image (Edit game) | `cover.png`, or `posts/incomers-cover-630x500.png` (the trooper) | 630 × 500, itch.io's recommended size |
| Screenshots (Edit game), in this order | `screenshots/`: 01, 08, 02, 03, 09, 04, 05, 06, 07 (a side each early on) | 1920 × 1080 each |
| Banner (Edit theme → Banner) | `banner.png` | 960 × 280 |
| Background of the *Run game* panel (Edit theme, the embed's background image) | `embed.png` | 640 × 360 |
| In the description | `hold.gif`, `pacify.gif`, `arcade.gif` | 640 × 360 |
| Devlog post | `banner.png` as its cover, `arcade.gif` in the text | |
| Social media image (Metadata → Promo images) | `posts/incomers-social-1200x630.png` (the trooper), or `social.png` (the incomers alone) | 1200 × 630, the size links are shown at (1.91:1) |
| Favicon (Metadata → Promo images) | `favicon.png` | 256 × 256, on a grid of 16, so exact at 32 and 16 |
| Wide cover (Metadata → Promo images) | `wide.png` | 2100 × 900, 21:9; no words in it, as itch.io lays the logo over it |
| Logo (Metadata → Promo images) | `logo.png` | 1176 × 264, transparent, with a dark edge |

Posts for elsewhere are in `SHARE.md`.

The screenshots are the web build in Chrome at 1920 × 1080, the size where the 11 × 8 sprites are drawn:

1. **HOLD 3: On rails**: the full formation, a diver breaking off, jammer scan lines on the picture.
2. **The console**: the IN/CO menu over a wave that plays itself.
3. **The requisition**: PACIFY 3's draft, the Carrier picked, its words under the roster.
4. **PACIFY by hand**: the formation from behind, a marked gun, a kill.
5. **HOLD 2: Cover**: the Rapid trigger on, a kill, a pickup falling.
6. **Story, set 1**: the column seen from behind, the leader marked.
7. **The green tube**: HOLD 1 in green with scan lines.
8. **ARCADE, the belt**: ten incomers under way, one more to fetch, rocks ahead.
9. **ARCADE, the outpost**: the first planet of the long run, its gun behind bunkers.

itch.io no longer reliably animates GIFs among the screenshots, so the GIFs go in the description (as CLIo's
page has them).

## Theme (Edit theme)

The game's own colours: background `#06080c`, the page's inner background `#0b0b10`, text `#d6ecff`,
links `#40c8ff` (the platform), buttons `#ffd84a` (the draft's cursor). A monospaced font if the theme's
list has one.

## Which terminal the browser version uses

`tools/build.py --web` packs xterm.js unless it is told `--player clio`: CLIo's own terminal, where a key held down moves
the platform at once instead of after the system's repeat delay. It has been
tried in Chrome, Firefox and WebKit on a computer, not on a phone yet: try it there before choosing it. The release workflow has the choice at its top (`WEB_PLAYER`, now `xterm`).

## The reveal, in order

1. The project exists, restricted. Its fields as above.
2. Push the tag (`git tag -a v0.5.0 -m "INCOMERS 0.5.0" && git push origin v0.5.0`), or make the release on GitHub by
   hand: the workflow then tests, puts the zips on the GitHub release, and pushes both channels to itch.io.
3. On itch.io: see that *played in the browser* is ticked on the html5 upload and the embed options are set, add the
   pictures and the description, and play it on the page once, with sound.
4. Set *Visibility & access* to **Public**.
5. Post the devlog (`page.html`, third box). A post made while the page is restricted is seen by nobody.
