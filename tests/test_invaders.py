# SPDX-License-Identifier: Apache-2.0
# Copyright 2024-2026 Daniel Sandner
"""Waves of invaders (engine/invaders.py): the formation's beat, edges and landing; rogues; the platform's
steps, slides, heat and mods; skills; the draft and the leader's orders of the side that sends; the pilots;
the pictures at every width; runs played back from their keys; a game's check."""
import io
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from engine import invaders  # noqa: E402
from engine.invaders import FP, HALF, Pilot, Runner, Stage, View, autoplay, parse_moves, play_frame, play_text  # noqa: E402
from engine.keys import PRESS, RELEASE, KeyEvent, ScriptedKeys  # noqa: E402
from engine.realtime import Clock, Controls, FakeClock, replay  # noqa: E402
from engine.term import Term  # noqa: E402

KINDS = {"grunt": {"char": "g", "fire": 0}, "gun": {"char": "f", "fire": 1.0},
         "shield": {"char": "s", "hp": 2, "fire": 0, "cost": 3, "skills": [{"skill": "armor", "power": 1.0}]},
         "bomber": {"char": "b", "fire": 1.0, "cost": 4, "skills": [{"skill": "bomb", "power": 1.5}]},
         "diver": {"char": "d", "fire": 0, "cost": 2, "skills": [{"skill": "dive", "every": 1}]},
         "jammer": {"char": "j", "fire": 0, "cost": 4, "skills": [{"skill": "jam", "power": 100}]},
         "carrier": {"char": "c", "fire": 0, "cost": 4, "skills": [{"skill": "split", "into": "grunt", "count": 2}]},
         "marker": {"char": "m", "fire": 0, "cost": 3, "skills": [{"skill": "mark", "power": 0.5}]},
         "prize": {"char": "p", "fire": 0, "drops": "spread"}}


def stage(rows=(), **spec):
    spec.setdefault("kinds", KINDS)
    st = Stage(dict({"formation": list(rows)}, **spec))
    st.paused = None
    return st


def press(st, *keys, n=1):
    """Press ``keys`` (let go at once), then ``n - 1`` ticks with nothing."""
    st.step(Controls(st.tick, (), keys))
    for _ in range(n - 1):
        st.step(Controls(st.tick))
    return st


def hold(st, keys, n):
    for i in range(n):
        st.step(Controls(st.tick, keys, keys if i == 0 else ()))
    return st


def wait(st, n=1):
    for _ in range(n):
        st.step(Controls(st.tick))
    return st


def unit_at(st, c, r):
    return next(u for u in st.units if u.alive and not u.rogue and (u.c, u.r) == (c, r))


class FormationTests(unittest.TestCase):
    def test_it_steps_on_the_beat_and_comes_down_at_an_edge(self):
        st = stage(["gggggggg", "gggggggg"])
        x0, y0 = st.ox, st.oy
        wait(st, st.beat_slow)
        self.assertEqual((st.ox, st.oy, st.beats), (x0 + st.step_x, y0, 1))
        while st.oy == y0:
            wait(st)
        self.assertEqual(st.dir, -1)
        self.assertEqual(st.oy, y0 + st.drop_y)
        self.assertLessEqual(max(u.x for u in st.units) + FP, st.W * FP)

    def test_the_beat_shortens_as_the_ranks_thin(self):
        st = stage(["gggggggg", "gggggggg"])
        full = st._beat()
        for u in st.units[:12]:
            u.alive = False
        self.assertLess(st._beat(), full)
        for u in st.units[:15]:
            u.alive = False
        self.assertEqual(st._beat(), st.beat_fast)

    def test_those_that_reach_the_line_are_down_and_three_lose_the_wave(self):
        st = stage(["ggg", "ggg"], land=3)
        st.oy = (st.H - 2) * FP - FP - st.drop_y + HALF
        st._place()
        st.signal_ok = None
        st.side = "send"                                 # an order, to bring it down now
        st.command = 6
        self.assertTrue(st.signal("drop"))
        self.assertEqual(st.landed, 3)
        st.side = "hold"
        wait(st)
        self.assertEqual((st.result, st.why), ("lost", "landed"))

    def test_one_with_nobody_beside_it_goes_rogue_and_comes_for_the_platform(self):
        st = stage(["gg", "g."])
        st._hit_unit(unit_at(st, 0, 0), 1)
        rogues = st.rogues()
        self.assertEqual(sorted((u.c, u.r) for u in rogues), [(0, 1), (1, 0)])
        self.assertIn("rogue", st.events)
        y = rogues[0].y
        wait(st, 5)
        self.assertEqual(rogues[0].y, y + 5 * st.rogue_v)
        lives = st.plat.lives
        wait(st, 200)
        self.assertLess(st.plat.lives, lives)            # nobody shot them: they rammed it
        self.assertFalse(any(u.alive for u in st.units))

    def test_only_the_lowest_of_a_column_fires(self):
        st = stage(["fg", "gg"])
        wait(st, 40)
        self.assertEqual(st.shots, [])
        st._hit_unit(unit_at(st, 0, 1), 1)
        wait(st, 25)
        self.assertTrue(any(s.owner == "invader" for s in st.shots))


class PlatformTests(unittest.TestCase):
    def test_a_tap_is_half_a_slot_and_a_held_key_slides(self):
        st = stage(["gg"])
        x = st.plat.x
        press(st, "right", n=6)
        self.assertEqual(st.plat.x, x + HALF)
        press(st, "left", n=6)
        press(st, "left", n=6)
        self.assertEqual(st.plat.x, x - HALF)
        x = st.plat.x
        hold(st, ("right",), st.hold_after + 8)
        self.assertGreater(st.plat.x, x + FP)
        wait(st, 4)
        self.assertEqual(st.plat.x % HALF, 0)            # let go: it comes to rest on a half slot

    def test_exact_keys_slide_sooner(self):
        self.assertLess(Stage({"formation": ["g"]}, exact=True).hold_after, Stage({"formation": ["g"]}).hold_after)

    def test_the_gun_heats_locks_and_cools(self):
        st = stage(["gg"], platform={"heat": 40, "limit": 100, "resume": 40, "cool": 20, "every": 0.1})
        st.plat.x = st.plat.target = 0                   # out from under them
        for _ in range(3):
            press(st, "space", n=3)
        self.assertTrue(st.plat.locked)
        self.assertIn("OVERHEATED", st.note[0])
        n = st.plat.fired
        press(st, "space", n=3)
        self.assertEqual(st.plat.fired, n)               # locked: nothing
        wait(st, 80)
        self.assertFalse(st.plat.locked)
        press(st, "space")
        self.assertEqual(st.plat.fired, n + 1)

    def test_a_shot_brings_an_invader_down_and_the_last_wins(self):
        st = stage(["g"], field=[5, 6])
        st.plat.x = st.plat.target = st.units[0].x
        press(st, "space", n=30)
        self.assertEqual((st.result, st.kills), ("won", 1))
        self.assertGreater(st.score, 0)
        wait(st, st.rate * 2 + 2)
        self.assertEqual(st.over, "won")

    def test_a_rail_stops_only_at_its_stops(self):
        st = stage(["gg"], platform={"kind": "rail", "stops": [0, 3, 6, 10]})
        self.assertIn(st.plat.x, st.stops)
        i = st.stops.index(st.plat.x)
        press(st, "right", n=40)
        self.assertEqual(st.plat.x, st.stops[i + 1])
        press(st, "left", n=40)
        press(st, "left", n=40)
        self.assertEqual(st.plat.x, st.stops[i - 1])

    def test_a_pickup_sets_a_slot_of_the_gun_for_a_time(self):
        st = stage(["pgg"], field=[6, 6])
        u = unit_at(st, 0, 0)
        st.plat.x = st.plat.target = u.x
        st._hit_unit(u, 1)
        self.assertEqual(len(st.pickups), 1)
        wait(st, 60)
        self.assertEqual(st.plat.mods["barrel"][0], "spread")
        self.assertEqual(st.note[0], "Spread barrel")
        n = len(st.shots)
        st._volley_up()
        self.assertEqual(len(st.shots), n + 3)
        st.plat.mods["barrel"][1] = 1
        st._platform(0, 0, False)
        self.assertNotIn("barrel", st.plat.mods)


class SkillTests(unittest.TestCase):
    def test_armor_takes_a_second_hit_in_time(self):
        st = stage(["ss"])
        u = unit_at(st, 0, 0)
        self.assertFalse(st._hit_unit(u, 1))
        self.assertEqual((u.hp, "clang" in st.events), (2, True))
        st._hit_unit(u, 1)
        self.assertEqual(u.hp, 1)
        wait(st, 30)                                     # shut again
        self.assertFalse(st._hit_unit(u, 1))
        self.assertEqual(u.hp, 1)
        self.assertTrue(st._hit_unit(unit_at(st, 1, 0), 2, pierce=True))

    def test_a_bomb_bursts_wide_of_where_it_falls(self):
        st = stage(["bg"])
        b = unit_at(st, 0, 0)
        st.plat.x = st.plat.target = b.x + FP            # a slot aside: a plain shot would miss
        st._fire(b)
        lives = st.plat.lives
        for _ in range(120):
            b.timer = 10 ** 6
            wait(st)
            if st.plat.lives < lives:
                break
        self.assertEqual(st.plat.lives, lives - 1)
        self.assertTrue(st.blasts)

    def test_a_diver_leaves_by_itself(self):
        st = stage(["dg", "gg"])
        wait(st, st.rate + 4)
        self.assertFalse(any(u.kind == "diver" and u.rogue for u in st.units))      # not while one is under it
        st = stage(["gg", "dg"])
        wait(st, st.rate * 2)
        self.assertTrue(any(u.kind == "diver" and u.rogue for u in st.units))

    def test_a_jammer_heats_the_gun(self):
        st = stage(["jg"])
        wait(st, 10)
        self.assertGreater(st.plat.heat, 0)
        wait(st, 60)
        self.assertTrue(st.plat.locked)

    def test_a_carrier_is_two_rogues_when_it_dies(self):
        st = stage(["cg"])
        st._hit_unit(unit_at(st, 0, 0), 9)
        self.assertEqual(len([u for u in st.rogues() if u.kind == "grunt"]), 3)     # its two, and the one left alone

    def test_a_marker_makes_those_beside_it_fire_faster(self):
        def shots(rows):
            st = stage(rows, rules={"shots": 99})
            st.plat.x = st.plat.target = 0
            n = 0
            for _ in range(200):
                st.plat.invuln = 5
                wait(st)
                n += st.events.count("enemy_shoot")
            return n
        self.assertGreater(shots(["mf"]), shots(["gf"]))


class SendTests(unittest.TestCase):
    def spec(self, **more):
        return dict({"side": "send", "budget": 10, "grid": [6, 3], "roster": ["grunt", "shield", "gun"],
                     "profile": "sweeper", "kinds": KINDS}, **more)

    def test_a_draft_is_bought_within_the_budget_and_launched(self):
        st = Stage(self.spec())
        st.paused = None
        self.assertEqual((st.phase, st.spent()), ("draft", 0))
        press(st, "enter")
        self.assertEqual(st.phase, "draft")              # nobody in it yet
        self.assertIn("Nobody", st.note[0])
        press(st, "space")
        press(st, "right"), press(st, "2"), press(st, "space")
        self.assertEqual(st.draft, {(0, 0): "grunt", (1, 0): "shield"})
        self.assertEqual(st.spent(), 4)
        press(st, "down"), press(st, "1"), press(st, "r")
        self.assertEqual(st.spent(), 10)
        press(st, "space"), press(st, "2"), press(st, "space")
        self.assertEqual(st.spent(), 10)                 # the cursor's slot is full; a shield there costs too much
        self.assertIn("costs", st.note[0])
        press(st, "z")
        self.assertEqual(st.spent(), 9)
        ticks = st.ticks
        press(st, "enter")
        self.assertEqual((st.phase, len(st.units), ticks), ("play", 7, 0))
        self.assertIn("launch", st.events)

    def test_a_formation_given_is_the_draft_to_start_from(self):
        st = Stage(self.spec(formation=["gggg", "ss"]))
        self.assertEqual(st.spent(), 10)
        self.assertEqual(len(st.draft), 6)

    def test_the_leader_is_chosen_fires_and_gives_orders(self):
        st = Stage(self.spec(formation=["fff", "fff"], budget=20))
        st.paused = None
        press(st, "enter")
        st.max_shots = 99
        lead = st.leader()
        self.assertEqual((lead.c, lead.r), (st.lead, 1))
        press(st, "right")
        self.assertEqual(st.leader().c, lead.c + 1)
        n = sum(1 for s in st.shots if s.owner == "invader")
        press(st, "space")
        self.assertEqual(sum(1 for s in st.shots if s.owner == "invader"), n + 1)
        press(st, "space")
        self.assertIn("no", st.events)                   # it has just fired
        st.command = 6
        d = st.dir
        press(st, "1")
        self.assertEqual((st.dir, st.command), (-d, 5))
        y = st.oy
        press(st, "2")
        self.assertEqual((st.oy, st.command), (y + st.drop_y, 3))
        press(st, "4")
        self.assertEqual(len(st.rogues()), 1)
        self.assertEqual(st.command, 2)
        press(st, "3")
        self.assertEqual(st.command, 0)
        press(st, "3")
        self.assertIn("takes 2 command", st.note[0])

    def test_command_comes_with_the_beats(self):
        st = Stage(self.spec(formation=["gggg"]))
        st.paused = None
        press(st, "enter")
        st.pilot = Pilot(st, {"aim": "near", "calm": 0})                 # a platform that never fires
        c = st.command
        while st.beats < 4:
            wait(st)
        self.assertEqual(st.command, c + 1)

    def test_enough_down_wins_and_a_formation_spent_loses(self):
        st = Stage(self.spec(formation=["ggg"], land=3, rules={"drop": 1}))
        st.paused = None
        press(st, "enter")
        st.pilot = Pilot(st, {"aim": "near", "calm": 0})
        for _ in range(4000):
            wait(st)
            if st.result:
                break
        self.assertEqual((st.result, st.why, st.landed), ("won", "landed", 3))
        self.assertGreater(st.score, 150)
        st = Stage(self.spec(formation=["ggg"], land=3))
        st.paused = None
        press(st, "enter")
        for u in st.units:
            u.alive = False
        wait(st)
        self.assertEqual(st.result, "lost")

    def test_a_tap_on_a_slot_sets_and_takes_and_on_a_column_leads(self):
        st = Stage(self.spec())
        st.paused = None
        press(st, "slot:2:1")
        self.assertEqual((st.cursor, st.draft), ([2, 1], {(2, 1): "grunt"}))
        press(st, "slot:2:1")
        self.assertEqual(st.draft, {})
        press(st, "pick:2"), press(st, "slot:0:0"), press(st, "slot:1:0"), press(st, "slot:2:0"), press(st, "enter")
        press(st, "col:0")
        self.assertEqual(st.lead, 0)
        n = len(st.shots)
        press(st, "col:0")
        self.assertEqual(len(st.shots), n + 1)


class PilotTests(unittest.TestCase):
    def test_each_profile_has_its_hint_and_its_way(self):
        for name, p in invaders.PROFILES.items():
            self.assertIn(p["aim"], invaders.AIMS)
            self.assertTrue(p["hint"])

    def test_a_sweeper_never_steps_aside_and_a_sniper_does(self):
        def lives(profile):
            st = stage(["ff"], field=[7, 8], platform={"lives": 9}, rules={"beat": [50, 50]})
            st.plat.x = st.plat.target = st.units[0].x   # under one of them
            pilot = Pilot(st, dict(invaders.PROFILES[profile], calm=0, think=1))
            for _ in range(400):
                move, fire = pilot.intent()
                st.tick += 1
                st._platform(0 if profile == "sweeper" else move, 0, False, smooth=True)   # (one that stands)
                st._formation(), st._shots()
            return st.plat.lives
        self.assertLess(lives("sweeper"), 9)
        self.assertGreater(lives("sniper"), lives("sweeper"))

    def test_a_sniper_has_no_eyes_for_a_rogue(self):
        st = stage(["ggg"], field=[7, 8])
        st._loose(st.units[0])
        st.plat.x = st.plat.target = 6 * FP
        st.units[0].x = st.plat.x
        self.assertEqual(Pilot(st, invaders.PROFILES["sniper"]).intent()[1], False)
        self.assertEqual(Pilot(st, invaders.PROFILES["ace"]).intent()[1], True)

    def test_a_pilot_holds_a_wave_and_a_platform_left_alone_does_not(self):
        st = autoplay(stage(["ffffff", "gggggg"]), "ace")
        self.assertEqual(st.result, "won")
        st = stage(["ffffff", "gggggg"])
        for _ in range(4000):
            wait(st)
            if st.result:
                break
        self.assertEqual(st.result, "lost")


class PictureTests(unittest.TestCase):
    def test_every_width_gets_a_picture_that_fits(self):
        st = stage(["gsbdjcm", "ggggggg"])
        st._fire(unit_at(st, 0, 1))
        press(st, "space", n=3)
        view = View(st)
        for cols, rows in ((24, 12), (40, 30), (80, 21), (120, 40), (200, 60)):
            pic = view.pixels(cols, rows, 1)
            self.assertEqual((len(pic), {len(r) for r in pic}), (rows, {cols}))
            sx, sy, x0, y0 = view.layout(cols, rows * 2)
            self.assertLessEqual(x0 + sx * st.W, cols)
            self.assertLessEqual(y0 + sy * st.H, rows * 2)
            lit = {c for r in pic for _, top, bot in r for c in (top, bot)}
            self.assertGreater(len(lit), 4)
            text = view.glyphs(cols, rows, color=False, unicode=False)
            self.assertEqual((len(text), {len(r) for r in text}), (rows, {cols}))
            self.assertIn("A", "".join(ch for r in text for ch, _, _ in r))
            self.assertLessEqual(len("".join(t for t, _ in view.hud(True, cols))), max(cols, 62))

    def test_a_bigger_window_gets_the_bigger_drawing(self):
        view = View(stage(["g"]))
        vs = view.versions(None, "invader", (200, 200, 200))
        self.assertEqual([(w, h) for w, h, _ in vs][:3], [(9, 6), (6, 4), (3, 2)])
        self.assertEqual(view.fit(vs, 6, 4)[:2], (6, 4))
        self.assertEqual(view.fit(vs, 20, 20)[:2], (9, 6))
        self.assertIsNone(view.fit(vs, 1, 1))
        one = invaders._versions({"pixels": ["aaaaaaaa"] * 6, "palette": {"a": "#ffffff"}})   # one drawing: the rest are made
        self.assertEqual([(w, h) for w, h, _ in one][:3], [(8, 6), (4, 3), (3, 2)])

    def test_the_draft_shows_the_roster_and_taps_find_their_slots(self):
        st = Stage({"side": "send", "budget": 9, "grid": [4, 2], "kinds": KINDS, "roster": ["grunt", "shield"]})
        st.paused = None
        r = Runner(st)
        r.pointer = invaders_pointer()
        rows = r.rows(80, 24, 3, True)
        self.assertEqual(len(rows), 24 - 2)
        text = "".join(t for t, _ in View(st).info(80)[0])
        self.assertIn("1 Grunt 1", text)
        self.assertIn("2 Shield 3", text)
        keys = {k for *_box, k in r.pointer.hits}
        self.assertTrue({"slot:0:0", "slot:3:1", "pick:1", "enter"} <= keys)
        self.assertIn("ENTER launch", invaders.help_line(st))


class ViewTests(unittest.TestCase):
    def test_dots_are_twice_as_fine_and_one_colour_a_cell(self):
        st = stage(["gsbdjcm", "ggggggg"], view={"style": "dots"})
        view = View(st)
        pic = view.dots(80, 21)
        self.assertEqual((len(pic), {len(r) for r in pic}), (21, {80}))
        chars = {ch for r in pic for ch, _, _ in r}
        self.assertTrue(all(ch == " " or 0x2800 < ord(ch) <= 0x28ff for ch in chars))
        self.assertGreater(len(chars), 20)
        sx, sy, _, _ = view.layout(160, 84)
        self.assertEqual(view.fit([(11, 8, []), (6, 4, [])], *view.room(sx, sy))[:2], (11, 8))   # the big drawing fits
        sx, sy, _, _ = view.layout(80, 42)
        self.assertEqual(view.fit([(11, 8, []), (6, 4, [])], *view.room(sx, sy))[:2], (6, 4))
        rows = Runner(st).rows(80, 24, 3, True)
        self.assertTrue(any(0x2800 < ord(ch) <= 0x28ff for ch, _, _ in rows[3]))
        st.look({"style": "letters"})
        self.assertIn("g", "".join(ch or "" for r in Runner(st).rows(80, 24, 3, True)[1:] if isinstance(r, list) for ch, _, _ in r))

    def test_a_tint_is_one_colour_and_scan_lines_are_darker(self):
        st = stage(["gsbdjcm", "ggggggg"], view={"tint": "green"})
        colours = {c for r in View(st).pixels(80, 21) for _, top, bot in r for c in (top, bot)}
        self.assertTrue(all(c[1] >= c[0] and c[1] >= c[2] for c in colours))
        self.assertGreaterEqual(len(colours), 3)                               # in shades
        st.look({"scan": True})
        pic = View(st).pixels(80, 21)
        self.assertLess(sum(sum(bot) for r in pic for _, _, bot in r), sum(sum(top) for r in pic for _, top, _ in r) * 0.8)
        self.assertEqual(invaders.view_of(None, {"view": {"style": "oil"}})["style"], "pixel")

    def test_flipped_it_is_the_same_picture_the_other_way_up(self):
        st = stage(["gsbdjcm", "ggggggg"])
        flat = View(st).pixels(60, 20)
        st.look({"flip": True})
        self.assertEqual(View(st).pixels(60, 20), [[(None, bot, top) for _, top, bot in r] for r in reversed(flat)])
        text = View(st).glyphs(60, 20, color=False, unicode=False)
        self.assertIn("A", "".join(ch for ch, _, _ in text[0] + text[1] + text[2] + text[9]))   # the platform, at the top
        self.assertIn("THROUGH", "".join(t for t, _ in View(st).hud()))

    def test_a_flipped_draft_follows_the_eye(self):
        st = Stage({"side": "send", "budget": 9, "grid": [4, 3], "kinds": KINDS, "view": {"flip": True}})
        st.paused = None
        press(st, "up")
        self.assertEqual(st.cursor, [0, 1])              # up the screen is a rank back
        flat = Stage({"side": "send", "budget": 9, "grid": [4, 3], "kinds": KINDS})
        a = {k: (y0, y1) for _, y0, _, y1, k in View(flat).slot_cells(80, 20)}
        b = {k: (y0, y1) for _, y0, _, y1, k in View(st).slot_cells(80, 20)}
        self.assertEqual(b["slot:0:0"], (20 - a["slot:0:0"][1], 20 - a["slot:0:0"][0]))
        press(st, "space"), press(st, "enter")
        self.assertIn("2 Advance(2)", invaders.help_line(st))
        self.assertEqual(st.stats()["draft"], ["....", "g..."])

    def test_the_players_choice_lies_over_the_waves(self):
        class World:
            vars = {"wave_style": "dots", "wave_tint": "none", "wave_flip": "on", "wave_scan": "auto"}
        self.assertEqual(invaders.player_view(World, "send"), {"style": "dots", "tint": "", "flip": True})
        self.assertEqual(invaders.player_view(World, "hold"), {"style": "dots", "tint": ""})
        st = stage(["gg"], view={"tint": "amber", "scan": True})
        st.look(invaders.player_view(World, "hold"))
        self.assertEqual((st.view["style"], st.view["tint"], st.view["scan"]), ("dots", "", True))

    def test_v_goes_round_the_styles(self):
        st = stage(["gg"])
        r = Runner(st)
        r.step(Controls(0, (), ("v",)))
        self.assertEqual(st.view["style"], "dots")
        r.step(Controls(1, (), ("v",)))
        r.step(Controls(2, (), ("v",)))
        self.assertEqual(st.view["style"], "pixel")
        self.assertIn("Picture", st.note[0])


class MenuSceneTests(unittest.TestCase):
    def game(self):
        from helpers import Session
        s = Session("templates/station").start()
        g = s.game
        g.data.waves = {"w": {"formation": ["fff", "ggg"], "field": [7, 7], "kinds": KINDS},
                        "x": {"as": "w", "name": "Other", "view": {"flip": True}},
                        "y": {"as": "x", "formation": ["gg"]}}
        g.data.menus = {"m": {"title": "Front", "items": [{"label": "Go", "effects": [{"set": "went"},
                                                                                     {"say": "Gone and back."}]},
                                                          {"kind": "cycle", "label": "Picture", "var": "wave_style",
                                                           "choices": ["pixel", "dots"]},
                                                          {"id": "quit", "label": "Leave"}]}}
        return s, g

    def test_a_wave_as_another_has_its_keys_under_its_own(self):
        _s, g = self.game()
        st = invaders.make(g.data, "x")
        self.assertEqual((st.name, len(st.units), st.flip, st.W), ("Other", 6, True, 7))
        self.assertEqual(len(invaders.make(g.data, "y").units), 2)
        self.assertTrue(invaders.make(g.data, "y").flip)
        self.assertEqual(len(invaders.make(g.data, "w", formation=["g", "g", "g"]).units), 3)
        g.data.waves["z"] = {"as": "nope", "formation": ["g"], "view": {"style": "oil", "tint": "mud"},
                             "formation_of": "nope"}
        g.data.scenes["s"] = {"wave_menu": {"menu": "nope", "waves": ["nope"]}}
        text = "\n".join(invaders.problems(g.data))
        for part in ("it is as 'nope'", "view style should be", "view tint should be", "formation_of 'nope'",
                     "wave_menu names 'nope'", "wave_menu plays 'nope'"):
            self.assertIn(part, text)

    def test_waves_play_themselves_behind_a_menu_one_after_another(self):
        _s, g = self.game()
        fc = FakeClock()
        behind = invaders.Attract(g, ["w", "nope", "x"], None, "ace", clock=fc.now)
        self.assertEqual(behind.waves, ["w", "x"])
        first = behind.stage
        self.assertEqual(len(behind.rows()), 22)
        tick = first.tick
        fc.advance(0.2)
        behind.rows()
        self.assertEqual(first.tick, tick + 4)           # by the clock
        seen = set()
        for _ in range(20 * 400):
            behind.tick()
            seen.add(behind.stage.id)
        self.assertEqual(seen, {"w", "x"})               # one is over: the next comes on
        self.assertFalse(behind.stage.over)
        self.assertEqual(behind.stage.side, "hold")
        g.world.vars["wave_style"] = "dots"
        behind.rows()
        self.assertEqual(behind.stage.view["style"], "dots")    # as the menu's options stand now

    def test_a_scene_that_is_a_menu_runs_what_is_chosen_and_comes_back(self):
        s, g = self.game()
        scene = {"wave_menu": {"menu": "m", "waves": ["w"]}}
        keys = ScriptedKeys(["enter", "esc", "down", "right", "down", "enter"])
        g.term.out = io.StringIO()
        got = invaders.play_menu(g, scene, keys=keys)
        self.assertEqual((got.id, g.over), ("quit", "quit"))
        self.assertTrue(g.world.flags.get("went"))
        self.assertEqual(g.world.vars.get("wave_style"), "dots")
        out = g.term.out.getvalue()
        self.assertIn("Go", out)
        self.assertEqual(out.count("\x1b[?1049h"), 2)    # the screen: once, and once more after the effects
        after = out.split("\x1b[?1049h")[2]
        self.assertIn("Gone and back.", after)           # what was said is over the menu when it is back
        self.assertIsNone(g.wave_menu_open)

    def test_it_is_not_opened_twice(self):
        _s, g = self.game()
        g.wave_menu_open = g.world.scene_id
        self.assertIsNone(invaders.play_menu(g, {"wave_menu": "m"}, keys=ScriptedKeys(["enter"])))

    def test_a_menu_over_a_backdrop_that_moves_asks_for_it_again(self):
        from engine import menu as menus
        from engine.frame import Screen
        asked = []

        def backdrop():
            asked.append(1)
            return []
        term = Term(out=io.StringIO(), width=60, height=20, color=3, unicode=True, animate=False, env={})
        for live, least in ((False, 1), (True, 4)):
            del asked[:]

            class Keys(ScriptedKeys):
                def get(self, timeout):
                    k = ScriptedKeys.get(self, timeout)
                    return None if k == "wait" else k
            screen = Screen(term, Keys(["wait", "wait", "wait", "enter"]), {}, False)
            screen.start()
            got = menus.over(screen, menus.Menu(title="T", items=[menus.Item(label="One")]), backdrop, None, mouse=False, live=live)
            screen.stop()
            self.assertEqual(got.label, "One")
            self.assertEqual(len(asked) >= 4, live, (live, len(asked)))


class DirectTests(unittest.TestCase):
    def led(self, rows=("fff", "fff"), **more):
        st = Stage(dict({"side": "send", "budget": 30, "grid": [6, 3], "roster": ["grunt", "shield", "gun", "marker"],
                         "profile": {"aim": "near", "calm": 0}, "kinds": KINDS, "lead": "direct",
                         "formation": list(rows)}, **more))
        st.paused = None
        press(st, "enter")
        return st

    def test_the_arrows_move_the_whole_formation_and_it_stops_at_the_edges(self):
        st = self.led()
        self.assertTrue(st.direct)
        x = st.ox
        press(st, "right")
        self.assertEqual(st.ox, x + st.step_x)
        self.assertEqual({u.x - u.c * FP for u in st.units}, {st.ox})
        for _ in range(40):
            press(st, "left")
        self.assertEqual(min(u.x for u in st.units), 0)
        hold(st, ("right",), st.hold_after + 30)         # held, it slides
        self.assertGreater(st.ox, 3 * FP)

    def test_it_comes_on_a_little_a_beat_and_never_sideways_by_itself(self):
        st = self.led()
        x, y = st.ox, st.oy
        while st.beats < 5:
            wait(st)
        self.assertEqual((st.ox, st.oy), (x, y + 5 * st.advance_y))
        st.command = 2
        press(st, "down")
        self.assertEqual((st.oy, st.command), (y + 5 * st.advance_y + st.drop_y, 0))
        self.assertFalse(st.signal("shift"))             # there is no turning round, by hand

    def test_space_fires_the_ready_gun_nearest_the_platform_and_nobody_fires_unasked(self):
        st = self.led()
        wait(st, 100)
        self.assertEqual([s for s in st.shots if s.owner == "invader"], [])
        st.plat.x = st.plat.target = unit_at(st, 2, 1).x
        st.pilot = Pilot(st, {"aim": "near", "calm": 0, "think": 10 ** 6})
        self.assertEqual((st.gun().c, len(st.guns())), (2, 3))
        press(st, "space")
        shots = [s for s in st.shots if s.owner == "invader"]
        self.assertEqual([s.x for s in shots], [unit_at(st, 2, 1).cx])
        self.assertEqual(len(st.guns()), 2)              # that one is loading
        press(st, "space")
        self.assertEqual(len(st.shots), 1)               # and the formation's guns keep a pace
        wait(st, st.gun_gap)
        press(st, "space")
        self.assertEqual(len([s for s in st.shots if s.owner == "invader"]), 2)
        self.assertIn("GUNS ", "".join(t for t, _ in View(st).hud()))
        self.assertIn("SPACE fire", invaders.help_line(st))
        self.assertNotIn("Shift", invaders.help_line(st))

    def test_beside_a_marker_a_gun_is_ready_sooner(self):
        def ready(rows):
            st = self.led(rows)
            u = next(u for u in st.units if u.kind == "gun")
            st._fire(u)
            n = 0
            while u.cool:
                wait(st)
                n += 1
            return n
        self.assertLess(ready(["mf"]), ready(["gf"]))

    def test_a_wave_has_things_of_its_own_led_by_hand(self):
        spec = {"side": "send", "budget": 10, "land": 3, "rules": {"drop": 0.5}, "kinds": KINDS,
                "direct": {"budget": 14, "rules": {"advance": 0.1}}}
        self.assertEqual(invaders.make(None, spec).budget, 10)
        st = invaders.make(None, spec, lead="direct")
        self.assertEqual((st.budget, st.direct, st.advance_y, st.drop_y), (14, True, int(round(0.1 * FP)), HALF))
        self.assertEqual(invaders.make(None, dict(spec, lead="direct"), lead="orders").budget, 10)

    def test_the_players_choice_of_lead(self):
        class World:
            vars = {"wave_lead": "direct"}
        self.assertEqual(invaders.player_lead(World), "direct")
        World.vars = {"wave_lead": "auto"}
        self.assertIsNone(invaders.player_lead(World))


class EventTests(unittest.TestCase):
    def test_an_event_changes_the_view_and_says_a_line_once(self):
        st = stage(["gg", "gg"], view={"flip": True},
                   events=[{"when": {"beat": 2}, "view": {"flip": False, "tint": "amber"}, "say": "FEED CORRECTED.",
                            "sound": "alarm"},
                           {"when": {"kills": 1, "left": 3}, "say": "One."}])
        self.assertTrue(st.flip)
        while st.beats < 2:
            wait(st)
        self.assertEqual((st.flip, st.view["tint"], st.note[0]), (False, "amber", "FEED CORRECTED."))
        self.assertIn("alarm", st.events)
        st.look({"style": "dots"})                       # the player's choice lies over it, and it stays
        self.assertEqual((st.flip, st.view["style"]), (False, "dots"))
        st._hit_unit(st.units[0], 1)
        wait(st)
        self.assertEqual(st.note[0], "One.")
        self.assertEqual(st.happened, {0, 1})

    def test_a_view_for_as_long_as_the_gun_is_locked(self):
        st = stage(["gg"], view_when={"locked": {"tint": "red"}, "jammed": {"scan": True}})
        st.plat.x = st.plat.target = 0
        self.assertIsNone(st.view["tint"])
        st.plat.heat, st.plat.locked = st.pv["limit"], True
        wait(st)
        self.assertEqual(st.view["tint"], "red")
        st.plat.heat, st.plat.locked = 0, False
        wait(st)
        self.assertIsNone(st.view["tint"])
        st = stage(["jg"], view_when={"jammed": {"scan": True}})
        wait(st)
        self.assertTrue(st.view["scan"])

    def test_a_pilot_stops_where_it_meant_to(self):
        st = stage(["gg"], field=[9, 8], rules={"beat": [50, 50]})
        st.plat.x = st.plat.target = 0
        pilot = Pilot(st, dict(invaders.PROFILES["sniper"], calm=100))
        for _ in range(200):
            st.fly(pilot)
            if st.kills:
                break
        self.assertGreater(st.kills, 0)                  # (it used to walk to and fro past them)


class CampaignTests(unittest.TestCase):
    def game(self, lines):
        from helpers import Session
        s = Session("templates/station", lines)
        g = s.game
        g.data.waves = {"easy": {"formation": ["gg"], "field": [5, 6], "kinds": KINDS, "name": "Easy"},
                        "send": {"side": "send", "budget": 6, "grid": [3, 2], "formation": ["ggg"], "kinds": KINDS, "field": [5, 7],
                                 "profile": {"aim": "near", "calm": 0}, "land": 1, "rules": {"drop": 2}}}
        g.data.campaigns = {"c": {"name": "Camp", "unit": "set", "steps": [
            {"id": "one", "wave": "send", "name": "First", "intro": ["Go."], "won": "One passed.", "lost": "One failed.",
             "view": {"flip": True}},
            {"id": "two", "wave": "easy", "name": "Second", "formation_of": "one", "won": "Two passed.",
             "on_won": [{"set": "two_fx"}]}]}}
        s.start()
        return s, g

    def test_steps_are_waves_with_words_of_their_own(self):
        _s, g = self.game([])
        steps = invaders.steps_of(g.data.campaigns["c"])
        self.assertEqual([st["id"] for st in steps], ["one", "two"])
        st = invaders.make(g.data, invaders.step_wave(steps[0]), name="one")
        self.assertEqual((st.id, st.name, st.side, st.budget, st.flip), ("one", "First", "send", 6, True))
        self.assertEqual(invaders.steps_of({"steps": ["easy", {"wave": "easy"}]})[1]["id"], "2")
        self.assertEqual(invaders.problems(g.data), [])
        g.data.campaigns["bad"] = {"steps": [{"id": "a", "wave": "nope"}, {"id": "a", "wave": "easy", "formation_of": "zz",
                                                                         "events": [{"when": {"moon": 1}}], "lead": "wish"}]}
        g.data.scenes["s"] = {"campaign": "nope"}
        text = "\n".join(invaders.problems(g.data))
        for part in ("two of its steps have the same id", "step 'a': unknown wave 'nope'", "formation_of 'zz'",
                     "an event's when 'moon'", "lead should be one of", "scene 's': unknown campaign 'nope'"):
            self.assertIn(part, text)

    def test_what_is_said_between_waves_is_shown_on_the_next_screen(self):
        s, g = self.game([])
        invaders.listen(g)
        invaders.listen(g)                               # (once)
        g.say("Set {hint}one{/} passed.", "success")
        g.say({"text": "Filed.", "style": "info"})
        self.assertIn("Set one passed.", s.text)        # it is said as before
        st = invaders.make(g.data, "easy")
        st.news = invaders.news(g)
        self.assertEqual(st.news, [("Set one passed.", "good"), ("Filed.", "info")])
        lines = invaders.View(st).banner()
        self.assertEqual(lines[0], ("Set one passed.", "good"))
        self.assertIn(("Easy", "title"), lines)
        self.assertEqual(invaders.news(g), [])          # asked once

    def test_it_is_played_from_where_the_player_is_and_ends(self):
        # set one: launch the draft as it is and wait for it to land; set two: shoot the two that come (the draft filed)
        s, g = self.game(["launch", "wait 300", "wait 300", "wait 300", "quit"])
        scene = {"campaign": "c", "on_campaign_left": [{"set": "left"}], "on_campaign_done": [{"set": "done"}]}
        invaders.play_campaign(g, scene)
        at = invaders.progress(g.world, "c")
        self.assertEqual(at["at"], 1)                    # one passed; two was left
        self.assertTrue(g.world.flags.get("one_won"))
        self.assertTrue(g.world.flags.get("left"))
        self.assertEqual(g.world.vars["waves"]["one"]["draft"], ["ggg"])
        self.assertIn("One passed.", s.text)
        self.assertIn("Second", s.text)                  # it went straight on
        two = invaders.make(g.data, invaders.step_wave(invaders.steps_of(g.data.campaigns["c"])[1]), name="two",
                            formation=g.world.vars["waves"]["one"]["draft"])
        self.assertEqual(len(two.units), 3)              # what was sent comes back
        menu = __import__("engine.menu", fromlist=["x"]).Menu(title="M", items=[
            __import__("engine.menu", fromlist=["x"]).Item(label="Story", effects=[{"goto": "st"}]),
            __import__("engine.menu", fromlist=["x"]).Item(label="Easy", effects=[{"goto": "ez"}])])
        g.data.scenes["st"] = {"campaign": "c"}
        g.data.scenes["ez"] = {"wave": "easy"}
        g.world.vars.setdefault("wave_best", {})["easy"] = 120
        invaders.tell_states(g, menu)
        self.assertEqual([(i.state, i.tone) for i in menu.items], [("set 2 of 2", "warn"), ("best 120", "good")])
        # the rest of it: won by a pilot's hands
        import engine.invaders as iv
        real = iv.run_wave

        def flown(game, sid, spec=None):
            st = iv.make(game.data, spec if spec is not None else sid, name=sid)
            iv.autoplay(st, "ace", game.data)
            game.world.flags["%s_won" % sid] = st.result == "won"
            return st
        iv.run_wave = flown
        try:
            self.assertEqual(invaders.play_campaign(g, scene), "won")
        finally:
            iv.run_wave = real
        self.assertEqual((at["at"], at["done"]), (0, 1))
        self.assertTrue(g.world.flags.get("done") and g.world.flags.get("two_fx") and g.world.flags.get("c_done"))
        invaders.tell_states(g, menu)
        self.assertEqual(menu.items[0].state, "set 2 of 2")      # (said once: it keeps what it has)
        fresh = type(menu)(title="M", items=[type(menu.items[0])(label="Story", effects=[{"goto": "st"}])])
        self.assertEqual(invaders.tell_states(g, fresh).items[0].state, "passed")


def invaders_pointer():
    from engine.realtime import Pointer
    return Pointer()


class PlayingTests(unittest.TestCase):
    def clock(self, fc):
        return Clock(20, now=fc.now)

    def test_a_wave_is_played_on_the_screen_and_played_back_the_same(self):
        spec = {"formation": ["g"], "field": [5, 6], "kinds": KINDS, "name": "One"}
        st = Stage(spec)
        fc = FakeClock()
        script = [KeyEvent("enter", PRESS), KeyEvent("enter", RELEASE), None, "left", None, None, None, None, "space"] \
            + [None] * 120
        term = Term(out=io.StringIO(), width=80, height=24, color=3, unicode=True, animate=False, env={})
        rec = play_frame(st, term, keys=ScriptedKeys(script, mode="kitty", clock=fc), clock=self.clock(fc), touch=False)
        out = term.out.getvalue()
        self.assertEqual(st.over, "won")
        self.assertTrue(st.exact)
        self.assertIn("WAVE HELD", out)
        self.assertIn("\x1b[?1049l", out)
        again = Stage(spec, exact=True)
        replay(Runner(again), rec.journal, exact=True, ticks=200)
        self.assertEqual(again.key(), st.key())

    def test_the_same_keys_play_the_same_wave(self):
        def run():
            st = stage(["gsbdjcm", "fgfgfgf", "ggggggg"])
            keys = [(), ("right",), (), ("space",), ("left",), ("left",), ("space",), (), ("right",), ("space",)]
            for i in range(600):
                st.step(Controls(st.tick, (), keys[i % len(keys)]))
            return st.key()
        self.assertEqual(run(), run())

    def test_typed_lines_play_a_wave(self):
        st = Stage({"formation": ["g"], "field": [5, 6], "kinds": KINDS, "intro": "Hold."})
        said = []
        lines = iter(["sideways", "help", "left", "fire, wait 40"])
        self.assertEqual(play_text(st, said.append, lambda p: next(lines, None)), "won")
        text = "\n".join(said)
        self.assertIn("Hold.", text)
        self.assertIn("Not a move: sideways", text)
        self.assertIn("WAVE HELD", text)
        self.assertEqual(parse_moves("right 6, fire, wait 10"), [(("right",), 6), (("space",), 4), ((), 10)])
        self.assertIsNone(parse_moves("quit"))

    def test_in_a_game_a_scene_plays_its_wave_and_goes_on(self):
        from helpers import Session
        s = Session("templates/station").start()
        game = s.game
        game.data.waves = {"w": {"formation": ["g"], "field": [5, 6], "kinds": KINDS}}
        lines = iter(["left", "fire, wait 40"])
        game.term.read = lambda prompt="": next(lines)
        scene = {"wave": "w", "on_wave_won": [{"set": "held"}]}
        self.assertEqual(invaders.play_scene(game, scene), "won")
        self.assertTrue(game.world.flags.get("held"))
        self.assertTrue(game.world.flags.get("w_won"))
        self.assertEqual(game.world.vars["waves"]["w"]["kills"], 1)


class CheckTests(unittest.TestCase):
    class Data:
        def __init__(self, **kw):
            self.config, self.sprites, self.scenes = {}, {}, {}
            self.invaders, self.waves = {}, {}
            self.__dict__.update(kw)

    def test_a_sound_game_has_no_problems(self):
        d = self.Data(invaders=KINDS, waves={"a": {"formation": ["gg"]},
                                             "b": {"side": "send", "budget": 5, "roster": ["grunt"], "profile": "camper"}})
        self.assertEqual(invaders.problems(d), [])

    def test_what_is_wrong_is_said(self):
        d = self.Data(invaders={"a": {"char": "x", "sprite": "nope", "skills": [{"skill": "fly"}], "drops": "gold"},
                                "b": {"char": "x", "skills": [{"skill": "split", "into": "zz"}]}},
                      waves={"w": {"side": "up", "formation": ["x?"], "field": [2, 2]},
                             "s": {"side": "send", "roster": ["zz"], "profile": "ghost", "platform": {"kind": "boat"}},
                             "t": {"formation": ["xxxxxxxxxxxxxxxxxxxx"]}},
                      scenes={"here": {"wave": "none"}})
        text = "\n".join(invaders.problems(d))
        for part in ("unknown sprite 'nope'", "skill 'fly'", "drops 'gold'", "char 'x' is also", "split into 'zz'",
                     "side should be hold or send", "characters no invader has: ?", "field should be",
                     "needs a budget", "roster names 'zz'", "unknown profile 'ghost'", "kind should be one of",
                     "does not fit the field", "scene 'here': unknown wave 'none'"):
            self.assertIn(part, text)

    def test_the_editor_knows_the_files(self):
        from engine import schema
        self.assertIn("invaders", schema.BY_FILE)
        self.assertIn("waves", schema.BY_FILE)
        skills = next(f for f in schema.BY_FILE["invaders"]["fields"] if f["key"] == "skills")
        self.assertEqual(set(skills["fields"][0]["options"]), set(invaders.SKILLS))
        drops = next(f for f in schema.BY_FILE["invaders"]["fields"] if f["key"] == "drops")
        self.assertEqual(set(drops["options"]), set(invaders.MODS))
        profile = next(f for f in schema.BY_FILE["waves"]["fields"] if f["key"] == "profile")
        self.assertEqual(set(profile["options"]), set(invaders.PROFILES))


if __name__ == "__main__":
    unittest.main()
