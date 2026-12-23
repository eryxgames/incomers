# SPDX-License-Identifier: Apache-2.0
# Copyright 2024-2026 Daniel Sandner
"""The hall of fame of a game of waves (engine/hall.py): codes, tables, letters, what is remembered."""
import json
import os
import random
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import hall, invaders  # noqa: E402

HALL = {"boards": ["w1", "w2"], "season": 2, "keep": ["music_set"], "office": "The office",
        "house": {"w1": [["ACE", 500, 1], ["SLP", 100]]}}
WAVES = {"w1": {"name": "First", "formation": ["g"]}, "w2": {"name": "Second", "side": "send", "formation": ["g"]}}


def data(**more):
    return SimpleNamespace(id="test", config={"invaders": {"hall": dict(HALL, **more)}}, waves=WAVES, invaders={}, sprites={},
                           sounds={}, scenes={}, campaigns={})


class HallTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def hall(self, **more):
        return hall.Hall(data(**more), self.dir.name)

    def test_a_code_says_what_was_put_in_and_a_slip_is_found(self):
        rng = random.Random(4)
        for _ in range(200):
            e = {"letters": "".join(rng.choice(hall.LETTERS) for _ in range(3)), "score": rng.randrange(1 << 20),
                 "won": rng.random() < 0.5, "far": rng.randrange(32), "date": "2027-0%d-1%d" % (rng.randint(1, 9), rng.randint(0, 9))}
            n, season = rng.randrange(32), rng.randint(1, 15)
            code = hall.encode("test", n, e, season)
            self.assertRegex(code, r"^[A-Z0-9]{3}(-[0-9A-HJKMNP-TV-Z]{4}){3}$")
            self.assertEqual(hall.decode("test", code), (n, season, e))
            self.assertEqual(hall.decode("test", " " + code.lower().replace("-", " ").replace("1", "l")
                                         if "L" not in code[:3] and "1" not in code[:3] else code), (n, season, e))
        passed = 0
        for i, c in enumerate(code):
            for other in (s for s in hall.SIGNS if s != c and c != "-"):
                try:
                    hall.decode("test", code[:i] + other + code[i + 1:])
                    passed += 1
                except ValueError:
                    pass
        self.assertLess(passed, 3)                       # (one wrong sign in some thousands gets by)
        for bad in ("", "ABC", code + "9", code.replace("-", "")[:-1] + "!"):
            with self.assertRaises(ValueError):
                hall.decode("test", bad)
        with self.assertRaises(ValueError):
            hall.decode("another game", code)
        big = hall.encode("test", 0, {"letters": "BIG", "score": 1 << 30, "far": 99, "date": "1999-01-01"})
        self.assertEqual(hall.decode("test", big)[2]["score"], (1 << 20) - 1)

    def test_a_table(self):
        h = self.hall()
        self.assertEqual([(e["letters"], e["score"], e["from"]) for e in h.table("w1")], [("ACE", 500, "house"), ("SLP", 100, "house")])
        self.assertEqual([h.place("w1", s) for s in (600, 500, 499, 100, 50, 0)], [1, 1, 2, 2, 3, None])
        self.assertIsNone(h.place("w9", 100))
        h.add("w1", "kx7", 500, True, date="2026-12-23")
        self.assertEqual([e["letters"] for e in h.table("w1")], ["KX7", "ACE", "SLP"])            # ahead of the house
        self.assertEqual(h.place("w1", 500), 2)                                                 # behind an equal of before
        for n in range(12):
            h.add("w1", "NEW", 200 + n)
        self.assertEqual(len(h.table("w1")), hall.PLACES)
        self.assertIsNone(h.place("w1", 150))
        again = self.hall()                                                                     # and it is there tomorrow
        self.assertEqual((again.table("w1"), again.pilot), (h.table("w1"), "NEW"))
        with open(os.path.join(self.dir.name, hall.FILE), "w") as f:
            f.write("{broken")
        self.assertEqual(len(self.hall().table("w1")), 2)

    def test_other_players(self):
        theirs = hall.Hall(data(), os.path.join(self.dir.name, "theirs"))
        code = theirs.code("w2", theirs.add("w2", "ERX", 321, True, date="2026-12-24"))
        h = self.hall()
        self.assertEqual(h.take(code.lower())[0], "w2")
        self.assertEqual([(e["letters"], e["from"]) for e in h.table("w2")], [("ERX", "guest")])
        with self.assertRaisesRegex(ValueError, "already"):
            h.take(code)
        with self.assertRaisesRegex(ValueError, "already"):
            theirs.take(code)                                                                   # one's own is no guest
        with self.assertRaisesRegex(ValueError, "version"):
            self.hall(season=3).take(code)
        for n in range(10):
            h.add("w2", "TOP", 1000 + n)
        weak = theirs.code("w2", theirs.add("w2", "LOW", 5))
        with self.assertRaisesRegex(ValueError, "not enough"):
            h.take(weak)
        with_guests = hall.Hall(data(guests=[code, "NOT-A-CODE"]), os.path.join(self.dir.name, "fresh"))        # that came with the game
        self.assertEqual([e["letters"] for e in with_guests.table("w2")], ["ERX"])
        self.assertEqual(len(hall.problems(data(guests=[code, "NOT-A-CODE"]))), 1)

    def test_letters_are_put_in(self):
        h = self.hall()
        v = hall.Visit(h, {"board": "w1", "score": 300, "won": True, "far": 0, "place": 2}, random.Random(1))
        self.assertRegex("".join(v.name), r"^[A-Z][2-9][A-Z]$")                                  # nobody has to think of any
        for k in ("k", "x", "9", "left", "left", "down", "right", "right", "up"):
            v.step(k)
        self.assertEqual("".join(v.name), "LX8")
        self.assertEqual(len(v.card(80, 24).rows), len(v.card(40, 24).rows))
        v.step("enter")
        self.assertEqual((v.at, h.table("w1")[1]["letters"], h.pilot), ("tables", "LX8", "LX8"))
        lit = [cells for cells, lit in v.card(80, 24).rows if lit]
        self.assertEqual(len(lit), 1)                                                           # the new one is lit
        v.step("c")
        self.assertEqual(hall.decode("test", v.copy)[2]["score"], 300)
        self.assertIn("52;c;", hall.copied(v.copy))
        v.step("right")
        self.assertEqual((v.board, v.shown_code()), ("w2", ""))
        v.step("e")
        for k in "abc123":
            v.step(k)
        v.step("enter")
        self.assertIn("6 of 15", v.words)
        for k in ("esc", "esc"):
            v.step(k)
        self.assertTrue(v.done)
        self.assertEqual("".join(hall.Visit(h, dict(v.run)).name), "LX8")                       # the same pilot next time

    def test_a_visit_on_a_screen(self):


        class Keys:
            keys, win = True, True

            def __init__(self, some):
                self.some = list(some)

            def get(self, wait):
                if not self.some:
                    self.keys = False
                    return None
                return self.some.pop(0)
        from engine.frame import Painter
        for unicode, (W, H) in ((True, (80, 30)), (False, (40, 16))):
            wrote = []
            screen = SimpleNamespace(size=lambda: (W, H), resized=lambda: False, unicode=unicode, paint=Painter(3), shown={},
                                     write=lambda s: None, frame=lambda rows, **k: wrote.append(rows),
                                     keys=Keys(["a", "b", "c", "enter", "c", "esc"]))
            h = self.hall()
            game = SimpleNamespace(data=h.data, wave_hall=h, world=SimpleNamespace(vars={}))
            here = hall.visit(game, screen, ["behind"] * H, {"board": "w1", "score": 700, "won": True, "far": 0, "place": 1})
            self.assertTrue(here.done)
            self.assertEqual(h.table("w1")[0]["letters"], "ABC")
            self.assertTrue(all(len(r) == W for rows in wrote for r in rows))
            if not unicode:
                self.assertTrue(all(c is None or c.isascii() for rows in wrote for r in rows for c, _, _ in r))
        cut = hall.visit(SimpleNamespace(data=h.data, wave_hall=h, world=SimpleNamespace(vars={})),
                         SimpleNamespace(size=lambda: (80, 30), resized=lambda: False, unicode=True, paint=Painter(3), shown={},
                                         write=lambda s: None, frame=lambda rows, **k: None, keys=Keys(["z", "z", "z"])),
                         [], {"board": "w2", "score": 9, "won": False, "far": 0, "place": 1})
        self.assertEqual((cut.done, h.table("w2")[0]["letters"]), (False, "ZZZ"))                 # left in the middle: it is in

    def test_in_typed_lines(self):
        h = self.hall()
        game = SimpleNamespace(data=h.data, wave_hall=h, world=SimpleNamespace(vars={}))
        out, asked = [], []

        def read(prompt):
            asked.append(prompt)
            return "kx7"
        hall.lines(game, out.append, read, {"board": "w1", "score": 200, "won": True, "far": 0, "place": 2})
        self.assertEqual(h.table("w1")[1]["letters"], "KX7")
        self.assertIn("KX7-", out[0])
        hall.lines(game, out.append, lambda prompt: None)                                        # no more lines: no matter
        self.assertIn("Second", out)

    def test_what_a_wave_brings(self):
        h = self.hall()
        said = []
        game = SimpleNamespace(data=h.data, wave_hall=h, world=h.told, say=lambda t, role=None: said.append(t))
        ended = lambda result, score: SimpleNamespace(result=result, score=score, stats=lambda: {"sector": 3})
        self.assertEqual(hall.after_wave(game, "w1", ended("lost", 200)), {"board": "w1", "score": 200, "won": False, "far": 3, "place": 2})
        for sid, stage in (("w1", ended("quit", 200)), ("w1", ended("won", 0)), ("other", ended("won", 200))):
            self.assertIsNone(hall.after_wave(game, sid, stage))
        self.assertEqual(said, [])
        self.assertIsNone(hall.after_wave(game, "w1", ended("won", 200), counts=False))
        self.assertIn("number 2", said[0])
        self.assertIsNone(hall.after_wave(SimpleNamespace(data=SimpleNamespace(config={})), "w1", ended("won", 200)))

    def test_what_is_remembered(self):
        world = SimpleNamespace(vars={"music_set": "b", "other": 1})
        h = self.hall()
        h.remember(world)
        game = SimpleNamespace(data=h.data, world=SimpleNamespace(vars={}), saves=lambda: self.dir.name)
        hall.of(game)
        self.assertEqual(game.world.vars, {"music_set": "b"})
        game.world = SimpleNamespace(vars={"music_set": "c"})                                   # what is there already stays
        self.assertIs(hall.of(game), game.wave_hall)
        self.assertEqual(game.world.vars, {"music_set": "c"})

    def test_how_it_is_said(self):
        won, lost = {"won": True, "far": 3}, {"won": False, "far": 3}
        self.assertEqual([hall.said(won, {}), hall.said(won, {"side": "send"}), hall.said(won, {"voyage": {}}), hall.said(lost, {"voyage": {}}),
                          hall.said(lost, {})], ["held", "pacified", "home", "sector 3", ""])
        self.assertEqual((hall.day_of("2026-12-23"), hall.day_of(None), hall.grouped(12345)), ("23 Dec", "", "12 345"))

    def test_what_is_wrong_with_one(self):
        self.assertEqual(hall.problems(data()), [])
        self.assertEqual(hall.problems(SimpleNamespace(config={})), [])
        wrong = data(boards=["w1", "nowhere"], season=99, house={"w1": [["TOOLONG", "x"]], "w5": [["ABC", 1]]})
        self.assertEqual(len(hall.problems(wrong)), 4)
        self.assertTrue(any("nowhere" in p for p in invaders.problems(wrong)))
        self.assertEqual(len(hall.problems(data(boards=[]))), 1)


if __name__ == "__main__":
    unittest.main()
