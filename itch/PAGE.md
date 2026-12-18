# INCOMERS on itch.io

What to put where on the project's page, field by field, in the order itch.io's *Edit game* form asks for
it. The rich text (the description, the install instructions and the first devlog post) is in
[`page.html`](page.html): open it in a browser and copy each box into its field. The pictures are in this
folder; `python tools/itch_art.py` draws the cover, banner, embed image and GIFs again from the game.

## Edit game

| Field | Value |
| --- | --- |
| Title | `INCOMERS` |
| Project URL | `eryxgames.itch.io/incomers` (the release workflow's `ITCH_PROJECT` is `eryxgames/incomers`) |
| Short description or tagline | `An invaders game for the terminal, played from both sides: hold the platform, or send the incomers.` |
| Classification | Games |
| Kind of project | HTML |
| Release status | In development (*Prototype* is offered too, but players tend to read it as a concept rather than a game) |
| Pricing | No payments, or donations if you take them on CLIo |
| Uploads | Pushed by the release workflow; see *Uploads* below |
| Embed options | See *Embed options* below |
| Description | `page.html`, first box, with `hold.gif` and `pacify.gif` put in where it says |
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
| Cover image (Edit game) | `cover.png` | 630 × 500, itch.io's recommended size |
| Screenshots (Edit game), in this order | `screenshots/01-hold-on-rails.png` … `07-green-tube.png` | 1920 × 1080 each |
| Banner (Edit theme → Banner) | `banner.png` | 960 × 280 |
| Background of the *Run game* panel (Edit theme, the embed's background image) | `embed.png` | 640 × 360 |
| In the description | `hold.gif`, `pacify.gif` | 640 × 360 |
| Devlog post's cover | `banner.png` | |

The screenshots are the web build in Chrome at 1920 × 1080, the size where the 11 × 8 sprites are drawn:

1. **HOLD 3: On rails**: the full formation, a diver breaking off, jammer scan lines on the picture.
2. **The console**: the IN/CO menu over a wave that plays itself.
3. **The requisition**: PACIFY 3's draft, the Carrier picked, its words under the roster.
4. **PACIFY by hand**: the formation from behind, a marked gun, a kill.
5. **HOLD 2: Cover**: the Rapid trigger on, a kill, a pickup falling.
6. **Story, set 1**: the column seen from behind, the leader marked.
7. **The green tube**: HOLD 1 in green with scan lines.

itch.io no longer reliably animates GIFs among the screenshots, so the GIFs go in the description (as CLIo's
page has them).

## Theme (Edit theme)

The game's own colours: background `#06080c`, the page's inner background `#0b0b10`, text `#d6ecff`,
links `#40c8ff` (the platform), buttons `#ffd84a` (the draft's cursor). A monospaced font if the theme's
list has one.

## The first release, in order

1. Create the project with the fields above, as a **Draft**, and set its URL to `eryxgames.itch.io/incomers`.
2. Check butler: on GitHub, Actions → Release → *Run workflow*. Its first step says whether `BUTLER_API_KEY` is
   set and whether itch.io takes it for `eryxgames/incomers`.
3. Push the tag: `git tag -a v0.3.0 -m "INCOMERS 0.3.0" && git push origin v0.3.0`. The workflow tests, makes
   the GitHub release and pushes both channels.
4. On itch.io: tick *played in the browser* on the html5 upload, set the embed options, add the pictures and
   the description, and play it on the page.
5. Make it Public, and post the devlog (`page.html`, third box).
