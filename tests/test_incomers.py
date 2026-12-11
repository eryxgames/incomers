# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""INCOMERS itself (games/incomers on engine/invaders.py): its data is sound, every wave can be won and can be
lost, the pictures fit, and it plays through CLIo's own screens - in a terminal's lines and on the web page.

Run from the CLIo tree the game is built into: ``python tools/build.py --test``."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from engine import invaders  # noqa: E402
from engine.data import GameData  # noqa: E402
from engine.invaders import FP, HALF, View, autoplay, make  # noqa: E402
from engine.realtime import Controls  # noqa: E402

GAME = os.path.join(ROOT, "games", "incomers")
HOLD = ("h1", "h2", "h3")
SEND = ("p1", "p2", "p3")


def led(data, wave, draft, leader):
    """A wave sent with ``draft`` (ranks of letters) and led by ``leader(stage) -> keys pressed this tick``."""
    st = make(data, wave)
    st.paused = None
    st.draft = {}
    for r, row in enumerate(draft):
        for c, ch in enumerate(row):
            if ch in st.legend:
                assert st.place(c, r, st.legend[ch], quiet=True), (wave, draft, c, r)
    st.launch()
    while not st.result and st.tick < 20 * 300:
        st.step(Controls(st.tick, (), leader(st)))
    return st


def aimed(st):
    """Lead from the column nearest the platform and fire when over it; a volley when its gun is locked."""
    p, low = st.plat, st.exposed()
    keys = []
    if low:
        best = min(low, key=lambda c: abs(low[c].cx - p.cx))
        if best != st.lead:
            keys.append("right" if best > st.lead else "left")
        elif low[best].cool == 0 and abs(low[best].cx - p.cx) < FP and st.tick % 3 == 0:
            keys.append("space")
    if st.command >= 2 and p.locked:
        keys.append("3")
    elif st.command >= 4:
        keys.append("2")
    return keys


def kept_away(st):
    """Turn the formation round before it comes into the camper's reach; come down when there is command."""
    formed = st.formed()
    if not formed:
        return []
    home = int(float(st.profile.get("home") or 0) * (st.W - 1) * FP) + HALF
    reach = float(st.profile.get("reach") or 0) * FP
    if st.dir < 0 and abs(min(u.x for u in formed) - home) < reach + FP and st.command >= 1:
        return ["1"]
    return ["2"] if st.command >= 3 else []


def broken_off(st):
    """Lead from the column nearest the platform, and break the leader off when it is nearly over it."""
    p, low = st.plat, st.exposed()
    if not low:
        return []
    best = min(low, key=lambda c: abs(low[c].cx - p.cx))
    if best != st.lead:
        return ["right" if best > st.lead else "left"]
    return ["4"] if st.command >= 1 and abs(low[best].cx - p.cx) < FP * 2 else []


PAGE = r"""
import json, os, re, sys, time
sys.path.insert(0, ROOT)
from engine import web
REAL = time.sleep

class Page:
    def __init__(self, keys, cols=100, rows=30):
        self.keys = [k.encode("utf-8") for k in keys]
        self.shown, self.sounds = [], []
        self.cols, self.rows = cols, rows
        self.next = 0
    def write(self, text):
        self.shown.append(text)
    def read(self, n, ms):
        if 100 < ms:                          # a wait for the terminal's own answer: it has none
            return b""
        now = time.monotonic()
        if ms < 0 or now >= self.next:        # a key now and then, as fingers give them (a wave runs by the clock)
            if self.keys:
                self.next = now + 0.12
                return self.keys.pop(0)[:n]
            if ms != 0:
                raise SystemExit(99)          # nothing left to type: the game is stopped
        elif ms > 0:
            REAL(min(ms, 50) / 1000.0)
        return b""
    def size(self):
        return (self.cols, self.rows)
    def sleep(self, ms):
        pass
    def sound(self, what, path, data, volume):
        self.sounds.append([what, os.path.basename(path)])
    def saved(self, path, data):
        pass
    def removed(self, path):
        pass

page = Page(KEYS)
code = web.run(page, ARGV, data=DATA, cache=CACHE, threads=False)
plain = re.sub(r"\x1b\[[0-9;?<>]*[a-zA-Z~]|\x1b\][^\x07]*\x07|\x1b[()][0-9A-Z]", "", "".join(page.shown))
sys.__stderr__.write(json.dumps({"code": code, "plain": plain, "sounds": page.sounds}) + "\n")
"""


def on_a_page(argv, keys):
    """Run clio.py ARGV as the browser's worker does, on a scripted page: what it showed and played."""
    import json
    import shutil
    import subprocess
    import tempfile
    tmp = tempfile.mkdtemp(prefix="incomers-web-test-")
    script = "ROOT, KEYS, ARGV, DATA, CACHE = %r, %r, %r, %r, %r\n" % (
        os.path.abspath(ROOT), keys, argv, os.path.join(tmp, "data"), os.path.join(tmp, "cache")) + PAGE
    try:
        run = subprocess.run([sys.executable, "-c", script], cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                             capture_output=True, timeout=300)
        lines = run.stderr.decode("utf-8", "replace").strip().splitlines()
        try:
            return json.loads(lines[-1])
        except (IndexError, ValueError):
            raise AssertionError("the page script failed:\n" + run.stderr.decode("utf-8", "replace")[-3000:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)

    def test_the_engine_finds_no_problems(self):
        self.assertEqual(self.data.validate(), [])

    def test_every_wave_has_its_scene_and_its_line_in_the_menu(self):
        played = {sc.get("wave") for sc in self.data.scenes.values()}
        self.assertEqual(played - {None}, set(self.data.waves))
        def gotos(items):
            for item in items:
                for e in item.get("effects", []):
                    if "goto" in e:
                        yield e["goto"]
                for g in gotos(item.get("items", [])):
                    yield g
        offered = set(gotos(self.data.menus["front"]["items"]))
        self.assertEqual(offered, set(self.data.waves))  # the simulator's modules, and the story's sets
        self.assertEqual(self.data.scenes["console"]["wave_menu"]["menu"], "front")

    def test_every_kind_has_a_picture_in_three_sizes_and_a_word_for_the_draft(self):
        letters = set()
        for kid, kind in self.data.invaders.items():
            sprite = self.data.sprites[kind["sprite"]]
            sizes = [(len(sprite["pixels"][0]), len(sprite["pixels"]))] + \
                    [(len(l["pixels"][0]), len(l["pixels"])) for l in sprite["lod"]]
            self.assertEqual(sizes, [(11, 8), (6, 4), (3, 2)], kid)
            self.assertTrue(kind["about"], kid)
            letters.add(kind["char"])
        self.assertEqual(len(letters), len(self.data.invaders))

    def test_every_skill_of_the_engine_is_used_by_somebody(self):
        used = {s["skill"] for k in self.data.invaders.values() for s in k.get("skills", [])}
        self.assertEqual(used, set(invaders.SKILLS))

    def test_the_story_is_the_same_modules_seen_another_way(self):
        st = make(self.data, "st1")
        base = make(self.data, "p1")
        self.assertTrue(st.flip)                         # your own side, at the foot of the screen
        self.assertFalse(base.flip)
        self.assertEqual((st.side, st.budget, st.roster, st.profile["name"]), ("send", base.budget, base.roster, "Sweeper"))
        self.assertIn("Recruit set 1", st.spec["intro"][0])
        st.paused = None
        st.launch()
        filed = st.stats()["draft"]
        back = make(self.data, "st3", formation=filed)   # and comes back at you, the right way up
        self.assertEqual((back.side, back.flip, len(back.units)), ("hold", False, len(st.units)))
        self.assertEqual(self.data.waves["st3"]["formation_of"], "st2")
        self.assertEqual(autoplay(make(self.data, "st3"), "ace", self.data).result, "won")   # with nothing filed: HOLD 2

    def test_a_default_draft_is_within_its_budget(self):
        for wid in SEND:
            st = make(self.data, wid)
            self.assertTrue(st.draft, wid)
            self.assertLessEqual(st.spent(), st.budget, wid)
            self.assertTrue(st.profile.get("hint"), wid)


class BalanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)

    def test_a_good_pilot_holds_every_wave(self):
        for wid in HOLD:
            st = autoplay(make(self.data, wid), "ace", self.data)
            self.assertEqual(st.result, "won", "%s: %s" % (wid, st.stats()))
            self.assertGreaterEqual(st.stats()["seconds"], 15, wid)          # and it is not over at once

    def test_a_platform_left_alone_is_lost(self):
        for wid in HOLD:
            st = make(self.data, wid)
            st.paused = None
            while not st.result and st.tick < 20 * 300:
                st.step(Controls(st.tick))
            self.assertEqual(st.result, "lost", wid)

    def test_a_formation_nobody_leads_is_spent(self):
        for wid in SEND:
            st = make(self.data, wid)
            st.paused = None
            st.launch()
            while not st.result and st.tick < 20 * 300:
                st.step(Controls(st.tick))
            self.assertEqual(st.result, "lost", wid)

    def test_each_pilot_can_be_beaten_its_own_way(self):
        # the sweeper never looks up: aimed fire from the leader
        st = led(self.data, "p1", ["gggggggg", "gggggggg"], aimed)
        self.assertEqual((st.result, st.why), ("won", "platform"), st.stats())
        # the sniper goes for what cost most and has no eyes for a rogue: nothing costly, and leaders broken off over it
        st = led(self.data, "p2", ["gggggggg", "gggggggg", "gg"], broken_off)
        self.assertEqual((st.result, st.why), ("won", "platform"), st.stats())
        # the camper keeps to its side: stay out of its reach and come down
        st = led(self.data, "p3", ["....gggg", "....gggg", "....gg", "....ssss"], kept_away)
        self.assertEqual((st.result, st.why), ("won", "landed"), st.stats())

    def test_a_run_is_the_same_every_time(self):
        a = led(self.data, "p3", ["bj...ggg", "gg...ggg", "s....gg"], aimed)
        b = led(self.data, "p3", ["bj...ggg", "gg...ggg", "s....gg"], aimed)
        self.assertEqual(a.key(), b.key())


class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)

    def test_the_drawing_drawn_is_the_one_made_for_the_window(self):
        st = make(self.data, "h3")
        view = View(st, self.data)
        for cols, rows, want in ((44, 30, (3, 2)), (80, 21, (6, 4)), (100, 27, (6, 4)), (160, 47, (11, 8))):
            sx, sy, _, _ = view.layout(cols, rows * 2)
            vs = view.versions("inv_grunt", "invader", (255, 255, 255))
            got = view.fit(vs, *view.room(sx, sy))
            self.assertEqual(got[:2], want, (cols, rows, sx, sy))
        sx, sy, _, _ = view.layout(160, 84)              # in dots a window of 80 by 24 has the pixels for the big one
        self.assertEqual(view.fit(vs, *view.room(sx, sy))[:2], (11, 8))

    def test_it_is_played_in_lines_from_the_console_and_back(self):
        from helpers import Session
        s = Session(GAME, ["wait 400"] * 3 + ["back"])    # nobody at the gun: the module resets; then the menu is left
        s.game.settings["start_level"] = "h1"
        s.start()
        game = s.game
        self.assertEqual(game.world.scene_id, "console")
        self.assertEqual(game.world.vars["waves"]["h1"]["result"], "lost")
        self.assertFalse(game.over)
        self.assertIn("Survival is optional.", s.text)
        self.assertIn("Simulator", s.text)               # the console's list, back again (asked in lines)

    def test_it_plays_on_the_web_page(self):
        # engine/web.py, as play.html's worker runs it, on a page made of a script (as tests/test_web.py has one;
        # this page is quiet while the terminal is asked how it reads keys, as a real one is)
        got = on_a_page(["incomers", "--level", "h1"], ["\r", " ", "\x1b[D", " ", "\x1b[C", " "] + [" "] * 30)
        self.assertEqual(got["code"], 99)                     # stopped when the keys ran out
        self.assertIn("HOLD 1", got["plain"])
        self.assertIn("HEAT", got["plain"])
        self.assertGreater(got["plain"].count("▀"), 400)  # the picture, in half blocks
        self.assertTrue([s for s in got["sounds"] if s[0] == "play"], got["sounds"])       # its sounds, sent to the page

    def test_its_menu_lies_over_a_wave_on_the_web_page(self):
        got = on_a_page(["incomers"], ["\r"] + [""] * 12 + ["\x1b[B", "\r"] + [""] * 8)
        plain = got["plain"]
        self.assertIn("IN/CO", plain)
        self.assertIn("SIMULATOR", plain)
        self.assertIn("They're just incoming.", plain)   # the line over the wave behind
        self.assertGreater(plain.count("▀"), 400)   # which is drawn, and goes on
        self.assertIn("HOLD 3: ON RAILS", plain)         # Simulator, chosen: its list

if __name__ == "__main__":
    unittest.main()
