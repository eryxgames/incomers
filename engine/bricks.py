# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Cover: what is built between an invaders wave and the platform under it, a brick at a time.

It is thin - two or three rows of bricks, a quarter of a slot each, close over the platform - and it is
in everybody's way. A shot from either side takes out the bricks it meets, a bomb all that are round it; an
invader out of formation that runs into it dies there and takes a piece with it; and a formation that has come
down far enough walks through it. So the platform is safe under a whole roof, and cannot fire through one:
somebody has to open it first, and then it is open for both.

A wave says which it has (``"cover": "wall"``), a game may write its own (``invaders.covers`` in game.json, or
the cover written out in the wave), and the player's own choice (the world's ``wave_cover``) lies over both.
Whole numbers and no chance, like the wave round it."""
from __future__ import annotations

FP = 256                                                 # a slot, as invaders.py keeps positions
BRICK = FP // 4                                          # a brick's side
ACROSS = FP // BRICK                                     # bricks in a slot
VAR = "wave_cover"                                       # the player's choice, in the world's variables
EMPTY = ". "

# Covers every game can name. ``shape`` is one block, set out ``every`` so many slots; ``rows`` the whole field's
# width of them, repeated if it is short; ``fill`` that many whole rows. ``bite``: how many bricks beside each
# other a shot takes. ``hits``: shots a brick stands. ``mend``: seconds until a brick is back. ``drift``: slots a
# second it all moves. ``fall``: a block with fewer of its bricks left than this (in a hundred) comes down whole.
# ``worth``: points for each block standing when a wave is held, or fallen when one is sent.
COVERS = {
    "bunkers": {"name": "Bunkers", "about": "Four blocks with gaps between: hide behind one, fire from the gaps.",
                "shape": [".####.", "######", "##..##"], "every": 2.75, "color": "#5f9e6a", "bite": 2},
    "wall": {"name": "Wall", "about": "One wall, end to end. Nobody hits anybody until somebody opens it.",
             "fill": 2, "color": "#8a7f70", "bite": 2},
    "city": {"name": "City", "about": "Houses of all heights. One that is more than half gone falls; those that stand count.",
             "rows": [".....###........###.......###......",
                      "####.###.#####..###.####..###.####.",
                      "####.###.#####.####.####.####.####."],
             "colors": ["#6f7f9a", "#8a7a94", "#7a8f8a", "#94846f"], "bite": 2, "fall": 45, "worth": 50},
    "mending": {"name": "Mending wall", "about": "A wall that closes again: a hole lasts eight seconds.",
                "fill": 2, "color": "#4fa0b8", "bite": 3, "mend": 8},
    "convoy": {"name": "Convoy", "about": "Blocks on the move: the shelter leaves, and the gap comes to you.",
               "shape": ["#######", "#######"], "every": 2.75, "color": "#a08a50", "bite": 2, "drift": 0.6},
}
KEYS = {"name", "about", "shape", "every", "rows", "fill", "bite", "hits", "mend", "drift", "fall", "worth", "color", "colors"}


def covers_of(data):
    """All the covers a game can name: the engine's and its own (``invaders.covers`` in game.json)."""
    cfg = (getattr(data, "config", None) or {}).get("invaders") or {}
    out = {k: dict(v) for k, v in COVERS.items()}
    for k, v in (cfg.get("covers") or {}).items():
        if isinstance(v, dict):
            out[k] = dict(out.get(k) or {}, **v)
    return out


def spec_of(data, cover):
    """A cover's spec: a name, or one written out (``"like"`` a named one, with what it changes); None: none."""
    if isinstance(cover, str):
        return covers_of(data).get(cover)
    if isinstance(cover, dict):
        base = covers_of(data).get(cover.get("like")) or {}
        if any(k in cover for k in ("shape", "rows", "fill")):
            base = {k: v for k, v in base.items() if k not in ("shape", "rows", "fill")}
        return dict(base, **{k: v for k, v in cover.items() if k != "like"})
    return None


def player_cover(world):
    """The cover the player chose for every wave (``wave_cover``), or None: as the wave says."""
    v = (getattr(world, "vars", None) or {}).get(VAR)
    return v if isinstance(v, str) and v and v != "auto" else None


def lines_of(spec, across):
    """The cover as rows of ``across`` characters, ``#`` a brick and ``.`` none, the top row first."""
    if spec.get("fill"):
        return ["#" * across for _ in range(max(1, min(6, int(spec["fill"]))))]
    if spec.get("rows"):
        rows = [str(r) for r in spec["rows"]][:6]
        wide = max(len(r) for r in rows)
        rows = [r.ljust(wide, ".") for r in rows]
        if wide < across:                                # short of the field: again, to its end
            rows = [(r * (across // wide + 1))[:across] for r in rows]
        skip = (wide - across) // 2 if wide > across else 0
        return [r[skip:skip + across] for r in rows]
    shape = [str(r) for r in (spec.get("shape") or ["####"])][:6]
    wide = max(len(r) for r in shape)
    n = max(1, int(round(across / max(float(wide + 1), float(spec.get("every", 2.75)) * ACROSS))))
    while n > 1 and n * wide > across:
        n -= 1
    out = [["."] * across for _ in shape]
    for i in range(n):                                   # evenly set out, as far from the edges as from each other
        x0 = (across - n * wide) * (i + 1) // (n + 1) + i * wide
        for r, row in enumerate(shape):
            for k, ch in enumerate(row):
                if 0 <= x0 + k < across:
                    out[r][x0 + k] = ch
    return ["".join(r) for r in out]


class Cover:
    """The bricks over a platform. ``grid[row][column]`` is how many hits each still stands (0: gone); rows are
    counted from the top. ``shift`` is how far it has drifted. What happened is added to ``fell`` (blocks that
    came down whole) for the stage to tell."""

    def __init__(self, spec, W, H, rate=20):
        self.spec = spec
        self.name = spec.get("name") or "Cover"
        self.n = W * ACROSS
        rows = lines_of(spec, self.n)
        hits = max(1, min(9, int(spec.get("hits", 1) or 1)))
        self.full = [[0 if ch in EMPTY else (int(ch) if ch.isdigit() and ch != "0" else hits) for ch in r] for r in rows]
        self.grid = [list(r) for r in self.full]
        self.rows = len(rows)
        self.base = (H - 1) * FP - BRICK                 # its lower edge: a brick's height over the platform's row
        self.top = self.base - self.rows * BRICK
        self.width = W * FP
        self.bite = max(1, min(8, int(spec.get("bite", 2) or 1)))
        self.mend = max(0, int(round(float(spec.get("mend") or 0) * rate)))
        self.drift = int(round(float(spec.get("drift") or 0) * FP / float(rate)))
        self.fall = max(0, min(100, int(spec.get("fall") or 0)))
        self.worth = max(0, int(spec.get("worth") or 0))
        self.shift = 0
        self.gone = {}                                   # (row, column) -> the tick a brick that mends went
        self.fell = []
        self.tick = 0
        self.of = [-1] * self.n                          # the block each column belongs to
        self.blocks = []                                 # its columns, how many bricks it had, whether it stands
        for c in range(self.n):
            if any(r[c] for r in self.full):
                if c and self.of[c - 1] >= 0:
                    self.of[c] = self.of[c - 1]
                    self.blocks[-1][0].append(c)
                else:
                    self.of[c] = len(self.blocks)
                    self.blocks.append([[c], 0, True])
        for b in self.blocks:
            b[1] = sum(1 for c in b[0] for r in self.full if r[c])

    # ---- where things are --------------------------------------------------- #
    def column(self, x):
        return ((x - self.shift) // BRICK) % self.n

    def clear(self, x):
        """Whether a shot at ``x`` goes through from one side to the other."""
        if not 0 <= x < self.width:
            return True
        c = self.column(x)
        return not any(r[c] for r in self.grid)

    def roof(self, x, half=FP * 3 // 8):
        """Whether whoever stands at ``x`` is under a whole roof, ``half`` to each side."""
        lo, hi = max(0, x - half), min(self.width - 1, x + half - 1)
        return all(not self.clear(k) for k in list(range(lo, hi, BRICK)) + [hi])

    def standing(self):
        return sum(1 for b in self.blocks if b[2])

    def bricks(self):
        return sum(1 for r in self.grid for v in r if v)

    # ---- what takes bricks out ---------------------------------------------- #
    def _take(self, r, c, force=False):
        if not self.grid[r][c]:
            return False
        self.grid[r][c] = 0 if force else self.grid[r][c] - 1
        if self.mend and not self.grid[r][c]:
            self.gone[(r, c)] = self.tick
        return True

    def strike(self, x, y0, y1):
        """A shot at ``x`` going from ``y0`` to ``y1``: the bricks it meets first take it. Where, or None."""
        if not 0 <= x < self.width or max(y0, y1) < self.top or min(y0, y1) >= self.base:
            return None
        lo = max(0, (min(y0, y1) - self.top) // BRICK)
        hi = min(self.rows - 1, (max(y0, y1) - self.top) // BRICK)
        c = self.column(x)
        right = ((x - self.shift) % BRICK) * 2 >= BRICK
        for r in (range(lo, hi + 1) if y1 >= y0 else range(hi, lo - 1, -1)):
            if self.grid[r][c]:
                for i in range(self.bite):               # the one it met, then to the nearer side and the other in turn
                    d = (i + 1) // 2 * (1 if (i % 2 == 1) == right else -1)
                    k = c + d
                    if d == 0 or (0 <= k < self.n and self.of[k] == self.of[c]):
                        self._take(r, k % self.n)
                self._weigh(self.of[c])
                return self.top + r * BRICK + BRICK // 2
        return None

    def burst(self, x, y, radius):
        """Something going off at ``x, y``: every brick within ``radius`` goes. How many."""
        n = 0
        touched = set()
        for r in range(self.rows):
            if abs(self.top + r * BRICK + BRICK // 2 - y) > radius + BRICK:
                continue
            for k in range(-(radius // BRICK), radius // BRICK + 1):
                at = x + k * BRICK
                if 0 <= at < self.width:
                    c = self.column(at)
                    if self._take(r, c, True):
                        n += 1
                        touched.add(self.of[c])
        for b in sorted(touched):
            self._weigh(b)
        return n

    def crush(self, x0, x1, y):
        """Something as wide as ``x0`` to ``x1`` standing as low as ``y``: the bricks it is in go. How many."""
        if y <= self.top:
            return 0
        n = 0
        touched = set()
        for r in range(min(self.rows, (y - self.top - 1) // BRICK + 1)):
            at = max(0, x0)
            while at < min(self.width, x1):
                c = self.column(at)
                if self._take(r, c, True):
                    n += 1
                    touched.add(self.of[c])
                at += BRICK
        for b in sorted(touched):
            self._weigh(b)
        return n

    def meets(self, x0, x1, y):
        """Whether something that wide and that low is in the bricks."""
        if y <= self.top:
            return False
        rows = range(min(self.rows, (y - self.top - 1) // BRICK + 1))
        at = max(0, x0)
        while at < min(self.width, x1):
            c = self.column(at)
            if any(self.grid[r][c] for r in rows):
                return True
            at += BRICK
        return False

    def _weigh(self, b):
        """A block that has lost too much comes down (``fall``); one with nothing left has gone."""
        if b < 0 or not self.blocks[b][2]:
            return
        cols, had, _ = self.blocks[b]
        left = sum(1 for c in cols for r in self.grid if r[c])
        if left and not (self.fall and left * 100 < had * self.fall):
            return
        if self.mend:
            return                                       # what mends is never gone for good
        self.blocks[b][2] = False
        if left:
            for c in cols:
                for r in range(self.rows):
                    self.grid[r][c] = 0
        if self.fall:
            self.fell.append(((cols[0] + cols[-1] + 1) * BRICK // 2 + self.shift) % self.width)

    def step(self, busy=()):
        """A tick: what drifts goes on, what mends closes (not where ``busy`` - ``(x0, x1, y)`` - is in the way)."""
        self.tick += 1
        if self.drift:
            self.shift = (self.shift + self.drift) % self.width
        if self.gone:
            back = [k for k, t in self.gone.items() if self.tick - t >= self.mend]
            for r, c in sorted(back):
                at = (c * BRICK + self.shift) % self.width
                if any(x0 <= at < x1 and y > self.top + r * BRICK for x0, x1, y in busy):
                    continue
                self.grid[r][c] = self.full[r][c]
                del self.gone[(r, c)]

    def key(self):
        return (self.shift, tuple(tuple(r) for r in self.grid), tuple(sorted(self.gone.items())))


def build(data, cover, W, H, rate=20):
    """The :class:`Cover` a wave has (a name, one written out), or None."""
    spec = spec_of(data, cover) if cover and cover != "none" else None
    return Cover(spec, W, H, rate) if spec else None


def problems(where, cover, known):
    """What is wrong with a wave's ``cover``, or with one of the game's own."""
    out = []
    if cover is None or cover == "none":
        return out
    if isinstance(cover, str):
        if cover not in known:
            out.append("%s: cover '%s' is not one of none, %s" % (where, cover, ", ".join(sorted(known))))
        return out
    if not isinstance(cover, dict):
        out.append("%s: cover should be a name, or an object" % where)
        return out
    if cover.get("like") is not None and cover["like"] not in known:
        out.append("%s: its cover is like '%s', which is not one of %s" % (where, cover["like"], ", ".join(sorted(known))))
    for k in cover:
        if k not in KEYS and k != "like":
            out.append("%s: cover '%s' is not one of %s" % (where, k, ", ".join(sorted(KEYS))))
    for k in ("rows", "shape"):
        v = cover.get(k)
        if v is not None and not (isinstance(v, list) and 0 < len(v) <= 6 and all(isinstance(r, str) and r for r in v)):
            out.append("%s: a cover's %s should be one to six rows of # and ." % (where, k))
    for k in ("every", "fill", "bite", "hits", "mend", "fall", "worth"):
        v = cover.get(k)
        if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0):
            out.append("%s: a cover's %s should be a number, at least 0" % (where, k))
    if cover.get("drift") is not None and (not isinstance(cover["drift"], (int, float)) or isinstance(cover["drift"], bool)):
        out.append("%s: a cover's drift should be a number" % where)
    return out
