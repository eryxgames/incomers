# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Soundtracks (``music_sets``), and how a long song is made and kept (engine/audio)."""
import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from engine.audio import Audio, synth, with_melody                                             # noqa: E402
from engine.audio.backends import Backend, NullBackend                            # noqa: E402

SONG = {"tempo": 240, "instruments": {"a": {"wave": "square", "volume": 0.4}}, "patterns": {"A": {"a": "c4:4 e4:4"}}, "sequence": ["A"]}
OTHER = dict(SONG, patterns={"A": {"a": "g4:8"}})


class Player(Backend):
    description = "a player that only writes down"

    def __init__(self):
        self.log = []

    def can_play(self, path):
        return True

    def play(self, path, volume=1.0):
        self.log.append(path)

    def loop(self, path, volume=1.0):
        self.log.append(path)

    def wait(self, n):
        end = time.time() + 60
        while len(self.log) < n and time.time() < end:
            time.sleep(0.02)
        return self.log


class SoundtrackTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def audio(self, backend=None, **env):
        return Audio(songs={"slow": SONG, "fast": OTHER}, backend=backend or NullBackend(record=True), cache_dir=self.dir.name,
                     env=dict(os.environ, **env))

    def peak(self, path):
        import wave
        from array import array
        with wave.open(path) as w:
            return max(abs(v) for v in array("h", w.readframes(w.getnframes()))) / 32767.0

    def test_a_name_means_what_the_soundtrack_has_for_it(self):
        a = self.audio()
        self.assertIsNone(a.resolve_track("menu"))
        a.music_names = {"menu": "slow", "fight": {"generate": {"mood": "battle"}}, "slow": "fast"}
        self.assertEqual(a.resolve_track("menu")[2], OTHER)              # (one name may lead to another)
        self.assertEqual(a.resolve_track("fight")[1], "gen")
        a.music_names = {"slow": "slow"}                                 # and to itself: no way round in circles
        self.assertEqual(a.resolve_track("slow")[2], SONG)

    def test_a_song_is_made_once_and_a_volume_laid_over_it(self):
        player = Player()
        a = self.audio(player)
        a.music("slow")
        first = player.wait(1)[0]
        self.assertEqual(a.last_error, "")
        raw = [f for f in os.listdir(self.dir.name) if f.startswith("music-")]
        self.assertEqual(len(raw), 2)
        a.set_volume(music=0.3)
        second = player.wait(2)[1]
        self.assertNotEqual(first, second)
        self.assertEqual(len([f for f in os.listdir(self.dir.name) if f.startswith("music-")]), 3)     # the song itself was not made again
        self.assertAlmostEqual(self.peak(second) / self.peak(first), 0.5, places=1)
        straight = max(abs(v) for v in synth.render_song(SONG)) * 0.6
        self.assertAlmostEqual(self.peak(first), straight, places=2)

    def test_it_is_the_same_made_apart_or_here(self):
        files = []
        for where in ("here", "apart"):
            a = self.audio(Player(), CLIO_RENDER=where)
            path = a._music_file(SONG, [where, SONG], 0.6)
            with open(path, "rb") as f:
                files.append(f.read())
        self.assertEqual(files[0], files[1])

    def test_what_is_prepared_is_there(self):
        player = Player()
        a = self.audio(player)
        a.prepare_music(["fast", "nothing of that name", "slow"])
        end = time.time() + 60
        while len([f for f in os.listdir(self.dir.name) if f.startswith("music-") and f.endswith(".wav")]) < 4 and time.time() < end:
            time.sleep(0.02)
        t = time.time()
        a.music("slow")
        player.wait(1)
        self.assertLess(time.time() - t, 0.5)

    def test_the_game_tunes_in_to_the_players_choice(self):
        from engine.game import Game

        class World:
            vars = {}

        class G:
            cfg = {"music_set": "a", "music_sets": {"a": {"name": "A", "menu": "slow"}, "b": {"menu": "fast"}}}
            world, audio = World(), self.audio()
            soundtrack = Game.soundtrack
        g = G()
        self.assertTrue(Game.tune_in(g))
        self.assertEqual(g.audio.music_names, {"menu": "slow"})
        self.assertFalse(Game.tune_in(g))
        g.world.vars["music_set"] = "b"
        self.assertTrue(Game.tune_in(g))
        self.assertEqual(g.audio.resolve_track("menu")[2], OTHER)
        g.world.vars["music_set"] = "gone"                               # a choice the game no longer has: its own
        self.assertEqual(Game.soundtrack(g)[0], "a")
        G.cfg = dict(G.cfg, music_melody="none", music_sets={"a": {"menu": "slow", "melody": "full"}, "b": {"menu": "fast"}})
        said = []
        for name, melody in (("a", None), ("b", None), ("a", "low"), ("b", "auto")):
            g.world.vars.update(music_set=name, music_melody=melody)
            Game.tune_in(g)
            said.append((g.audio.melody_always, g.audio.melody))
        self.assertEqual(said, [("full", "none"), (None, "none"), ("low", "none"), (None, "none")])
        self.assertNotIn("melody", g.audio.music_names)

    def test_a_song_with_less_of_its_melody(self):
        song = {"tempo": 120, "volume": 0.5, "instruments": {"lead": {"volume": 0.5}, "bells": {"volume": 0.2}, "bass": {"volume": 0.4}},
                "patterns": {"A": {"lead": "c5:16", "bells": "c6:16", "bass": "c2:4"}}, "sequence": ["A"]}
        self.assertIs(with_melody(song, "full"), song)
        low, none = with_melody(song, "low"), with_melody(song, "none")
        self.assertEqual((low["instruments"]["lead"]["volume"], none["patterns"]["A"]), (0.15, {"bells": "c6:16", "bass": "c2:4", "_length": 16}))
        self.assertEqual(len(synth.render_song(none)), len(synth.render_song(song)))            # as long as it was
        own = dict(song, melody={"none": {"lead": 0, "bells": 0, "volume": 1.2}})
        self.assertEqual(with_melody(own, "full"), song)                 # (what is said of it is not of the song: no new file)
        got = with_melody(own, "none")
        self.assertEqual((sorted(got["instruments"]), got["volume"], got["patterns"]["A"]), (["bass"], 0.6, {"bass": "c2:4", "_length": 16}))
        self.assertEqual(song["instruments"]["lead"]["volume"], 0.5)

    def test_who_says_how_much_of_it(self):
        tune = {"tempo": 240, "instruments": {"lead": {}, "bass": {}}, "patterns": {"A": {"lead": "c5:4", "bass": "c2:4"}}, "sequence": ["A"]}
        a = Audio(songs={"tune": tune}, backend=NullBackend(record=True), cache_dir=self.dir.name)

        def heard(track):
            key, _kind, song = a.resolve_track(track)
            return key, "lead" in song["patterns"]["A"]
        self.assertEqual(heard("tune"), ("song:tune", True))
        a.melody = "none"                                                # the game
        self.assertEqual(heard("tune"), ("song:tune~none", False))
        self.assertEqual(heard({"track": "tune", "melody": "full"}), ("song:tune", True))         # the wave, over it
        a.melody_always = "none"                                         # the player, over both
        self.assertEqual(heard({"track": "tune", "melody": "full"}), ("song:tune~none", False))
        gen = a.resolve_track({"generate": {"mood": "battle", "seed": 1}})
        self.assertNotIn("lead", a._song_of(gen)["instruments"])
        for name in ("a.ogg", "b.ogg"):
            open(os.path.join(self.dir.name, name), "w").close()
        a.game_dir = self.dir.name
        a.music_names = {"tune": {"file": "a.ogg", "none": "b.ogg"}}     # sound files, one for each
        self.assertTrue(a.resolve_track("tune")[2].endswith("b.ogg"))
        a.melody_always = "low"
        self.assertTrue(a.resolve_track("tune")[2].endswith("a.ogg"))


if __name__ == "__main__":
    unittest.main()
