# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Cover between the two sides of a wave (engine/bricks.py), and voyages before one (engine/voyage.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from engine import bricks, invaders, voyage                                       # noqa: E402
from engine.bricks import BRICK, Cover                                            # noqa: E402
from engine.invaders import FP, HALF, Pilot, Shot, View, autoplay, make, profile_of   # noqa: E402
from engine.realtime import Controls                                              # noqa: E402

KINDS = {"grunt": {"char": "g", "cost": 1, "fire": 6}, "shield": {"char": "s", "cost": 3, "hp": 2, "skills": ["armor"]},
         "bomber": {"char": "b", "cost": 4, "fire": 6, "skills": [{"skill": "bomb", "power": 1}]}}
W, H = 11, 10


class Data:
    def __init__(self, waves=None, **config):
        self.config, self.sprites, self.scenes, self.menus, self.campaigns = {"invaders": config}, {}, {}, {}, {}
        self.invaders, self.waves = KINDS, waves or {}


def keys(tick, *pressed, held=()):
    return Controls(tick, held, pressed)


def hold(cover, **more):
    st = make(Data(), dict({"side": "hold", "formation": ["gggggggg"] * 2, "field": [W, H], "ready": False, "cover": cover}, **more))
    st.paused = None
    return st


class CoverTests(unittest.TestCase):
    def test_every_cover_is_thin_and_leaves_the_landing_free(self):
        for name, spec in bricks.COVERS.items():
            c = Cover(spec, W, H)
            self.assertLessEqual(c.rows, 3, name)                       # three quarters of a slot at most
            self.assertLess(c.base, (H - 1) * FP)                       # over the platform's own row
            self.assertGreater(c.bricks(), 0, name)
            self.assertEqual(set(spec) - bricks.KEYS, set(), name)

    def test_a_whole_wall_stops_both_sides_until_it_is_open(self):
        st = hold("wall")
        self.assertFalse(st.cover.clear(st.plat.cx))
        lives = st.plat.lives
        for _ in range(3):                                              # from above: two shots open it, the third is through
            st.shots = [Shot(st.plat.cx, 5 * FP, 0, FP // 2, "invader")]
            for _ in range(12):
                st._shots()
        self.assertTrue(st.cover.clear(st.plat.cx))
        self.assertEqual(st.plat.lives, lives - 1)
        self.assertFalse(st.cover.clear(st.plat.cx + 2 * FP))           # only there

    def test_the_platform_opens_it_from_below(self):
        st = hold("wall")
        for n in range(2):
            self.assertFalse(st.cover.clear(st.plat.cx))
            st._volley_up()
            for _ in range(4):
                st._shots()
            self.assertEqual(st.shots, [])                              # the wall had it
        self.assertTrue(st.cover.clear(st.plat.cx))

    def test_a_shot_never_skips_a_row_however_fast(self):
        for v in (30, 64, 100, 192):
            c = Cover({"fill": 1, "bite": 1}, W, H)
            y, hit = 0, None
            while y < H * FP and hit is None:
                hit = c.strike(700, y, y + v)
                y += v
            self.assertIsNotNone(hit, v)

    def test_a_bomb_opens_wide_and_a_roof_saves_the_platform(self):
        st = hold("wall")
        lives, had = st.plat.lives, st.cover.bricks()
        st.shots = [Shot(st.plat.cx, 6 * FP, 0, FP // 4, "invader", 1, 0, FP)]
        for _ in range(20):
            st._shots()
        self.assertEqual(st.plat.lives, lives)
        self.assertGreaterEqual(had - st.cover.bricks(), 12)

    def test_a_rogue_dies_in_it_and_takes_a_piece(self):
        st = hold("wall")
        u = st.units[0]
        st._loose(u)
        u.x, u.y = st.plat.x, st.cover.top - FP
        for _ in range(60):
            st._rogues()
            st._covered()
            if not u.alive:
                break
        self.assertFalse(u.alive)
        self.assertTrue(st.cover.clear(st.plat.cx))
        self.assertEqual(st.plat.hits, 0)

    def test_a_formation_walks_through_and_still_lands(self):
        st = hold("wall")
        st.oy = (H - 3) * FP + HALF
        st._place()
        st._covered()
        self.assertLess(st.cover.bricks(), 2 * W * 4)
        self.assertEqual(sum(1 for u in st.units if u.alive), 16)

    def test_a_house_too_far_gone_falls_whole(self):
        c = Cover({"rows": ["####", "####"], "fall": 50, "bite": 1, "worth": 10}, 1, H)
        self.assertEqual(len(c.blocks), 1)
        for x in (10, 80, 140):
            c.strike(x, 0, H * FP)
        self.assertEqual(c.standing(), 1)
        c.strike(200, 0, H * FP)
        self.assertEqual(c.standing(), 1)                               # half of it: just stands
        c.strike(10, 0, H * FP)
        self.assertEqual((c.standing(), c.bricks(), len(c.fell)), (0, 0, 1))

    def test_a_mending_wall_closes(self):
        c = Cover({"fill": 2, "mend": 1, "bite": 2}, W, H, 20)
        c.strike(700, 0, H * FP)
        c.strike(700, 0, H * FP)
        self.assertTrue(c.clear(700))
        for _ in range(21):
            c.step()
        self.assertFalse(c.clear(700))
        self.assertEqual(c.bricks(), 2 * W * 4)

    def test_a_convoy_moves_and_comes_round(self):
        c = Cover(bricks.COVERS["convoy"], W, H, 20)
        first = [c.clear(x) for x in range(0, W * FP, BRICK)]
        for _ in range(40):
            c.step()
        self.assertNotEqual(first, [c.clear(x) for x in range(0, W * FP, BRICK)])
        for _ in range(4000):
            c.step()
        self.assertTrue(0 <= c.shift < W * FP)

    def test_two_runs_alike(self):
        for name in bricks.COVERS:
            ends = []
            for _ in range(2):
                st = hold(name)
                autoplay(st, "ace", ticks=900)
                ends.append(st.key())
            self.assertEqual(ends[0], ends[1], name)

    def test_a_pilot_leaves_what_the_cover_stops_and_hides_when_hot(self):
        st = hold("wall")
        pilot = Pilot(st, profile_of(None, "ace"))
        st.shots = [Shot(st.plat.cx, st.cover.top - FP, 0, 20, "invader")]
        self.assertIsNone(pilot._threat())
        st.cover.burst(st.plat.cx, st.cover.top, FP // 2)
        self.assertIsNotNone(pilot._threat())
        self.assertFalse(st.cover.roof(st.plat.cx))
        st.shots, st.plat.locked, st.plat.heat = [], True, st.pv["limit"]
        for _ in range(30):
            st.plat.locked, st.plat.heat = True, st.pv["limit"]
            st.tick += 1
            st._platform(pilot.intent()[0], 0, False, smooth=True)
        self.assertTrue(st.cover.roof(st.plat.cx))

    def test_who_chooses_it(self):
        data = Data({"w": {"formation": ["gg"], "cover": "city"}}, covers={"mine": {"fill": 1}})
        self.assertEqual(make(data, "w").cover.name, "City")
        self.assertIsNone(make(data, "w", cover="none").cover)
        self.assertEqual(make(data, "w", cover="mine").cover.rows, 1)
        self.assertEqual(make(data, dict(data.waves["w"], cover={"like": "wall", "fill": 3})).cover.rows, 3)

        class World:
            vars = {"wave_cover": "auto"}
        self.assertIsNone(bricks.player_cover(World))
        World.vars = {"wave_cover": "wall"}
        self.assertEqual(bricks.player_cover(World), "wall")

    def test_it_is_drawn_in_every_way(self):
        for name in bricks.COVERS:
            st = hold(name)
            bare = View(hold("none"))
            v = View(st)
            for cols, rows in ((44, 14), (80, 22), (150, 44)):
                self.assertNotEqual(v.pixels(cols, rows), bare.pixels(cols, rows), name)
                self.assertNotEqual(v.dots(cols, rows), bare.dots(cols, rows))
            text = "\n".join("".join(c[0] for c in r) for r in v.glyphs(44, 12, color=False, unicode=False))
            self.assertIn("#", text)

    def test_what_is_wrong_is_said(self):
        waves = {"a": {"formation": ["gg"], "cover": "moat"}, "b": {"formation": ["gg"], "cover": {"like": "moat", "tall": 3, "rows": "x"}}}
        text = "\n".join(invaders.problems(Data(waves)))
        for part in ("cover 'moat' is not one of", "like 'moat'", "cover 'tall' is not one of", "cover's rows should be"):
            self.assertIn(part, text)
        self.assertEqual(invaders.problems(Data({"a": {"formation": ["gg"], "cover": "city"}})), [])


SECTORS = [{"seconds": 10, "speed": 2.5, "rock": 4, "mine": 1, "picket": 1, "core": 5, "strays": "gsg", "gates": ["gg | b"]},
           {"seconds": 10, "speed": 2.5, "rock": 3, "drone": 2, "core": 2, "strays": "gb", "gates": [["ggg", "s"]]}]


def sail(recruit="depot", exact=True, **more):
    spec = {"side": "send", "field": [W, H], "roster": ["grunt", "shield", "bomber"], "profile": "ace", "ready": False,
            "platform": {"lives": 3}, "view": {"flip": True}, "voyage": dict({"start": "g", "sectors": SECTORS}, **more)}
    st = make(Data(), spec, exact=exact, recruit=recruit)
    st.paused = None
    return st


class VoyageTests(unittest.TestCase):
    def test_one_sets_out_and_is_a_formation(self):
        st = sail()
        self.assertIsInstance(st, voyage.Voyage)
        self.assertEqual((st.phase, len(st.formed()), len(st.rogues())), ("fly", 1, 0))
        self.assertIs(st.leader(), st.units[0])
        for t in range(20):
            st.step(keys(t))
        self.assertEqual(len(st.formed()), 1)

    def test_it_flies_all_four_ways_and_stays_in_the_field(self):
        for name, axis, way in (("left", "ox", -1), ("right", "ox", 1), ("up", "oy", 1), ("down", "oy", -1)):   # (seen from behind)
            st = sail()
            st._hold_in(4 * FP, 2 * FP)
            was = getattr(st, axis)
            st.step(keys(0, name))
            self.assertEqual(getattr(st, axis) - was, way * HALF, name)
            for t in range(1, 200):
                st.step(keys(t, held=(name,)))
                u = st.flag
                if u is None or not u.alive:
                    break
                self.assertTrue(0 <= u.x <= (W - 1) * FP and 0 <= u.y <= (H - 1) * FP)

    def test_the_course_is_the_same_whoever_flies_and_however_it_grows(self):
        rocks = []
        for r in voyage.RECRUITS:
            st = sail(r)
            rocks.append([e for e in st.course if e[1] in voyage.HAZARDS])
        self.assertEqual(rocks[0], rocks[1])
        self.assertEqual(rocks[0], rocks[2])
        self.assertEqual(rocks[0], rocks[3])
        self.assertNotEqual(sail(seed=2).course, sail(seed=3).course)

    def test_two_runs_alike(self):
        for r in voyage.RECRUITS:
            ends = []
            for _ in range(2):
                st = sail(r)
                for t in range(700):
                    st.step(keys(t, *(["left"] if t % 37 == 0 else ["right"] if t % 23 == 0 else ["1", "enter"] if t % 50 == 0 else []),
                                 held=("space",)))
                ends.append(st.key())
            self.assertEqual(ends[0], ends[1], r)

    def clear(self, st):
        """The rest of a sector with nothing in the way."""
        st.course, st.things, st.next = [], [], 0
        st.at = st.length

    def test_a_depot_sells_a_formation_for_cores(self):
        st = sail("depot", toll=1)
        st.points = 6
        self.clear(st)
        st.step(keys(0))
        self.assertEqual((st.phase, st.budget - st.spent()), ("draft", 5))
        st.step(keys(1, "right"))
        st.step(keys(2, "space"))
        st.step(keys(3, "3"))
        st.step(keys(4, "right"))
        st.step(keys(5, "space"))
        st.step(keys(6, "enter"))
        self.assertEqual((st.phase, st.sector, st.points), ("fly", 1, 0))
        self.assertEqual(sorted(u.kind for u in st.formed()), ["bomber", "grunt", "grunt"])
        self.assertEqual(st.stats()["joined"], 2)

    def test_with_no_cores_the_depot_stays_shut(self):
        st = sail("depot")
        self.clear(st)
        st.step(keys(0))
        self.assertEqual((st.phase, st.sector), ("fly", 1))

    def test_one_is_called_in_at_once_if_there_is_enough(self):
        st = sail("call")
        st.points = 4
        st.step(keys(0, "2"))
        self.assertEqual((len(st.formed()), st.points), (2, 1))
        st.step(keys(1, "2"))
        self.assertEqual((len(st.formed()), st.points), (2, 1))
        self.assertTrue(st.calls()[1][0].startswith("2 "))

    def test_a_stray_joins_where_it_is_touched(self):
        for dx, dy, slot in ((FP // 2, 0, (1, 0)), (-FP // 2, 0, (-1, 0)), (0, FP // 2, (0, 1))):
            st = sail("docking")
            st._hold_in(5 * FP, 3 * FP)
            u = st.units[0]
            st.things = [voyage.Thing("stray", st.specs["stray"], u.x + dx, u.y + dy, 1, "shield")]
            st._touch()
            self.assertEqual([(o.kind, o.c - u.c, o.r - u.r) for o in st.formed() if o is not u], [("shield",) + slot])

    def test_a_gate_gives_those_of_its_side(self):
        for x, n in ((1, 2), (9, 1)):
            st = sail("gates")
            st._hold_in(x * FP, FP)
            st.things = [voyage.Thing("gate", st.specs["gate"], 0, st.flag.y, 1, (0, ("grunt", "grunt"))),
                         voyage.Thing("gate", st.specs["gate"], 0, st.flag.y, 2, (1, ("bomber",)))]
            st._touch()
            self.assertEqual(len(st.formed()) - 1, n)
            self.assertFalse(any(t.alive for t in st.things))

    def test_it_never_grows_past_its_most(self):
        st = sail("docking", most=[3, 2])
        self.assertEqual(sum(1 for _ in range(20) if st.join("grunt")), 5)
        self.assertEqual(len({(u.c, u.r) for u in st.formed()}), 6)

    def test_what_it_runs_into_costs_one_and_armour_helps(self):
        st = sail("docking")
        st.join("grunt")
        u = st.flag
        st.things = [voyage.Thing("rock", st.specs["rock"], u.x, u.y, 1)]
        st._touch()
        self.assertFalse(u.alive)
        self.assertEqual(len(st.formed()), 1)                           # the other leads now
        self.assertIsNot(st.flag, u)
        st = sail("docking", start="s")
        st.things = [voyage.Thing("rock", st.specs["rock"], st.flag.x, st.flag.y, 1)]
        st._touch()
        self.assertTrue(st.flag.alive)

    def test_the_last_one_never_leaves_and_its_loss_ends_it(self):
        st = sail()
        st._hit_unit(st.flag, 9, True)
        st.step(keys(0))
        self.assertEqual((st.result, st.why), ("lost", "spent"))
        self.assertIn("LOST IN SECTOR 1 OF 2", View(st).banner()[0][0])

    def test_guns_fire_held_or_by_themselves(self):
        st = sail(exact=True)
        for t in range(5):
            st.step(keys(t))
        self.assertEqual([s for s in st.shots if s.owner == "invader"], [])
        st.step(keys(9, "space", held=("space",)))
        self.assertTrue([s for s in st.shots if s.owner == "invader"])
        for st in (sail(exact=False), sail(exact=True)):
            st.handheld = st.exact                                      # a terminal without releases; a phone
            st.step(keys(0))
            self.assertTrue([s for s in st.shots if s.owner == "invader"])

    def test_at_the_end_there_is_a_planet_and_a_wave_like_any_other(self):
        st = sail("docking")
        for _ in range(7):
            st.join("grunt")
        for _ in range(2):
            self.clear(st)
            st.step(keys(0))
        self.assertEqual(st.phase, "arrive")
        n = 0
        while st.phase == "arrive" and n < 200:
            st.step(keys(n))
            n += 1
        self.assertEqual((st.phase, st.rise), ("play", 0))
        self.assertTrue(st.direct)
        self.assertEqual(min(u.c for u in st.units), 0)
        self.assertEqual(st.oy, HALF)
        while not st.result and n < 6000:
            st.step(keys(n, *(["down"] if st.command >= 2 else []), held=("space",)))
            n += 1
        self.assertIn(st.result, ("won", "lost"))
        s = st.stats()
        self.assertTrue(s["reached"])
        self.assertEqual((s["sector"], s["sectors"], s["recruit"]), (2, 2, "docking"))

    def test_a_planet_on_the_way_is_left_behind_with_who_landed(self):
        P = {"name": "HUT", "profile": "sweeper", "cover": "bunkers", "land": 2, "platform": {"lives": 1}, "gift": "s"}
        for r in voyage.RECRUITS:
            st = sail(r, sectors=[SECTORS[0], {"planet": P}, SECTORS[1]])
            for _ in range(5):
                st.join("grunt")
            self.clear(st)
            n = 0
            while st.phase != "play" and n < 200:
                st.step(keys(n, "enter"))
                n += 1
            self.assertEqual((st.phase, st.name, st.land_need, st.plat.lives, len(st.sectors)), ("play", "HUT", 2, 1, 2), r)
            self.assertFalse(st.stats()["reached"])
            before, points = len(st.formed()), st.points
            for u in st.formed()[-2:]:                                  # two of them land
                u.alive, u.landed = False, True
                st.landed += 1
            st._goal()
            self.assertEqual((st.phase, st.result), ("leave", None))
            st.step(keys(n))
            self.assertEqual(st.pacified, 1)
            if r in ("depot", "call"):                                  # the gift is a price in cores there
                self.assertEqual((len(st.formed()), st.points - points), (before, 3))
            else:
                self.assertEqual(len(st.formed()), before + 1)
            while st.phase == "leave":
                st.step(keys(n))
            self.assertIn(st.phase, ("draft", "fly"))
            if st.phase == "draft":
                st.step(keys(n, "enter"))
            self.assertEqual((st.phase, st.sector, st.name), ("fly", 1, st.whole_name))

    def test_winning_with_the_last_one_still_leaves_one(self):
        st = sail("docking", sectors=[SECTORS[0], {"planet": {"platform": {"lives": 1}}}, SECTORS[1]])
        self.clear(st)
        n = 0
        while st.phase != "play":
            st.step(keys(n))
            n += 1
        u = st.formed()[0]
        u.alive = False                                                 # it went down on the platform, and that was that
        st._hurt_platform("ram")
        st._goal()
        st.step(keys(n))
        self.assertEqual((st.result, st.phase, len(st.formed())), (None, "leave", 1))

    def test_a_belt_has_a_gap_and_a_swarm_is_five(self):
        st = sail(sectors=[{"seconds": 10, "rock": 0, "core": 0, "belt": 1, "swarm": 1}])
        rocks = [e for e in st.course if e[1] == "rock"]
        free = sorted(set(range(W)) - {e[2] // FP for e in rocks})
        self.assertEqual((len(rocks), len(free)), (W - voyage.GAP, voyage.GAP))
        self.assertEqual(free, list(range(free[0], free[0] + voyage.GAP)))
        self.assertEqual(sum(1 for e in st.course if e[1] == "drone"), 5)

    def test_the_music_follows_it(self):
        st = sail(sectors=[dict(SECTORS[0], music="own"), SECTORS[1]])
        st.spec["music"] = {"play": "p", "fly": "f", "planet": "x"}
        self.assertEqual(st.track(), "own")
        self.clear(st)
        st.step(keys(0))
        self.assertEqual((st.sector, st.track()), (1, "f"))
        self.clear(st)
        st.step(keys(1))
        self.assertEqual((st.phase, st.track()), ("arrive", "x"))
        w = hold("none", music={"play": "p", "rush": "r"})
        self.assertEqual(w.track(), "p")
        for u in w.units[:12]:
            u.alive = False
        self.assertEqual(w.track(), "r")
        self.assertEqual(hold("none", music="one").track(), "one")
        self.assertIsNone(hold("none").track())

    def test_and_so_does_its_melody(self):
        w = hold("none", music={"play": "p", "rush": "r"}, melody={"play": "none", "rush": "low"})
        self.assertEqual(w.tracks(), [{"track": "p", "melody": "none"}, {"track": "r", "melody": "low"}])
        self.assertEqual(w.track(), w.tracks()[0])
        self.assertEqual(hold("none", music="one", melody="full").track(), {"track": "one", "melody": "full"})
        self.assertIsNone(hold("none", melody="full").track())
        st = sail(sectors=[SECTORS[0], {"planet": {"melody": "low"}}, dict(SECTORS[1], melody="full")])
        st.spec.update(music={"play": "p", "fly": "f", "planet": "x"}, melody={"fly": "none", "planet": "full"})
        self.assertEqual([(t["track"], t["melody"]) for t in st.tracks()], [("f", "none"), ("x", "low"), ("f", "full"), ("x", "full")])
        self.assertEqual(st.track(), st.tracks()[0])

    def test_it_is_drawn_in_every_way(self):
        for r in voyage.RECRUITS:
            st = sail(r)
            v = View(st)
            for t in range(120):
                st.step(keys(t))
            for flip in (True, False):
                st.look({"flip": flip})
                for cols, rows in ((44, 14), (80, 22), (150, 44)):
                    self.assertEqual(len(v.pixels(cols, rows)), rows)
                    self.assertEqual(len(v.dots(cols, rows)), rows)
                    self.assertEqual(len(v.glyphs(cols, rows)), rows)
                self.assertTrue(v.slot_cells(80, 22))
            self.assertIn("SECTOR 1/2", "".join(t for t, _ in v.hud()))
            self.assertIn("fly", invaders.help_line(st))
            self.assertTrue(invaders.help_lines(st))

    def test_what_is_wrong_is_said(self):
        waves = {"a": {"side": "hold", "formation": ["g"], "voyage": {"recruit": "luck", "start": "?", "far": 1, "sectors": [
            {"rock": -1, "moon": 2, "strays": "g?", "gates": ["g", "? | g"]}]}},
            "b": {"side": "send", "voyage": {}}}
        waves["c"] = {"side": "send", "voyage": {"sectors": [{"planet": {"cover": "moat", "moon": 1, "gift": "?", "profile": "nobody"}}]}}
        text = "\n".join(invaders.problems(Data(waves)))
        for part in ("cover 'moat' is not one of", "a planet's 'moon'", "a gift no invader has", "pilot 'nobody'", "its last leg is a planet",
                     "only a wave that is sent", "recruit should be one of", "nobody sets out", "voyage 'far'", "rock should be",
                     "'moon' is not one of", "strays no invader has: ?", "gates come two by two", "gate with characters",
                     "a voyage needs sectors"):
            self.assertIn(part, text)

    def test_the_editor_knows_both(self):
        from engine import schema
        f = {x["key"]: x for x in schema.BY_FILE["waves"]["fields"]}
        self.assertEqual(set(f["cover"]["options"]), set(bricks.COVERS) | {"none"})
        v = {x["key"]: x for x in f["voyage"]["fields"]}
        self.assertEqual(set(v["recruit"]["options"]), set(voyage.RECRUITS))
        self.assertLessEqual({x["key"] for x in v["sectors"]["fields"]}, set(voyage.SECTOR) | {"planet"})
        planet = next(x for x in v["sectors"]["fields"] if x["key"] == "planet")
        self.assertLessEqual({x["key"] for x in planet["fields"]}, set(voyage.PLANET))


if __name__ == "__main__":
    unittest.main()
