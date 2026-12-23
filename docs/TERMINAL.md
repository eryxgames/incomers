# CLIo's own terminal for the browser (on trial)

The play page can show a CLIo game in either of two terminals:

| | `?term=xterm` (as before) | `?term=clio` (on trial) |
| --- | --- | --- |
| What it is | xterm.js with its fit and WebGL add-ons | `engine/editor/web/term.mjs`, one file, no dependencies |
| Where it comes from | jsDelivr | the game's own folder |
| A key held down | repeats after the system's delay | pressed, held and let go, told as such |
| Blocks and braille | drawn as glyphs | drawn as parts of a cell, whole at any size |
| A tube (scan lines, glow, curved glass) | no | `?crt=1` |
| A gamepad | no | yes |
| Selecting text, right-to-left scripts, characters two cells wide | yes | no |

It is no fork of the engine: the engine writes the same escape sequences and reads the same keys. What makes
the difference for a game in real time is the
[kitty keyboard protocol](https://sw.kovidgoyal.net/kitty/keyboard-protocol/): `engine/keys.py` asks every
terminal for it, and this one answers.

## Trying it

```
python tools/build.py --web dist/web.zip                     xterm.js, as before
python tools/build.py --web dist/web-own.zip --player clio   CLIo's own by default
```

Either page takes the other with `?term=clio` or `?term=xterm` in its address. More to add:

| | |
| --- | --- |
| `crt=1` | a tube |
| `dots=solid` | braille as full pixels (it looks like blocks twice as fine) |
| `renderer=plain` | without WebGL (it falls back to this by itself where there is none) |
| `keys=messages` | nothing shared between the page and Python: see below |

## In somebody else's page

A game that waits for a key needs either memory shared between the page and Python's worker (the page must be
cross-origin isolated: itch.io's *SharedArrayBuffer support*) or a browser that can put Python aside while it waits
(JSPI). Where the page is in a frame that is not isolated, and the browser has JSPI, the keys go as messages by
themselves. So a page of your own can simply have

```html
<iframe src="https://…/engine/editor/web/play.html?game=incomers&term=clio" width="960" height="600"
        allow="autoplay; gamepad; fullscreen" title="INCOMERS"></iframe>
```

with no headers and no service worker. A browser with neither still gets the button for a tab of its own.

## From a disk

A page opened by a double click may fetch nothing, not even the files beside it. The html5 zip has a `local.js` at its
top with all of them in one plain script, and the page goes on from there: the worker as a `data:` address, the keys as
messages, the songs through an `<audio>` element. So it needs a browser with JSPI, and the internet for Python itself.

| | From itch.io, or a server | From a disk, or a frame with no headers |
| --- | --- | --- |
| Chrome, Edge | yes | 137 and newer |
| Firefox | yes | 153 and newer |
| Safari | yes | 27 and newer |

Tried here in Chrome 158 and Firefox 162, in all four places, and in WebKitGTK 2.52 from a server. Not on a phone, and
not in Safari itself.

## Into CLIo

`engine/editor/web/term.mjs`, `tests/test_term.py`, this file, and `patches/clio-terminal.patch` (the switch in
`play.mjs`, the messages in `play.js`) are of no game in particular. In a CLIo checkout:

```
git apply path/to/incomers/patches/clio-terminal.patch
cp path/to/incomers/engine/editor/web/term.mjs engine/editor/web/
cp path/to/incomers/tests/test_term.py tests/
python -m engine.editor.hosted          # the manifest of the files the page fetches
python -m unittest tests.test_term tests.test_web
```

The page keeps xterm.js until it is asked for the other, so nothing changes for a game already up.
