# SPDX-License-Identifier: Apache-2.0
# Copyright 2024-2026 Daniel Sandner
"""The hall of fame of a game of waves (engine/invaders.py): a table for each wave that has one, three letters for
whoever comes into it, and a code of twelve signs that carries a score to somebody else's table.

A game has one when ``invaders.hall`` stands in its game.json::

    "invaders": {"hall": {
        "boards": ["arcade", "h1"],                  # waves with a table; new ones go to the end (a code keeps the number)
        "house":  {"arcade": [["ACE", 2400, 1]]},    # who is in it from the start: letters, score, 1 if it was won
        "guests": ["KX7-4J7K-Q2M9-AB3D"],            # other players' codes that come with the game
        "season": 1,                                 # goes up when scores change their worth: older codes end with it
        "keep":   ["music_set"],                     # what else is remembered from one visit to the next (variables)
        "office": "the house"}}                      # who gives letters to those who want none of their own

It is kept in ``hall.dat`` beside the saved games (in a browser the page keeps that folder). There is no server: a
code is read by whoever is given it. Its check finds a slip of the pen, not a cheat; the engine is open, and whoever
can read this can write a code. What a score is worth in earnest, the run's keys can show (engine/realtime.py: a run is
its keys, and plays again from them).
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import json
import os
import random
import time

FILE = "hall.dat"
PLACES = 10
SIGNS = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"           # of a code: none that is taken for another (no I, L, O, U)
READ = {"I": "1", "L": "1", "O": "0", "U": "V"}      # and what is meant when one is typed all the same
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"     # of a name
FIRST_DAY = datetime.date(2026, 1, 1)
FIELDS = (("season", 4), ("board", 5), ("won", 1), ("far", 5), ("day", 12), ("score", 20))       # 47 bits
CHECK = 13                                           # and these: 60 bits, twelve signs
ORIGINS = {"own": "", "guest": "guest", "house": "house"}


def spec_of(data):
    """The game's hall as its game.json has it, or None."""
    cfg = (getattr(data, "config", None) or {}).get("invaders")
    hall = cfg.get("hall") if isinstance(cfg, dict) else None
    return hall if isinstance(hall, dict) and hall.get("boards") else None


def name_of(text):
    """Three letters from whatever was given."""
    return "".join(c for c in str(text or "").upper() if c in LETTERS)[:3]


def given(rng=random):
    """Letters for somebody who wants none of their own: a consonant, a digit, a consonant (never a word)."""
    some = "BCDFGHJKMNPQRSTVWXZ"
    return rng.choice(some) + rng.choice("23456789") + rng.choice(some)


# ---------------------------------------------------------------------- codes
def _mark(text, bits):
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big") >> (64 - bits)


def encode(game_id, board, entry, season=1):
    """The code of an entry (``letters``, ``score``, ``won``, ``far``, ``date``) of table number ``board``."""
    name = name_of(entry.get("letters")).ljust(3, "0")
    try:
        day = (datetime.date.fromisoformat(str(entry.get("date"))) - FIRST_DAY).days
    except ValueError:
        day = 0
    values = {"season": season, "board": board, "won": int(bool(entry.get("won"))), "far": int(entry.get("far") or 0),
              "day": day, "score": int(entry.get("score") or 0)}
    n = 0
    for key, bits in FIELDS:
        n = (n << bits) | max(0, min((1 << bits) - 1, int(values[key])))
    size = sum(bits for _, bits in FIELDS)
    check = _mark("%s %s %d" % (game_id, name, n), CHECK)
    n = ((n ^ _mark("%s %s %d mixed" % (game_id, name, check), size)) << CHECK) | check
    signs = "".join(SIGNS[(n >> (5 * i)) & 31] for i in range(11, -1, -1))
    return "-".join([name] + [signs[i:i + 4] for i in (0, 4, 8)])


def decode(game_id, code):
    """What a code says: ``(board, season, entry)``. A ValueError says in words what is wrong with it."""
    signs = [c for c in str(code or "").upper() if c.isalnum()]
    if len(signs) != 15:
        raise ValueError("A code has three letters and twelve signs: this one has %d of 15." % len(signs))
    name, rest = "".join(signs[:3]), [READ.get(c, c) for c in signs[3:]]
    n = 0
    for c in rest:
        if c not in SIGNS:
            raise ValueError("'%s' is not a sign of a code." % c)
        n = n * 32 + SIGNS.index(c)
    size = sum(bits for _, bits in FIELDS)
    check, n = n & ((1 << CHECK) - 1), n >> CHECK
    n ^= _mark("%s %s %d mixed" % (game_id, name, check), size)
    if any(c not in LETTERS for c in name) or check != _mark("%s %s %d" % (game_id, name, n), CHECK):
        raise ValueError("That is no code of this game: a sign in it is wrong.")
    got = {}
    for key, bits in reversed(FIELDS):
        got[key], n = n & ((1 << bits) - 1), n >> bits
    return got["board"], got["season"], {"letters": name, "score": got["score"], "won": bool(got["won"]), "far": got["far"],
                                         "date": (FIRST_DAY + datetime.timedelta(days=got["day"])).isoformat()}


# ---------------------------------------------------------------------- the tables
class Hall:
    """The tables of a game, and what is remembered with them. ``folder``: where ``hall.dat`` is."""

    def __init__(self, data, folder):
        self.data, self.folder = data, folder
        self.spec = spec_of(data) or {}
        self.id = str(getattr(data, "id", "") or "")
        self.season = int(self.spec.get("season") or 1)
        self.boards = [str(b) for b in self.spec.get("boards") or []]
        self.blob, self.told = {}, None
        try:
            with open(os.path.join(folder, FILE), encoding="utf-8") as f:
                blob = json.load(f)
            self.blob = blob if isinstance(blob, dict) else {}
        except (OSError, ValueError):
            pass
        for key in ("own", "guests", "kept"):
            if not isinstance(self.blob.get(key), dict):
                self.blob[key] = {}
        self.sent = {}                                   # the guests that came with the game
        for code in self.spec.get("guests") or []:
            try:
                n, season, entry = decode(self.id, code)
            except ValueError:
                continue
            if season == self.season and n < len(self.boards):
                self.sent.setdefault(self.boards[n], []).append(entry)

    def save(self):
        path = os.path.join(self.folder, FILE)
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(self.blob, f, indent=1)
            os.replace(path + ".tmp", path)
        except OSError:
            pass

    @property
    def pilot(self):
        return name_of(self.blob.get("pilot"))

    def title(self, board):
        waves = getattr(self.data, "waves", None) or {}
        return str((waves.get(board) or {}).get("name") or board)

    def _of(self, key, board):
        rows = self.blob[key].get(board)
        return [e for e in rows if isinstance(e, dict)] if isinstance(rows, list) else []

    def table(self, board):
        """The table, best first: ``[entry]``, each with ``from``: own, guest or house. Of equal scores the older
        stays ahead, and whoever plays goes ahead of the house."""
        rows, seen = [], set()
        for origin, some in (("own", self._of("own", board)), ("guest", self._of("guests", board)),
                             ("guest", self.sent.get(board, []))):
            for e in some:
                key = (e.get("letters"), int(e.get("score") or 0), e.get("date"))
                if key not in seen:                      # (a code given back to whoever made it is not a second run)
                    seen.add(key)
                    rows.append(dict(e, **{"from": origin}))
        for row in (self.spec.get("house") or {}).get(board) or []:
            rows.append({"letters": name_of(row[0]), "score": int(row[1]), "won": bool(row[2]) if len(row) > 2 else False,
                         "from": "house"})
        rows.sort(key=lambda e: (-int(e.get("score") or 0), e["from"] == "house", str(e.get("date") or "")))
        return rows[:PLACES]

    def place(self, board, score):
        """The place a new score would come to in a table (from 1), or None."""
        if board not in self.boards or score <= 0:
            return None
        n = 1 + sum(1 for e in self.table(board) if int(e.get("score") or 0) > score
                    or (int(e.get("score") or 0) == score and e["from"] != "house"))
        return n if n <= PLACES else None

    def _file(self, key, board, entry):
        rows = self._of(key, board) + [entry]
        rows.sort(key=lambda e: -int(e.get("score") or 0))
        self.blob[key][board] = rows[:PLACES]
        self.save()

    def add(self, board, letters, score, won=False, far=0, date=None):
        """File a run under three letters. The entry."""
        entry = {"letters": name_of(letters) or given(), "score": int(score), "won": bool(won), "far": int(far or 0),
                 "date": date or datetime.date.today().isoformat()}
        self.blob["pilot"] = entry["letters"]
        self._file("own", board, entry)
        return entry

    def code(self, board, entry):
        return encode(self.id, self.boards.index(board), entry, self.season)

    def take(self, code):
        """Put somebody's code in its table: ``(board, entry)``, or a ValueError that says why not."""
        n, season, entry = decode(self.id, code)
        if season != self.season or n >= len(self.boards):
            raise ValueError("That code is of another version of the game: its scores were counted otherwise.")
        board = self.boards[n]
        same = lambda e: (e.get("letters"), int(e.get("score") or 0), e.get("date")) == (entry["letters"], entry["score"], entry["date"])
        if any(same(e) for e in self.table(board)):
            raise ValueError("%s %d is there already." % (entry["letters"], entry["score"]))
        if self.place(board, entry["score"]) is None:
            raise ValueError("%s has %d in %s: not enough for this table." % (entry["letters"], entry["score"], self.title(board)))
        self._file("guests", board, entry)
        return board, entry

    # ---- what is remembered besides
    def recall(self, world):
        for name, value in self.blob["kept"].items():
            if name in (self.spec.get("keep") or []):
                world.vars.setdefault(name, value)

    def remember(self, world):
        kept = {n: world.vars[n] for n in self.spec.get("keep") or [] if world.vars.get(n) is not None}
        try:
            kept = json.loads(json.dumps(kept))
        except (TypeError, ValueError):
            return
        if kept != self.blob["kept"]:
            self.blob["kept"] = kept
            self.save()


def of(game):
    """The game's hall (one for as long as it runs), or None where it has none. A world new to it is told what was
    remembered."""
    hall = getattr(game, "wave_hall", None)
    if hall is None:
        if not spec_of(getattr(game, "data", None)):
            return None
        hall = game.wave_hall = Hall(game.data, game.saves())
    if hall.told is not game.world:
        hall.told = game.world
        hall.recall(game.world)
    return hall


def said(entry, board_spec=None):
    """How a run went, in a word or two."""
    side = (board_spec or {}).get("side", "hold")
    space = isinstance((board_spec or {}).get("voyage"), dict)
    if entry.get("won"):
        return "home" if space else "held" if side == "hold" else "pacified"
    return "sector %d" % entry["far"] if space and entry.get("far") else ""


def day_of(date):
    try:
        d = datetime.date.fromisoformat(str(date))
    except ValueError:
        return ""
    return "%d %s" % (d.day, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[d.month - 1])


def grouped(n):
    return "{:,}".format(int(n)).replace(",", " ")


ORDINAL = {1: "1st", 2: "2nd", 3: "3rd"}


def copied(text):
    """The words that put ``text`` on the clipboard, for a terminal that lets a program do that (OSC 52)."""
    return "\x1b]52;c;%s\x07" % base64.b64encode(text.encode("utf-8")).decode("ascii")


# ---------------------------------------------------------------------- its screens
PAPER = (8, 9, 12)
FRAME = (184, 98, 12)
LIT = (64, 48, 6)


class Card:
    """A box over a picture gone dark, with lines in it and places in it that stand for a key."""

    def __init__(self, title, width):
        self.title, self.width = title, width
        self.rows, self.keys = [], []

    def line(self, parts=(), lit=False, key=None):
        """A line of ``(text, role)`` (or ``(text, role, key)``: a tap on it is that key)."""
        x, cells = 2, []
        for part in parts:
            text, role = part[0], part[1]
            at = key if len(part) < 3 else part[2]
            if at:
                self.keys.append((x, len(self.rows), x + len(text), len(self.rows) + 1, at))
            cells += [(c, role) for c in text]
            x += len(text)
        self.rows.append((cells, lit))

    def pixels(self, bitmap, colour_at):
        """Rows of pixels, two to a line: ``bitmap[y][x]`` truthy, coloured by ``colour_at(x, y)``."""
        for y in range(0, len(bitmap), 2):
            low = bitmap[y + 1] if y + 1 < len(bitmap) else [0] * len(bitmap[y])
            self.rows.append(([(colour_at(x, y) if bitmap[y][x] else PAPER, colour_at(x, y + 1) if low[x] else PAPER)
                               for x in range(len(bitmap[y]))], False))

    def over(self, screen, rows):
        """The picture's ``rows`` with this over them, ready for the screen; and where its keys lie."""
        from .frame import ROLE, to_ascii
        from .menu import dimmed
        W, H = screen.size()
        w, h = min(W, self.width), len(self.rows) + 2
        out = dimmed(rows, W, H - 2, by=0.4)
        x0, y0 = max(0, (W - w) // 2), max(0, (H - 2 - h) // 2)
        plain = not screen.unicode
        tl, tr, bl, br, side, bar = "++++|-" if plain else "┌┐└┘│─"
        head = " %s " % self.title

        def put(y, x, cell):
            if 0 <= y < len(out) and 0 <= x < W:
                out[y][x] = cell
        for y in range(h):
            for x in range(w):
                edge = x in (0, w - 1) or y in (0, h - 1)
                c = " " if not edge else side if 0 < y < h - 1 else bar
                if edge and y in (0, h - 1) and x in (0, w - 1):
                    c = (tl if x == 0 else tr) if y == 0 else (bl if x == 0 else br)
                put(y0 + y, x0 + x, (c, FRAME if edge else None, PAPER))
        for i, c in enumerate(head[:w - 4]):
            put(y0, x0 + 2 + i, (c, ROLE["title"], PAPER))
        for y, (cells, lit) in enumerate(self.rows):
            if lit:
                for x in range(1, w - 1):
                    put(y0 + 1 + y, x0 + x, (" ", None, LIT))
            for x, cell in enumerate(cells[:w - 4]):
                if isinstance(cell[0], tuple):           # two pixels
                    put(y0 + 1 + y, x0 + 2 + x, (None, cell[0], cell[1]))
                else:
                    c = (to_ascii(cell[0]) or "?")[:1] if plain else cell[0]
                    put(y0 + 1 + y, x0 + 2 + x, (c, ROLE.get(cell[1], ROLE["text"]), LIT if lit else PAPER))
        hits = [(x0 + a, y0 + 1 + b, x0 + c, y0 + 1 + d, k) for a, b, c, d, k in self.keys]
        return out, hits


class Visit:
    """Somebody at the hall: their letters for a run (``run``: board, score, won, far, place), the tables, another's
    code. ``step(key)`` does what a key says, ``card()`` is what there is to see; ``done`` when they have gone."""

    def __init__(self, hall, run=None, rng=random):
        self.hall, self.run, self.rng = hall, run, rng
        self.at = "letters" if run else "tables"
        self.board = run["board"] if run else self._first()
        self.name = list((hall.pilot or given(rng)).ljust(3, "0"))
        self.n, self.fresh = 0, True
        self.typed, self.words, self.copy = "", "", None
        self.mine = self.their = None                    # the entry just made, and the one just taken
        self.done = False

    def _first(self):
        """The table to open at: the last one this player came into, else the first."""
        rows = [(str(e.get("date") or ""), b) for b in self.hall.boards for e in self.hall._of("own", b)]
        return max(rows)[1] if rows else self.hall.boards[0]

    # ---- keys
    def step(self, key):
        if self.at == "letters":
            return self._letters(key)
        if self.at == "code":
            return self._code(key)
        boards = self.hall.boards
        if key in ("left", "right", "up", "down", "tab"):
            self.board = boards[(boards.index(self.board) + (-1 if key in ("left", "up") else 1)) % len(boards)]
            self.words = ""
        elif key in ("c", "C"):
            code = self.shown_code()
            if code:
                self.copy, self.words = code, "Copied, where the terminal allows it."
        elif key in ("e", "E"):
            self.at, self.typed, self.words = "code", "", ""
        elif key in ("esc", "enter", "q", "Q"):
            self.done = True

    def _letters(self, key):
        self.words = ""
        if key in ("left", "backspace"):
            self.n = max(0, self.n - 1)
        elif key == "right":
            self.n = min(2, self.n + 1)
        elif key in ("up", "down"):
            i = LETTERS.index(self.name[self.n]) if self.name[self.n] in LETTERS else 0
            self.name[self.n] = LETTERS[(i + (1 if key == "down" else -1)) % len(LETTERS)]
        elif key == "tab":
            self.name, self.n = list(given(self.rng)), 0
        elif key.startswith("at:"):
            self.n = int(key[3:])
        elif len(key) == 1 and key.upper() in LETTERS:
            self.name[self.n] = key.upper()
            self.n = min(2, self.n + 1)
        elif key in ("enter", "esc"):                    # (Esc is no way to lose a run: it goes in under these letters)
            r = self.run
            self.mine = self.hall.add(r["board"], "".join(self.name), r["score"], r.get("won"), r.get("far"))
            self.at = "tables"

    def _code(self, key):
        if key == "esc":
            self.at, self.words = "tables", ""
        elif key == "backspace":
            self.typed = self.typed[:-1]
        elif key == "enter":
            if not self.typed:
                self.at = "tables"
                return
            try:
                self.board, self.their = self.hall.take(self.typed)
                self.at, self.words = "tables", "%s is in." % self.their["letters"]
            except ValueError as e:
                self.words = str(e)
        elif len(key) == 1 and key.isalnum() and key.isascii() and len(self.typed) < 15:
            self.typed, self.words = self.typed + key.upper(), ""

    def shown_code(self):
        """The code to give away at this table: of the run just made, else of the player's best here."""
        if self.mine and self.run["board"] == self.board:
            return self.hall.code(self.board, self.mine)
        own = self.hall._of("own", self.board)
        return self.hall.code(self.board, own[0]) if own else ""

    # ---- what there is to see
    def card(self, cols=80, rows=24):
        if self.at == "letters":
            return self._see_letters(cols, rows)
        width = min(cols, 50)
        card = Card("Hall of fame", width)
        name = self.hall.title(self.board)[:width - 10]
        card.line([("‹ ", "prompt", "left"), (name, "title"), (" ›", "prompt", "right")])
        roomy = rows >= PLACES + 9
        if roomy:
            card.line()
        spec = (getattr(self.hall.data, "waves", None) or {}).get(self.board) or {}
        table = self.hall.table(self.board)
        for i in range(PLACES):
            e = table[i] if i < len(table) else None
            if e is None:
                card.line([("%2d  ···" % (i + 1), "dim")])
                continue
            bare = {k: v for k, v in e.items() if k != "from"}
            new = (self.mine is not None and bare == self.mine and self.run["board"] == self.board) or bare == self.their
            role = "dim" if e["from"] == "house" else "info" if e["from"] == "guest" else "text"
            when = ORIGINS[e["from"]] or day_of(e.get("date"))
            card.line([("%2d  " % (i + 1), "dim"), (e["letters"].ljust(5), "title" if new else role),
                       (grouped(e["score"]).rjust(8) + "   ", "title" if new else role),
                       (said(e, spec).ljust(11), role), (when.rjust(6), "dim")], lit=new)
        if roomy:
            card.line()
        if self.at == "code":
            t = self.typed.ljust(15, "_")
            card.line([("Code  ", "text"), ("-".join([t[:3], t[3:7], t[7:11], t[11:]]), "title")])
            card.line([("Enter: put it in", "prompt", "enter"), ("   Esc: back", "dim", "esc")])
        else:
            code = self.shown_code()
            card.line([("Your code  ", "text"), (code, "good", "c")] if code else [("No run of yours in this one yet.", "dim")])
            card.line(([("C copies it", "prompt", "c"), ("   ", "dim")] if code else [])
                      + [("E: enter another's", "prompt", "e"), ("   Esc", "dim", "esc")])
        for part in _wrapped(self.words, width - 4)[:2]:
            card.line([(part, "warn" if self.at == "code" else "good")])
        return card

    def _see_letters(self, cols, rows):
        from .banner import line_bitmap
        from .frame import ROLE
        r = self.run
        card = Card("Hall of fame", min(cols, 46))
        w = card.width - 4
        card.line([(self.hall.title(r["board"])[:w], "title")])
        went = said(r, (getattr(self.hall.data, "waves", None) or {}).get(r["board"]))
        card.line([("%s%s   " % (grouped(r["score"]), "  " + went if went else ""), "text"),
                   ("%s of %d" % (ORDINAL.get(r["place"], "%dth" % r["place"]), PLACES), "good")])
        card.line()
        big = rows >= 20
        glyphs = [line_bitmap(c) for c in self.name] if big else []
        wide = max([len(g[0]) for g in glyphs] + [5]) if big else 5
        gap = 4 if big else 2
        left = max(0, (w - (3 * wide + 2 * gap)) // 2)
        spots = [left + i * (wide + gap) for i in range(3)]

        def arrows(sign, key):
            parts, x = [], 0
            for i, at in enumerate(spots):
                parts.append((" " * (at - x), "dim"))
                on = i == self.n
                word = sign.center(wide) if on else " " * wide
                parts.append((word, "prompt", key) if on else (word, "dim", "at:%d" % i))
                x = at + wide
            card.line(parts)
        arrows("▲", "up")
        if big:
            high = max(len(g) for g in glyphs)
            canvas = [[0] * w for _ in range(high + high % 2)]
            for i, g in enumerate(glyphs):
                inset = (wide - len(g[0])) // 2
                for y, row in enumerate(g):
                    for x, bit in enumerate(row):
                        if bit and spots[i] + inset + x < w:
                            canvas[y][spots[i] + inset + x] = 1
            lit = lambda x: spots[self.n] <= x < spots[self.n] + wide
            y0 = len(card.rows)
            card.pixels(canvas, lambda x, y: ROLE["title"] if lit(x) else ROLE["text"])
            for i, at in enumerate(spots):
                card.keys.append((2 + at, y0, 2 + at + wide, len(card.rows), "at:%d" % i))
        else:
            parts, x = [], 0
            for i, at in enumerate(spots):
                parts += [(" " * (at - x), "dim"), (self.name[i].center(wide), "title" if i == self.n else "text", "at:%d" % i)]
                x = at + wide
            card.line(parts)
        arrows("▼", "down")
        card.line()
        card.line([("Type them, or use the arrows.", "text")])
        card.line([("Enter: done", "prompt", "enter"), ("   Tab: %s picks" % str(self.hall.spec.get("office") or "the house"), "dim", "tab")])
        return card


def _wrapped(text, width):
    from .menu import wrap
    return wrap(text, width) if text else []


def visit(game, screen=None, backdrop=None, run=None, keys=None, after=""):
    """The hall over a picture: ``run``, a run to be entered first. ``screen``: one that is on (else its own). ``after``:
    what to write when it is done (the mouse mode of who asked)."""
    from . import menu as menus
    from .frame import Screen
    from .keys import KeyReader
    hall = of(game)
    if hall is None:
        return None
    here = Visit(hall, run)
    own = screen is None
    deaf = time.monotonic() + (0.5 if run and own and keys is None else 0)       # (the key that ended the wave is not for this)
    if own:
        screen = Screen(game.term, keys or KeyReader(), {}, game.term.animate)
        screen.start()
    mouse = not getattr(screen.keys, "win", False)
    live = callable(backdrop) and run is None            # (a wave that is over stands still)
    try:
        if mouse:
            screen.write(menus.MOUSE_ON)
        screen.shown = {}
        hits, dirty = [], True
        while not here.done:
            if dirty or screen.resized():
                W, H = screen.size()
                rows, hits = here.card(W, H - 2).over(screen, backdrop() if callable(backdrop) else backdrop)
                screen.frame(rows, status="", footer="")
            key = screen.keys.get(0.05 if live else 0.2)
            dirty = live or key is not None
            if key is None:
                if not getattr(screen.keys, "keys", True):
                    break                                # (a script of keys that has run out)
                continue
            if key == "ctrl-d":
                break
            if key.startswith("mouse"):
                try:
                    kind, b, x, y = key.split(":")
                    b, x, y = int(b), int(x), int(y)
                except ValueError:
                    continue
                if kind != "mouse" or b & (32 | 64):
                    continue
                key = next((k for x0, y0, x1, y1, k in hits if x0 <= x < x1 and y0 <= y < y1), None)
                if key is None:
                    continue
            if time.monotonic() < deaf:
                continue
            here.step(key)
            if here.copy:
                screen.write(copied(here.copy))
                here.copy = None
    except KeyboardInterrupt:
        pass
    finally:
        if here.at == "letters":                         # left in the middle of it: the run is not lost
            here.step("enter")
        if mouse:
            screen.write(menus.MOUSE_OFF + after)
        screen.shown = {}
        if own:
            screen.stop()
    return here


def lines(game, write, read, run=None):
    """The same in typed lines, for a terminal that shows no pictures."""
    hall = of(game)
    if hall is None:
        return
    board = run["board"] if run else None
    if run:
        name = hall.pilot or given()
        got = read("%s: %d points, place %d of %d. Your three letters (Enter for %s): "
                   % (hall.title(board), run["score"], run["place"], PLACES, name))
        entry = hall.add(board, name_of(got) or name, run["score"], run.get("won"), run.get("far"))
        write("%s is in. Your code: %s" % (entry["letters"], hall.code(board, entry)))
    waves = getattr(hall.data, "waves", None) or {}
    for b in ([board] if board else hall.boards):
        write(hall.title(b))
        for i, e in enumerate(hall.table(b), 1):
            write("  %2d  %s  %7d  %s %s" % (i, e["letters"], e["score"], said(e, waves.get(b)), ORIGINS[e["from"]]))
    if run:
        return
    code = read("Another player's code (Enter: none): ")
    if code and code.strip():
        try:
            b, entry = hall.take(code)
            write("%s is in %s." % (entry["letters"], hall.title(b)))
        except ValueError as e:
            write(str(e))


def after_wave(game, sid, stage, counts=True):
    """What the hall makes of a wave that is over: a run to enter, or None."""
    hall = of(game)
    if hall is None or sid not in hall.boards or stage.result not in ("won", "lost"):
        return None
    place = hall.place(sid, stage.score)
    if place is None:
        return None
    if not counts:
        game.say("It would be number %d in the hall of fame, but not with the Test lab's cover." % place, "info")
        return None
    return {"board": sid, "score": stage.score, "won": stage.result == "won", "far": int(stage.stats().get("sector") or 0),
            "place": place}


def problems(data):
    """What is wrong with a game's hall (for --check)."""
    raw = ((getattr(data, "config", None) or {}).get("invaders") or {})
    raw = raw.get("hall") if isinstance(raw, dict) else None
    if raw is None:
        return []
    if not isinstance(raw, dict) or not isinstance(raw.get("boards"), list) or not raw["boards"]:
        return ["game.json: invaders.hall should have boards, a list of waves"]
    out, waves = [], getattr(data, "waves", None) or {}
    for b in raw["boards"]:
        if b not in waves:
            out.append("game.json: the hall has a table for the wave '%s', which there is not" % b)
    if len(raw["boards"]) > 32:
        out.append("game.json: a hall has 32 tables at the most")
    if not 1 <= int(raw.get("season") or 1) <= 15:
        out.append("game.json: the hall's season should be from 1 to 15")
    for b, rows in (raw.get("house") or {}).items():
        for row in rows if isinstance(rows, list) else [None]:
            if b not in raw["boards"] or not isinstance(row, list) or len(row) < 2 or len(name_of(row[0])) != 3 or not isinstance(row[1], int):
                out.append("game.json: the hall's house has %r for '%s': three letters and a score, for a table there is" % (row, b))
    for code in raw.get("guests") or []:
        try:
            n, season, _ = decode(str(getattr(data, "id", "") or ""), code)
            if n >= len(raw["boards"]) or season != int(raw.get("season") or 1):
                out.append("game.json: the hall's guest %s is of another version of the game" % code)
        except ValueError as e:
            out.append("game.json: the hall's guest %s: %s" % (code, e))
    return out
