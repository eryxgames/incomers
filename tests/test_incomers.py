# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""INCOMERS itself (games/incomers on engine/invaders.py): its data is sound, every wave can be won and can be
lost, the pictures fit, and it plays through CLIo's own screens - in a terminal's lines and on the web page.

Run from the CLIo tree the game is built into: ``python tools/build.py --test``."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from engine import bricks, invaders, voyage  # noqa: E402
from engine.data import GameData  # noqa: E402
from engine.invaders import FP, HALF, View, autoplay, make  # noqa: E402
from engine.realtime import Controls  # noqa: E402

GAME = os.path.join(ROOT, "games", "incomers")
REPO = os.environ.get("INCOMERS_REPO") or ROOT                # (the tests run in the CLIo tree the game is built into)
HOLD = ("h1", "h2", "h3")
SEND = ("p1", "p2", "p3")


def led(data, wave, draft, leader, lead=None):
    """A wave sent with ``draft`` (ranks of letters; None: as it comes) and led by ``leader(stage) -> keys pressed
    this tick``. ``lead``: ``direct`` to lead it by hand."""
    st = make(data, wave, lead=lead)
    st.paused = None
    if draft is not None:
        st.draft = {}
    for r, row in enumerate(draft or []):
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


def by_hand(st):
    """Led by hand: a step aside when a shot is about to hit the middle of a column (it then goes between two),
    and a shot from the nearest gun when the platform is under it."""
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


def idle(st):
    return []


PAGE = r"""
import json, os, re, sys, time
sys.path.insert(0, ROOT)
from engine.audio import synth
synth.render_song = lambda song, *more: [0.1] * 4000      # (the songs are baked for a real page; none is heard here)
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
        run = subprocess.run([sys.executable, "-c", script], cwd=ROOT, env=dict(os.environ, PYTHONIOENCODING="utf-8", CLIO_RENDER="here"),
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
        self.assertEqual(offered, set(self.data.waves) | {"story"})      # the simulator's modules, and the story
        self.assertEqual(self.data.scenes["story"]["campaign"], "recruit")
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

    def test_the_story_is_one_file_of_sets_that_are_the_modules_seen_another_way(self):
        steps = invaders.steps_of(self.data.campaigns["recruit"])
        self.assertEqual([st["id"] for st in steps], ["set1", "set2", "set3"])
        for st in steps:
            self.assertTrue(st["intro"] and st["won"] and st["lost"], st["id"])
        one = make(self.data, invaders.step_wave(steps[0]), name="set1")
        base = make(self.data, "p1")
        self.assertTrue(one.flip)                        # your own side, at the foot of the screen
        self.assertFalse(base.flip)
        self.assertEqual((one.side, one.budget, one.roster, one.profile["name"]), ("send", base.budget, base.roster, "Sweeper"))
        two = make(self.data, invaders.step_wave(steps[1]), name="set2")
        two.paused = None
        two.launch()
        two.landed = 1                                   # one through: the feed is "corrected"
        two._happen()
        self.assertEqual((two.flip, two.view["tint"]), (False, "amber"))
        self.assertIn("FEED CORRECTED", two.note[0])
        filed = two.stats()["draft"]
        self.assertEqual(steps[2]["formation_of"], "set2")
        back = make(self.data, invaders.step_wave(steps[2]), name="set3", formation=filed)   # and comes back at you
        self.assertEqual((back.side, back.flip, len(back.units)), ("hold", False, len(two.units)))
        fresh = make(self.data, invaders.step_wave(steps[2]), name="set3")                 # with nothing filed: HOLD 2
        self.assertEqual(autoplay(fresh, "ace", self.data).result, "won")

    def test_a_locked_gun_shows_red(self):
        st = make(self.data, "h1")
        st.paused = None
        st.plat.heat, st.plat.locked = st.pv["limit"], True
        st.step(Controls(0))
        self.assertEqual(st.view["tint"], "red")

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
        # the sniper goes for what cost most: nothing costly for it to choose, and aimed fire while it hunts
        st = led(self.data, "p2", ["gggggggg", "gggggggg", "gg"], aimed)
        self.assertEqual((st.result, st.why), ("won", "platform"), st.stats())
        # the camper keeps to its side: stay out of its reach and come down
        st = led(self.data, "p3", ["....gggg"] * 5, kept_away)
        self.assertEqual((st.result, st.why), ("won", "landed"), st.stats())

    def test_led_by_hand_each_wave_can_be_won_and_none_wins_itself(self):
        mass = ["gggggggg", "gggggggg", "gggggggg", "gggg"]
        for wid, draft in (("p1", None), ("p2", mass), ("p3", mass)):
            st = led(self.data, wid, None, idle, lead="direct")
            self.assertTrue(st.direct)
            self.assertEqual(st.result, "lost", wid)     # nobody at the arrows: it only comes on, and is shot away
            st = led(self.data, wid, draft, by_hand, lead="direct")
            self.assertEqual(st.result, "won", "%s: %s" % (wid, st.stats()))
            self.assertEqual(st.stats()["lead"], "direct")
        self.assertGreater(make(self.data, "p2", lead="direct").budget, make(self.data, "p2").budget)

    def test_a_run_is_the_same_every_time(self):
        a = led(self.data, "p3", ["bj...ggg", "gg...ggg", "s....gg"], aimed)
        b = led(self.data, "p3", ["bj...ggg", "gg...ggg", "s....gg"], aimed)
        self.assertEqual(a.key(), b.key())


def flier(st):
    """A plain way through space: out of the way of what comes, towards what is worth having; ``(pressed, held)``."""
    if st.phase == "draft":
        for c, r in sorted(((c, r) for c in range(st.grid[0]) for r in range(2)), key=lambda k: (k[1], abs(k[0] - 4))):
            if (c, r) not in st.draft:
                st.place(c, r, "grunt", quiet=True)
        return ["enter"], ()
    if st.phase == "play":
        g, p = st.gun(), st.plat
        return (["space"] if g is not None and abs(p.cx - g.cx) < FP // 2 else []) + (["down"] if st.command >= 4 else []), ()
    if st.phase in ("arrive", "leave") or st.tick % 3:
        return [], ("space",)
    units = st.formed()
    good = [t for t in st.things if t.kind in ("core", "stray") and t.y > st.flag.y - FP]
    gates = [t for t in st.things if t.kind == "gate"][:2]
    want = min(good, key=lambda t: t.y).cx if good else st.flag.cx
    if gates:
        want = (max(gates, key=lambda g: len(g.what[1])).what[0] * 2 + 1) * st.W * FP // 4

    def cost(way):
        bad = 0
        for u in units:
            x = u.x + way * HALF
            bad += sum(20 for t in st.things if t.kind in voyage.HAZARDS and abs(x - t.x) < FP and -FP < t.y - u.y < 4 * FP)
            bad += sum(8 for s in st.shots if s.owner == "platform" and x < s.x < x + FP and 0 < s.y - u.y < 4 * FP)
        return bad * 1000 + min(abs(u.cx + way * HALF - want) for u in units), abs(way), way
    way = min(cost(w) for w in (0, -1, 1))[2]
    keys = [{-1: "left", 1: "right"}[way]] if way else []
    return keys + (["1"] if st.recruit == "call" and st.points >= st.fee("grunt") else []), ("space",)


class TrialTests(unittest.TestCase):
    """What the Test lab offers: every cover on every module, every way to grow on the arcade's course."""
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)

    def test_the_lab_offers_what_there_is(self):
        lab = next(i for i in self.data.menus["front"]["items"] if i.get("id") == "lab")
        rows = {i["var"]: [c[0] for c in i["choices"]] for i in lab["items"] if i.get("kind") == "cycle"}
        self.assertEqual(rows[bricks.VAR], ["auto", "none"] + list(bricks.COVERS))
        self.assertEqual(rows[voyage.VAR], ["auto"] + list(voyage.RECRUITS))
        for i in lab["items"]:
            for e in i.get("effects") or []:
                self.assertTrue(self.data.scenes[e["goto"]].get("wave") in self.data.waves)

    def test_no_cover_makes_the_first_module_hopeless_or_endless(self):
        for name in bricks.COVERS:
            st = autoplay(make(self.data, "h1", cover=name), "ace", self.data)
            self.assertEqual(st.result, "won", name)
        for name in bricks.COVERS:
            for wave in HOLD + SEND:
                st = autoplay(make(self.data, dict(invaders.spec_of(self.data, wave), side="hold"), cover=name, name=wave), "sniper", self.data)
                self.assertIn(st.result, ("won", "lost"), (name, wave))

    def test_every_way_to_grow_comes_to_the_planet(self):
        for way in voyage.RECRUITS:
            st = make(self.data, "arcade", recruit=way, exact=True)
            st.paused = None
            while not st.result and st.tick < 20 * 400:
                keys, held = flier(st)
                st.step(Controls(st.tick, held, keys))
            s = st.stats()
            self.assertTrue(s["reached"], (way, s))
            self.assertGreaterEqual(s["joined"], 6, way)
            self.assertIn(st.result, ("won", "lost"))
            self.assertTrue(60 < s["seconds"] < 240, s["seconds"])

    def test_the_long_way_has_three_planets_and_can_be_gone(self):
        far = []
        for way in voyage.RECRUITS:
            st = make(self.data, "arcade_long", recruit=way, exact=True)
            self.assertEqual((len(st.sectors), sum(1 for s in st.legs if "planet" in s)), (7, 2))
            st.paused = None
            while not st.result and st.tick < 20 * 700:
                keys, held = flier(st)
                st.step(Controls(st.tick, held, keys))
            s = st.stats()
            self.assertIn(st.result, ("won", "lost"), way)
            self.assertTrue(s["over_planet"] or s["pacified"], (way, s))      # its course is kind to a beginner: nobody is lost
            far.append(s["pacified"])                                          # among the first rocks (one in 24 is not)
        self.assertGreaterEqual(max(far), 1, far)

    def test_one_that_does_nothing_does_not(self):
        for way in voyage.RECRUITS:
            st = make(self.data, "arcade", recruit=way, exact=True)
            st.paused = None
            while not st.result and st.tick < 20 * 400:
                st.step(Controls(st.tick, (), ["enter"] if st.phase == "draft" else ()))
            self.assertEqual(st.result, "lost", way)


class HallTests(unittest.TestCase):
    """The hall of fame: a table for every run and module, with somebody in it to beat, and room for a beginner."""
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)

    def test_its_tables(self):
        from engine import hall
        self.assertEqual(hall.problems(self.data), [])
        with tempfile.TemporaryDirectory() as d:
            h = hall.Hall(self.data, d)
            self.assertEqual(sorted(h.boards), sorted(self.data.waves))
            self.assertEqual(h.boards[:8], ["arcade", "arcade_long", "h1", "h2", "h3", "p1", "p2", "p3"])   # (codes count on it)
            for b in h.boards:
                table = h.table(b)
                scores = [e["score"] for e in table]
                self.assertEqual(scores, sorted(set(scores), reverse=True), b)
                self.assertLess(len(table), hall.PLACES, b)                                  # a first run comes in, whatever it is
                self.assertEqual(h.place(b, 1), len(table) + 1, b)

    def test_its_way_in(self):
        items = self.data.menus["front"]["items"]
        self.assertEqual([i["id"] for i in items], ["story", "arcade", "simulator", "hall", "lab", "options", "quit"])
        self.assertNotIn("wave_cover", self.data.config["invaders"]["hall"]["keep"])         # (no run counts under it)


class SoundtrackTests(unittest.TestCase):
    """Every soundtrack has a piece for every moment, and the browser version's files are of the songs as they are."""
    ROLES = {"console", "battle", "rush", "fly", "planet"}

    @classmethod
    def setUpClass(cls):
        cls.data = GameData(GAME)
        cls.sets = cls.data.config["music_sets"]

    def test_each_has_them_all(self):
        self.assertIn(self.data.config["music_set"], self.sets)
        self.assertEqual(set(self.data.config["invaders"]["music"].values()) | {"console"}, self.ROLES)
        for name, tracks in self.sets.items():
            self.assertEqual(set(tracks) - {"name", "about", "melody"}, self.ROLES, name)
            for role in self.ROLES:
                track = tracks[role]
                self.assertTrue(isinstance(track, dict) and "generate" in track or track in self.data.songs, (name, role))
        used = {t for s in self.sets.values() for t in s.values() if isinstance(t, str)}
        self.assertEqual(set(self.data.songs) - used, set())

    def test_the_melody_comes_nearer_as_you_go(self):
        def heard(wave, *moods):
            st = make(self.data, wave)
            return [(st._scored(m) if m else st.track())["melody"] if isinstance(st._scored(m or "play"), dict) else None for m in moods]
        self.assertEqual(self.data.config["music_melody"], "none")
        self.assertEqual([heard(w, "play", "rush") for w in HOLD], [[None, None], ["none", "low"], ["full", "full"]])
        self.assertEqual([heard(w, "play", "rush") for w in SEND], [[None, None], ["none", "low"], ["full", "full"]])
        st = make(self.data, "arcade_long")
        legs = [(leg.get("planet") or leg).get("melody") or "none" for leg in st.legs] + [st._scored("planet")["melody"]]
        self.assertEqual(legs, sorted(legs, key=["none", "low", "full"].index))              # it never goes back
        self.assertEqual(len(st.tracks()), 6)
        for name, song in self.data.songs.items():                                            # and each song says what it is
            self.assertEqual(set(song["melody"]), {"low", "none"}, name)
            for mix in song["melody"].values():
                self.assertLessEqual(set(mix) - {"volume"}, set(song["instruments"]), name)

    def test_the_menus_offer_them(self):
        found = []

        def walk(items):
            for i in items or []:
                if i.get("var") == "music_set":
                    found.append([c[0] for c in i["choices"]])
                if i.get("var") == "music_melody":
                    self.assertEqual({c[0] for c in i["choices"]}, {"auto", "full", "low", "none"})
                    found[-1].append("melody")
                if i.get("var") == "wave_listen":
                    self.assertEqual({c[0] for c in i["choices"]}, self.ROLES)
                walk(i.get("items"))
        walk(self.data.menus["front"]["items"])
        self.assertTrue(found)
        for choices in found:
            self.assertEqual(choices, list(self.sets) + ["melody"])

    def test_the_songs_are_songs(self):
        from engine.audio import synth
        for name, song in self.data.songs.items():
            lengths = {}
            for pattern in song["patterns"].values():
                for track, text in pattern.items():
                    self.assertIn(track, song["instruments"], name)
            self.assertTrue(all(p in song["patterns"] for p in song["sequence"]), name)
            self.assertTrue(0 < song["volume"] <= 1, name)
        short = min(self.data.songs, key=lambda n: len(json.dumps(self.data.songs[n])))
        got = synth.render_song(self.data.songs[short])
        self.assertGreater(len(got), 15 * synth.RATE)
        self.assertGreater(max(abs(v) for v in got[::50]), 0.1)

    @unittest.skipUnless(os.path.isdir(os.path.join(REPO, "soundtrack", "baked")), "only in the repository")
    def test_what_is_baked_is_not_stale(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import build
        with open(os.path.join(REPO, "soundtrack", "baked", "baked.json"), encoding="utf-8") as f:
            have = json.load(f)
        self.assertEqual({n: m for n, (_s, m) in build.baked_tracks().items()}, have, "run: python soundtrack/make.py --bake")
        for name in have:
            self.assertTrue(os.path.exists(os.path.join(REPO, "soundtrack", "baked", name + ".ogg")), name)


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
        got = on_a_page(["incomers"], ["\r"] + [""] * 12 + ["\x1b[B", "\x1b[B", "\r"] + [""] * 8)
        plain = got["plain"]
        self.assertIn("IN/CO", plain)
        self.assertIn("SIMULATOR", plain)
        self.assertIn("They're just incoming.", plain)   # the line over the wave behind
        self.assertGreater(plain.count("▀"), 400)   # which is drawn, and goes on
        self.assertIn("HOLD 3: ON RAILS", plain)         # Simulator, chosen: its list

if __name__ == "__main__":
    unittest.main()
