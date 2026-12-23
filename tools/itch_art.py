#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Pictures for the itch.io page, drawn from the game itself: its sprites, the engine's title font, and frames
of waves played by the engine.

    python tools/itch_art.py                 all of them, into itch/
    python tools/itch_art.py cover gif       some of them (cover, embed, banner, promo, gif; "gif arcade": that one)

    itch/cover.png        630 x 500   the cover (itch.io's recommended size): the title over a formation
    itch/embed.png        640 x 360   behind the "Run game" button of the page's game frame
    itch/banner.png       960 x 280   the page's header image
    itch/social.png      1200 x 630   what a link to the page shows elsewhere (Metadata -> Promo images, with the next three)
    itch/favicon.png      256 x 256   the browser's icon: one of them, 16 pixels wide, so it is exact at 32 and 16 too
    itch/wide.png        2100 x 900   21:9, for a feature on itch.io's front page: no words in it, the logo is laid over it
    itch/logo.png        1176 x 264   the title alone, transparent, with a dark edge: legible on black and on white
    itch/hold.gif         640 x 360   HOLD 2 played by a pilot (for the description)
    itch/pacify.gif       640 x 360   PACIFY 2 by hand, seen from behind (for the description)
    itch/arcade.gif       640 x 360   ARCADE, a sector of the long way (for the description and the devlog)

Every pixel is one of the game's: a sprite's pixel is 5 by 5 of the picture's (4 by 4 in the GIFs, where the
picture is the engine's own, cell for cell, as half blocks show it). Needs Pillow (pip install pillow), and
the engine as tools/build.py puts it together.
"""
from __future__ import annotations

import os
import random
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

    def scattered(self, every=80, seed=5):
        """Stars without a pattern, some brighter: for a large sky."""
        rng = random.Random(seed)
        for _ in range(self.w * self.h // every):
            self.dot(rng.randrange(self.w), rng.randrange(self.h), rng.choice(((22, 27, 38), (28, 34, 48), (28, 34, 48), (52, 62, 84))))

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


def dim(c, by):
    return None if c is None else tuple(int(v * by + s * (1 - by)) for v, s in zip(rgb(c), (6, 8, 12)))


def planet(cv, top, radius, lit=(64, 200, 255)):
    """The top of a planet, over the whole width: a lit rim, dark under it."""
    cx, rng = cv.w / 2.0, random.Random(3)
    rough = {(x, y) for x in range(cv.w // 3 + 1) for y in range(cv.h // 2 + 1) if rng.random() < 0.1}
    for x in range(cv.w):
        y0 = int(round(top + radius - (radius * radius - (x + 0.5 - cx) ** 2) ** 0.5))
        for y in range(max(0, y0), cv.h):
            deep = y - y0
            cv.dot(x, y, dim(lit, 0.9 if deep == 0 else 0.42 if deep == 1 else 0.24 if deep < 4 else 0.19 if (x // 3, y // 2) in rough else 0.13))


def ranks(cv, invaders, data, rows):
    """Ranks of them, the far ones small and dark: ``(letters, x, y, pitch, scale, light)`` each; scale 0 is their
    small drawing."""
    for r, (letters, x0, y, pitch, scale, light) in enumerate(rows):
        for c, ch in enumerate(letters):
            if ch not in LETTERS:
                continue
            frames = sprite_frames(invaders, data, LETTERS[ch], size=0 if scale else 1)
            for yy, row in enumerate(frames[(r + c) % len(frames)]):
                for xx, colour in enumerate(row):
                    for dy in range(max(1, scale)):
                        for dx in range(max(1, scale)):
                            cv.dot(x0 + c * pitch + xx * max(1, scale) + dx, y + yy * max(1, scale) + dy, dim(colour, light))


def ship_at(cv, invaders, data, x, y, scale):
    ship = sprite_frames(invaders, data, name="platform_ship")[0]
    for yy, row in enumerate(ship):
        for xx, colour in enumerate(row):
            for dy in range(scale):
                for dx in range(scale):
                    cv.dot(x + xx * scale + dx, y + yy * scale + dy, colour)


def shot(cv, x, y, colour, w=2, h=5):
    for dy in range(h):
        for dx in range(w):
            cv.dot(x + dx, y + dy, colour)


def social(banner, invaders, data):
    cv = Canvas(240, 126, 5, (6, 8, 12))
    cv.scattered()
    bits, ramp = title(banner, 4)
    cv.text(bits, 30, 8, [ramp[y * 4 + 1] for y in range(len(bits))], 4)
    cv.text(banner.line_bitmap("THEY'RE JUST INCOMING."), 64, 42, (138, 148, 166))
    ranks(cv, invaders, data, [("gmgbgmgjgcgmgbgmgjgcgmg", 7, 53, 10, 0, 0.55), ("jggbgmcggsgbgj", 13, 63, 16, 1, 0.8),
                               ("..gsdgjg", 16, 76, 27, 2, 1.0)])
    planet(cv, 113, 520)
    ship_at(cv, invaders, data, 30, 101, 2)
    shot(cv, 40, 91, (255, 255, 240))
    shot(cv, 40, 80, (255, 255, 240))
    shot(cv, 171, 97, (255, 216, 74))
    return cv.img


def wide(banner, invaders, data):
    cv = Canvas(350, 150, 6, (6, 8, 12))
    cv.scattered()
    ranks(cv, invaders, data, [("gmgbgsgjgcgdgmgbgsgjgcgdgmgbgsgjgc", 6, 10, 10, 0, 0.4), (".gsgmgbgjgcgsgdgmgbgsgjgcgdgmgbgsg", 6, 21, 10, 0, 0.5),
                               ("....jgbgmgcgsgdgjgbgmg", 9, 33, 15, 1, 0.68), ("........gdgsgjgbgmgcgs", 9, 45, 15, 1, 0.8),
                               ("......gsjgbg", 9, 59, 28, 2, 0.92), (".........gdg", 9, 79, 28, 2, 1.0)])
    planet(cv, 126, 800)
    ship_at(cv, invaders, data, 76, 112, 2)
    for y in (100, 84, 66):
        shot(cv, 86, y, (255, 255, 240))
    for x, y in ((205, 84), (300, 104), (244, 108)):
        shot(cv, x, y, (255, 216, 74))
    return cv.img


def favicon(invaders, data):
    cv = Canvas(16, 16, 16, (6, 8, 12))
    cv.stamp(sprite_frames(invaders, data, "grunt")[0], 2, 3)
    for x in range(1, 16, 3):
        cv.dot(x, 13, (150, 48, 54))                     # the line they are about to cross
    return cv.img


def logo(banner, invaders, data):
    """The title, a dark edge round it: seen on white by the edge, on black by itself."""
    px = 24
    bits = banner.line_bitmap("INCOMERS")
    ramp = banner.ramp(banner.PALETTES["ice"][0], len(bits))
    w, h = len(bits[0]) + 4, len(bits) + 4
    dots = {(2 + x, 2 + y): rgb(ramp[y]) for y, row in enumerate(bits) for x, on in enumerate(row) if on}
    img = Image.new("RGBA", (w * px, h * px), (0, 0, 0, 0))
    edge = px // 2
    # the edge goes through the letters too: what is open in them (C, O) would else be as white as they are, on white
    word, start = [any(row[x] for row in bits) for x in range(len(bits[0]))] + [False], None
    under = set(dots)
    for x, on in enumerate(word):
        if on and start is None:
            start = x
        elif not on and start is not None:
            for y, row in enumerate(bits):
                lit = [i for i in range(start, x) if row[i]]
                under |= {(2 + i, 2 + y) for i in range(min(lit), max(lit) + 1)}
            for i in range(start, x):
                lit = [y for y, row in enumerate(bits) if row[i]]
                under |= {(2 + i, 2 + y) for y in range(min(lit), max(lit) + 1)}
            start = None
    for x, y in under:
        img.paste((6, 8, 12, 255), (x * px - edge, y * px - edge, x * px + px + edge, y * px + px + edge))
    for (x, y), c in dots.items():
        img.paste(c + (255,), (x * px, y * px, x * px + px, y * px + px))
    return img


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
    which = set(argv) or {"cover", "embed", "banner", "promo", "gif"}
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
    if "promo" in which:
        for name, img in (("social.png", social(banner, invaders, data)), ("wide.png", wide(banner, invaders, data)),
                          ("favicon.png", favicon(invaders, data)), ("logo.png", logo(banner, invaders, data))):
            img.save(os.path.join(OUT, name))
            made.append(name)
    if "gif" in which:
        only = [w for w in ("hold", "pacify", "arcade") if w in which] or ("hold", "pacify", "arcade")
        for name, n, colours in gifs(invaders, data, only):
            made.append("%s (%d frames, %d colours)" % (name, n, colours))
    for m in made:
        path = os.path.join(OUT, m.split(" ")[0])
        print("itch/%s  %d kB" % (m, os.path.getsize(path) // 1024))


if __name__ == "__main__":
    main(sys.argv[1:])
