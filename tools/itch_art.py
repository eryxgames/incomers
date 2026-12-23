#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Pictures for the itch.io page, drawn from the game itself: its sprites, the engine's title font, and frames
of waves played by the engine.

    python tools/itch_art.py                 all of them, into itch/
    python tools/itch_art.py cover gif       some of them (cover, embed, banner, gif; "gif arcade": that one)

    itch/cover.png        630 x 500   the cover (itch.io's recommended size): the title over a formation
    itch/embed.png        640 x 360   behind the "Run game" button of the page's game frame
    itch/banner.png       960 x 280   the page's header image
    itch/hold.gif         640 x 360   HOLD 2 played by a pilot (for the description)
    itch/pacify.gif       640 x 360   PACIFY 2 by hand, seen from behind (for the description)
    itch/arcade.gif       640 x 360   ARCADE, a sector of the long way (for the description and the devlog)

Every pixel is one of the game's: a sprite's pixel is 5 by 5 of the picture's (4 by 4 in the GIFs, where the
picture is the engine's own, cell for cell, as half blocks show it). Needs Pillow (pip install pillow), and
the engine as tools/build.py puts it together.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "itch")
sys.path.insert(0, os.path.join(ROOT, "tools"))

try:
    from PIL import Image
except ImportError:                                      # pragma: no cover
    raise SystemExit("Pillow is needed: pip install pillow")


def engine():
    import build
    home = build.home()
    if home not in sys.path:
        sys.path.insert(0, home)
    build.put_game(home)
    from engine import banner, invaders
    from engine.data import GameData
    return banner, invaders, GameData(os.path.join(home, "games", "incomers"))


def rgb(c):
    if isinstance(c, (tuple, list)):
        return tuple(c[:3])
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    """A picture of ``w`` by ``h`` of the game's pixels, each ``px`` by ``px`` of the image's."""

    def __init__(self, w, h, px, sky):
        self.w, self.h, self.px = w, h, px
        self.img = Image.new("RGB", (w * px, h * px), sky)

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h and c is not None:
            p = self.px
            self.img.paste(rgb(c), (x * p, y * p, x * p + p, y * p + p))

    def stamp(self, rows, x0, y0):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c is not None:
                    self.dot(x0 + x, y0 + y, c)

    def stars(self, colour, every=70, seed=12345):
        for i in range(self.w * self.h // every):
            n = (i * 2654435761 + seed) & 0xffffffff
            self.dot(n % self.w, (n >> 8) % self.h, colour)

    def text(self, bits, x0, y0, colours, scale=1):
        for y, row in enumerate(bits):
            c = colours[y % len(colours)] if isinstance(colours, list) else colours
            for x, on in enumerate(row):
                if on:
                    for dy in range(scale):
                        for dx in range(scale):
                            self.dot(x0 + x * scale + dx, y0 + y * scale + dy, c)


def sprite_frames(invaders, data, kind=None, name=None, size=0):
    """A sprite's drawings of one size (0: the largest): its frames, rows of colours."""
    spec = data.sprites.get(name or data.invaders[kind]["sprite"])
    versions = invaders._versions(spec)
    return versions[min(size, len(versions) - 1)][2]


# The formation of the cover, as the first sketch of the game had it: a staircase that is closing in.
COVER_RANKS = ["jggccggj", "gbgmmgbg", ".dgsggsg", "...gsgdg", "......gg"]
LETTERS = {"g": "grunt", "s": "shield", "b": "bomber", "d": "diver", "j": "jammer", "c": "carrier", "m": "marker"}


def title(banner, scale):
    bits = banner.line_bitmap("INCOMERS")
    ramp = banner.ramp(banner.PALETTES["ice"][0], len(bits) * scale)
    return bits, [ramp[y] for y in range(len(bits) * scale)]


def cover(banner, invaders, data):
    cv = Canvas(126, 100, 5, (6, 8, 12))
    cv.stars((28, 34, 48))
    bits, ramp = title(banner, 2)
    for y, row in enumerate(bits):                       # the title, two of its pixels a pixel of the font
        for x, on in enumerate(row):
            if on:
                for dy in range(2):
                    for dx in range(2):
                        cv.dot(18 + x * 2 + dx, 5 + y * 2 + dy, ramp[y * 2 + dy])
    cv.text(banner.line_bitmap("THEY'RE JUST INCOMING."), 7, 23, (138, 148, 166))
    for r, rank in enumerate(COVER_RANKS):
        for c, ch in enumerate(rank):
            if ch in LETTERS:
                frames = sprite_frames(invaders, data, LETTERS[ch])
                cv.stamp(frames[(r + c) % len(frames)], 8 + c * 14, 33 + r * 10)
    ship = sprite_frames(invaders, data, name="platform_ship")[0]
    cv.stamp(ship, 54, 90)
    for y in (82, 83):                                   # its shot, on the way up
        cv.dot(59, y, (255, 255, 240))
    for y in (75, 76):                                   # and a bomb coming down
        cv.dot(98, y, (255, 216, 74))
    for x in range(0, 126, 3):
        cv.dot(x, 87, (90, 31, 36))                      # the line they must not cross
    for x in range(126):
        cv.dot(x, 99, (57, 66, 79))
    return cv.img


def banner_img(banner, invaders, data):
    cv = Canvas(192, 56, 5, (6, 8, 12))
    cv.stars((28, 34, 48), every=60)
    kinds = ["jammer", "grunt", "bomber", "grunt", "marker", "grunt", "diver", "grunt", "carrier", "grunt", "shield",
             "grunt", "jammer", "grunt", "bomber", "grunt", "marker", "grunt", "diver", "grunt", "carrier"]
    for i, k in enumerate(kinds):                        # a rank of them marching over it, in their smaller drawings
        frames = sprite_frames(invaders, data, k, size=1)
        cv.stamp(frames[i % len(frames)], 2 + i * 9, 3)
    bits, ramp = title(banner, 3)
    for y, row in enumerate(bits):
        for x, on in enumerate(row):
            if on:
                for dy in range(3):
                    for dx in range(3):
                        cv.dot(28 + x * 3 + dx, 13 + y * 3 + dy, ramp[y * 3 + dy])
    cv.text(banner.line_bitmap("THEY'RE JUST INCOMING."), 40, 39, (138, 148, 166))
    for x in range(0, 192, 3):
        cv.dot(x, 52, (90, 31, 36))
    return cv.img


def frame_of(invaders, stage, data, cols=160, rows=45):
    """The engine's picture of a wave now, as half blocks show it: a pixel a half cell."""
    view = invaders.View(stage, data)
    cells = view.pixels(cols, rows, stage.tick // 3)
    img = Image.new("RGB", (cols, rows * 2))
    put = img.putpixel
    for r, row in enumerate(cells):
        for x, (_, top, bot) in enumerate(row):
            put((x, 2 * r), rgb(top))
            put((x, 2 * r + 1), rgb(bot))
    return img


def embed(invaders, data):
    st = invaders.make(data, "h3")
    st.paused = None
    invaders.autoplay(st, "ace", data, ticks=30)
    return frame_of(invaders, st, data).resize((640, 360), Image.NEAREST)


def by_hand(st, FP):
    """Lead a formation by hand: a step aside from a shot coming at the middle of a column, a shot from the
    nearest gun when the platform is under it (as tests/test_incomers.py leads it)."""
    from engine.realtime import Controls  # noqa: F401  (imported for the caller's sake)
    formed, low = st.formed(), st.exposed()
    if not formed:
        return []
    for sh in st.shots:
        if sh.owner != "platform":
            continue
        rel, u = (sh.x - st.ox) % FP, low.get((sh.x - st.ox) // FP)
        if u is None or not (96 <= rel < 160) or sh.y - (u.y + FP) > FP * 5 // 2 or sh.y < u.y:
            continue
        left, right = min(x.c for x in formed) * FP + st.ox, (max(x.c for x in formed) + 1) * FP + st.ox
        for way in ((1, -1) if st.tick % 2 else (-1, 1)):
            if (way > 0 and right + st.step_x <= st.W * FP) or (way < 0 and left - st.step_x >= 0):
                return ["right" if way > 0 else "left"]
    g = st.gun()
    return ["space"] if g is not None and abs(st.plat.cx - g.cx) <= FP * 0.45 else []


def gif(invaders, data, path, stage, step, seconds=9.0, every=2):
    """A GIF of a wave played ``seconds`` by ``step(stage)``: a frame every ``every`` ticks."""
    frames = []
    ticks = int(seconds * stage.rate)
    for t in range(ticks):
        step(stage)
        if t % every == 0:
            frames.append(frame_of(invaders, stage, data).resize((640, 360), Image.NEAREST))
        if stage.over:
            break
    colours = set()
    for f in frames:
        colours.update(c for _, c in f.getcolors(1 << 16) or [])
    pal = Image.new("P", (1, 1))
    flat = [v for c in sorted(colours)[:256] for v in c]
    pal.putpalette(flat + [0] * (768 - len(flat)))
    quant = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    quant[0].save(path, save_all=True, append_images=quant[1:], duration=int(1000 * every / stage.rate), loop=0,
                  optimize=False, disposal=1)
    return len(frames), len(colours)


ARCADE = (0, 84, 15.0)                                     # the sector (from 0), its tick to start at, and for how long


def gifs(invaders, data, which=("hold", "pacify", "arcade")):
    from engine.realtime import Controls
    out = []
    if "hold" in which:
        st = invaders.make(data, "h2")
        st.paused = None
        pilot = invaders.Pilot(st, invaders.profile_of(data, "ace"))
        out.append(("hold.gif",) + gif(invaders, data, os.path.join(OUT, "hold.gif"), st, lambda s: s.fly(pilot),
                                       seconds=10.0))
    if "pacify" in which:
        st = invaders.make(data, "p2", lead="direct", view={"flip": True})
        st.paused = None
        st.draft = {}
        for r, row in enumerate(["gggggggg", "gmggggmg", "gggggggg", "gggg"]):
            for c, ch in enumerate(row):
                st.place(c, r, st.legend[ch], quiet=True)
        st.launch()
        out.append(("pacify.gif",) + gif(invaders, data, os.path.join(OUT, "pacify.gif"), st,
                                         lambda s: s.step(Controls(s.tick, (), by_hand(s, invaders.FP)))))
    if "arcade" in which:
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        from test_incomers import flier                  # (the plain way through space of the game's tests)

        def fly(s):
            keys, held = flier(s)
            s.step(Controls(s.tick, held, keys))
        st = invaders.make(data, "arcade_long", recruit="docking", exact=True)
        st.paused = None
        while not st.result and not (st.phase == "fly" and st.sector == ARCADE[0] and st.at >= ARCADE[1]):
            fly(st)
        out.append(("arcade.gif",) + gif(invaders, data, os.path.join(OUT, "arcade.gif"), st, fly, seconds=ARCADE[2]))
    return out


def main(argv):
    which = set(argv) or {"cover", "embed", "banner", "gif"}
    os.makedirs(OUT, exist_ok=True)
    banner, invaders, data = engine()
    made = []
    if "cover" in which:
        cover(banner, invaders, data).save(os.path.join(OUT, "cover.png"))
        made.append("cover.png")
    if "embed" in which:
        embed(invaders, data).save(os.path.join(OUT, "embed.png"))
        made.append("embed.png")
    if "banner" in which:
        banner_img(banner, invaders, data).save(os.path.join(OUT, "banner.png"))
        made.append("banner.png")
    if "gif" in which:
        only = [w for w in ("hold", "pacify", "arcade") if w in which] or ("hold", "pacify", "arcade")
        for name, n, colours in gifs(invaders, data, only):
            made.append("%s (%d frames, %d colours)" % (name, n, colours))
    for m in made:
        path = os.path.join(OUT, m.split(" ")[0])
        print("itch/%s  %d kB" % (m, os.path.getsize(path) // 1024))


if __name__ == "__main__":
    main(sys.argv[1:])
