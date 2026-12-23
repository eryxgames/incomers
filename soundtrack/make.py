# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""The game's soundtracks, written by eigenchip (https://github.com/eigensoundlab/eigenchip) from the tunes in tunes/.

    python soundtrack/make.py --eigenchip PATH                 games/incomers/music.json, from the tunes
    python soundtrack/make.py --eigenchip PATH --wav OUT       and each song as a sound file to hear (--only legion)
    python soundtrack/make.py --bake                           the sound files of the browser version (needs ffmpeg)

In a terminal CLIo renders the songs itself, once. In a browser that would hold the game up, so tools/build.py --web
takes them from baked/, made here: after a change to a song, bake again (tests/test_incomers.py says if it was forgotten).

Every song can also be played with its melody far off or without it, for a darker sound (its "melody": what goes then).

A soundtrack plays the same few tunes in its own way. Its songs have the game's names for them:

    console   the menu, slow                      rush     the last of a wave: few left, or low
    battle    a wave, held or sent                fly      the arcade, on the way
    planet    the arcade, over a planet

What eigenchip's genres do not have is added here (``hits``): a low boom under the kick, a big snare, a riser before
a new part and a beat of silence, a crash when it comes. Those make the difference between loud and heavy."""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "games", "incomers", "music.json")

# instruments of the hits
BOOM = {"wave": "sine", "attack": 0.001, "decay": 0.34, "sustain": 0.0, "release": 0.05, "gate": 1.0, "drive": 0.35, "volume": 0.5}
SNARE = {"wave": "noise", "attack": 0.001, "decay": 0.17, "sustain": 0.0, "release": 0.05, "gate": 1.0, "room": [0.55, 1.6], "volume": 0.3}
CRASH = {"wave": "noise", "attack": 0.001, "decay": 1.3, "sustain": 0.0, "release": 0.4, "gate": 1.0, "room": [0.6, 2.0], "volume": 0.2}
RISER = {"wave": "noise", "attack": 0.02, "sustain": 1.0, "release": 0.02, "gate": 1.0, "volume": 0.22}
TOMS = {"wave": "triangle", "attack": 0.002, "decay": 0.3, "sustain": 0.0, "release": 0.1, "gate": 1.0, "room": [0.6, 1.8], "drive": 0.2, "volume": 0.5}
CHOIR = {"wave": "saw", "detune": 12, "attack": 0.22, "decay": 0.3, "sustain": 0.85, "release": 0.8, "gate": 1.0,
         "filter": [700, 1050, 0.5, 0.4], "room": [0.7, 2.0], "volume": 0.16}


def genres(expand):
    """eigenchip's genres, and what this game makes of them."""
    G = expand.GENRES

    def like(name, **over):
        g = json.loads(json.dumps(G[name]))
        for part, change in (over.pop("sound", None) or {}).items():      # an instrument written out replaces the genre's
            g["sound"][part] = dict({} if "wave" in change else g["sound"].get(part) or {}, **change)
        g["kit_sound"] = dict(g.get("kit_sound") or {}, **(over.pop("kit_sound", None) or {}))
        return dict(g, **over)
    strings = json.loads(json.dumps(G["epic orchestral"]["sound"]["chords"]))
    trumpet = json.loads(json.dumps(G["epic orchestral"]["sound"]["lead"]))
    horn = json.loads(json.dumps(G["epic orchestral"]["sound"]["inner"]))
    G.update({
        # guitars with an orchestra behind them: the trumpet has the tune, in step
        "incoming march": like("metal march", timpani="x.....x.x...x...", strings=dict(strings, volume=0.2),
                               sound={"lead": dict(trumpet, volume=0.6), "inner": dict(horn, volume=0.24), "chords": {"volume": 0.095}}),
        "incoming charge": like("metal", timpani="x.......x.......", strings=dict(strings, volume=0.18), riff="x-xxx-xxx-xxx-xx",
                                sound={"lead": dict(trumpet, volume=0.62), "inner": dict(horn, volume=0.2), "chords": {"volume": 0.095}}),
        "incoming flight": like("rock", strings=dict(strings, volume=0.2), riff="x-xx-xx-x-xx-xx-", drums=["k...s..kk...s...", "h.h.h.h.h.h.h.h."],
                                sound={"lead": dict(trumpet, volume=0.5), "chords": {"volume": 0.11}}),
        "incoming console": like("dark orchestral", drums="k...............", timpani="x.......x.x.....",
                                 sound={"chords": {"volume": 0.3}, "lead": {"volume": 0.6}}),
        "legion march": like("epic orchestral", drums=["k.....k.k.......", "..s.s...s.s.s.ss"], timpani="x..x..x.x..x..x.",
                             strings=dict(CHOIR), bells=dict(G["cathedral"].get("bells") or {"wave": "sine", "attack": 0.002, "decay": 0.9,
                             "sustain": 0.0, "release": 0.9, "room": [0.6, 2.0]}, volume=0.2)),
        "legion flight": like("epic orchestral", drums=["k.......k.......", "..h...h...h...h."], strings=dict(CHOIR, volume=0.13)),
        "machine march": like("industrial", drums=["k...k...k...k...", "..h.c.hh..h.c.hh"]),
        "machine flight": like("acid techno"),
    })


# name: (title, about, {song: how})   how: tune, style, tempo, form, hits ...
def soundtracks():
    f = "A B C"
    return {
        "incoming": ("Incoming", "Guitars and an orchestra, in step. The game's own theme.", {
            "console": dict(tune="theme", style="incoming console", tempo=72, form="(A) A", hits="deep"),
            "battle": dict(tune="theme", style="incoming march", tempo=126, form="C A B A+", hits="march"),
            "rush": dict(tune="theme", style="incoming charge", tempo=156, form="C A C+", hits="charge"),
            "fly": dict(tune="flight", style="incoming flight", tempo=138, form="(A) A B A", hits="drive"),
            "planet": dict(tune="theme", style="incoming charge", tempo=144, form="C C+ A B A+", hits="charge"),
        }),
        "legion": ("Legion", "An orchestra: trumpet, horns, strings, a choir, kettledrums.", {
            "console": dict(tune="theme", style="cathedral", tempo=66, form="A", hits=None),
            "battle": dict(tune="theme", style="legion march", tempo=118, form="A B C A+", hits="taiko"),
            "rush": dict(tune="theme", style="legion march", tempo=144, form="C A C+", hits="taiko"),
            "fly": dict(tune="flight", style="legion flight", tempo=126, form="(A) A B A", hits="wide"),
            "planet": dict(tune="theme", style="legion march", tempo=132, form="C B A A+", hits="taiko"),
        }),
        "machine": ("Machine", "Industrial and acid: the Office's own instruments.", {
            "console": dict(tune="theme", style="neon noir", tempo=70, form="A", hits=None),
            "battle": dict(tune="theme", style="machine march", tempo=118, form="C A B (C)", hits="four"),
            "rush": dict(tune="theme", style="machine march", tempo=140, form="C A C+", hits="four"),
            "fly": dict(tune="flight", style="machine flight", tempo=134, form="(A) A B A", hits="four"),
            "planet": dict(tune="theme", style="machine flight", tempo=142, form="C A B C+", hits="four"),
        }),
        "cartridge": ("Cartridge", "The plain chip: square, triangle, noise. Small, fast, and a sound of its own.", {
            "console": dict(tune="theme", style="dark", tempo=88, form="A", hits=None),
            "battle": dict(tune="theme", style="battle", tempo=140, form="A B C A+", hits="chip"),
            "rush": dict(tune="theme", style="battle", tempo=172, form="C A C+", hits="chip"),
            "fly": dict(tune="flight", style="battle", tempo=150, form="A B A B", hits="chip"),
            "planet": dict(tune="theme", style="battle", tempo=158, form="C C+ A B", hits="chip"),
        }),
        "classics": ("Classics", "Grieg, Wagner and a plainchant, all long out of copyright, for people who attack planets.", {
            "console": dict(tune="dies_irae", style="cathedral", tempo=60, form="A", hits=None),
            "battle": dict(tune="mountain_king", style="incoming march", tempo=124, form="A B A A", hits="march"),
            "rush": dict(tune="mountain_king", style="incoming charge", tempo=164, form="A B A A", hits="charge"),
            "fly": dict(tune="valkyries", style="epic orchestral", tempo=92, form="A A B", hits="ride"),
            "planet": dict(tune="dies_irae", style="incoming charge", tempo=138, form="A A+ A", hits="charge"),
        }),
    }


def read(name):
    """A tune's file: ``key: value`` lines, then the notes, bar by bar; a line that begins with ``#`` is a remark."""
    head, notes = {}, []
    with open(os.path.join(HERE, "tunes", name + ".tune"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, colon, value = line.partition(":")
            if colon and key.isalpha() and len(key) > 1 and value.startswith(" "):
                head[key] = value.strip()
            else:
                notes.append(line)
    return head, " ".join(notes)


def hits(arr, grid, kind, starts):
    """Lay the hits over an arrangement: ``starts`` are the steps at which a part begins."""
    bar, beat = grid.steps_per_bar, grid.steps_per_beat
    total = max(e[0] + e[1] for v in arr.voices for e in v.events)
    total = -(-total // bar) * bar
    boom, snare, crash, riser, toms = [], [], [], [], []
    chip = kind == "chip"

    def low(s, n=3, top=47, end=24, level=9):
        boom.append((s, n, [top], ((top, end), (level, max(0, level - 3)))))
    quiet = [s for s, f in starts if "q" in f]
    bars = total // bar
    begin = [s for s, _ in starts]
    for b in range(bars):
        s = b * bar
        last = (s + bar) in begin or s + bar >= total      # the bar before something new
        if kind == "march":
            low(s); low(s + 2 * beat)
            if b % 2:
                low(s + 3 * beat + beat // 2, 2, level=7)
            snare += [(s + beat, 2, [96]), (s + 3 * beat, 2, [96])]
        elif kind == "charge":
            low(s); low(s + beat + beat // 2, 2, level=7); low(s + 2 * beat)
            snare += [(s + beat, 2, [98]), (s + 3 * beat, 2, [98])]
        elif kind == "drive":
            low(s); low(s + 2 * beat, level=8)
            snare += [(s + beat, 2, [97]), (s + 3 * beat, 2, [97])]
        elif kind == "four":
            for k in range(4):
                low(s + k * beat, 2, top=52, level=9 if k % 2 == 0 else 8)
            snare += [(s + beat, 2, [92]), (s + 3 * beat, 2, [92])]
        elif kind == "taiko":                               # great drums: long, long, short short
            low(s, 4, 43, 26)
            for at, p in ((0, 38), (3, 38), (6, 41), (8, 36), (11, 38), (14, 41), (15, 43)):
                toms.append((s + at * beat // 4, 1 if at >= 14 else 2, [p]))
            if b % 2:
                snare.append((s + 3 * beat, 3, [90]))
        elif kind == "wide":
            low(s, 4, 43, 26)
            snare.append((s + 2 * beat, 3, [94]))
        elif kind == "ride":                                # nine to the bar: a gallop
            low(s, 3, 43, 26); toms += [(s, 3, [38]), (s + bar // 3, 3, [43]), (s + 2 * bar // 3, 3, [38])]
        elif kind == "deep":
            if b % 2 == 0:
                low(s, 4, 41, 24, 8)
        elif chip:
            low(s, 2, 55, 31); low(s + 2 * beat, 2, 55, 31)
            snare += [(s + beat, 1, [98]), (s + 3 * beat, 1, [98])]
        if last and kind not in ("deep",) and b + 1 < bars and bar == 16:
            riser.append((s + 2 * beat, 2 * beat - 1, [70], ((66, 92), (1, 8))))
    for s in begin:
        if s % bar == 0 and s < total and s not in quiet:
            crash.append((s, 3 * beat, [100]))
    if bar == 16 and kind not in (None, "deep"):            # a breath before a new part: nothing on the last half beat
        for s in begin:
            if not s:
                continue
            a = s - beat // 2
            for v in arr.voices:
                v.events = [(e[0], min(e[1], a - e[0]), *e[2:]) if e[0] < a < e[0] + e[1] <= s + 0 else e for e in v.events if not a <= e[0] < s]
            arr.drums = [d for d in arr.drums if not a <= d[0] < s]
            for ev in (boom, snare, toms):
                ev[:] = [(e[0], min(e[1], max(1, a - e[0])), *e[2:]) for e in ev if not a <= e[0] < s]
    for name, ev, sound in (("boom", boom, dict(BOOM, volume=0.34, drive=0.0) if chip else BOOM), ("crack", snare, dict(SNARE, room=None, volume=0.2) if chip else SNARE),
                            ("crash", crash, dict(CRASH, room=None, volume=0.12) if chip else CRASH), ("riser", riser, RISER), ("toms", toms, TOMS)):
        if ev:
            arr.tracks[name] = (sorted(ev, key=lambda e: e[0]), {k: v for k, v in sound.items() if v is not None})
    clip(arr, total)


def clip(arr, total):
    """Nothing rings past the last bar on paper (a stroke that does would add an empty one to the loop)."""
    for v in arr.voices:
        v.events = [(e[0], min(e[1], total - e[0]), *e[2:]) for e in v.events if e[0] < total]
    for name, (events, sound) in arr.tracks.items():
        arr.tracks[name] = ([(e[0], min(e[1], total - e[0]), *e[2:]) for e in events if e[0] < total], sound)


def make(how):
    from eigenchip.arrangers import arrange, expand, plan
    from eigenchip.ir import quantize
    from eigenchip.readers.tune import play_form, read_tune
    from eigenchip.writers import clio
    head, text = read(how["tune"])
    meter = tuple(int(n) for n in head.get("meter", "4/4").split("/"))
    tune = read_tune(text, tempo=float(how["tempo"]), meter=meter, title=head.get("title", how["tune"]))
    grid = quantize(play_form(tune, how.get("form")))
    # the chords are written part by part; a form plays the parts in its order
    chords, flags, starts = [], [], []
    parts = [p.strip() for p in head.get("chords", "").split("||")]
    names = [chr(65 + i) for i in range(len(parts))]
    at = 0
    for name, f in plan.parse(how.get("form"), names):
        starts.append((at * grid.steps_per_bar, f))
        given = parts[names.index(name)]
        chords.append(given)
        at += len(given.split("|"))
    arr = arrange(grid, "expand", 5, style=how["style"], chords_given=expand.parse_chords(" | ".join(chords)),
                  key=expand.parse_key(head.get("key")))
    if any(grid.info.get("plan") or []):
        arr = plan.apply(arr, grid.info["parts"], grid.info["plan"], grid.steps_per_beat)
    if how.get("hits"):
        hits(arr, grid, how["hits"], starts)
    else:
        clip(arr, at * grid.steps_per_bar)
    song = clio.to_song(arr, grid)
    song["title"] = head.get("title", how["tune"])
    song["source"] = "eigenchip expand: tunes/%s.tune, %s, %s" % (how["tune"], how["style"], how.get("form") or "as written")
    return song


# How loud each track is beside the others: decibels under the whole, in its loudest second. Tuned once for each kind
# of band; the slow pieces for the menu stay as eigenchip's genres have them.
LEVELS = {
    "incoming": {"lead": -5, "chords": -7, "bass": -9, "boom": -6, "kit": -9, "crack": -12, "timpani": -11, "strings": -12,
                 "inner": -13, "crash": -13, "riser": -17, "toms": -9},
    "legion": {"lead": -5, "chords": -8, "strings": -11, "bass": -9, "inner": -10, "boom": -7, "toms": -8, "timpani": -10,
               "kit": -12, "crack": -11, "bells": -15, "crash": -13, "riser": -17},
    "machine": {"boom": -5, "lead": -6, "bass": -7, "kit": -8, "chords": -9, "crack": -12, "inner": -16, "crash": -14,
                "riser": -15, "steam": -17},
    "cartridge": {"lead": -4, "bass": -6, "kit": -7, "boom": -7, "chords": -11, "inner": -12, "crack": -13, "crash": -16, "riser": -17},
}
LEVELS["classics"] = LEVELS["incoming"]
# What the melody is, and what is left of it where it is only heard from afar ("low"); without it ("none") all of these
# are gone. Everything has its tune in the lead, the instrument with the highest voice; Legion's bells double it.
MELODY = {"lead": 0.42}
DOUBLES = {"legion": ["bells"]}
LOUD = 0.17                                              # what every song is brought to: the loudness of its loudest seconds


def finish(job, wav, path):
    """One song made, brought to the same loudness as the others, and written as sound if asked."""
    name, how = job
    sys.path[:] = path
    from eigenchip.arrangers import expand
    from engine.audio import synth
    if "incoming march" not in expand.GENRES:
        genres(expand)
    song = make(how)
    song["volume"] = 1.0
    sec = synth.RATE

    def seconds(x):
        return sorted((sum(v * v for v in x[i:i + sec]) / sec) ** 0.5 for i in range(0, max(1, len(x) - sec), sec))
    want = LEVELS[name.split("_")[0]] if how.get("hits") not in (None, "deep") else None
    if want:
        parts = synth.render_tracks(song)
        for k, x in parts.items():
            peak = seconds(x)[-1]
            if peak > 1e-6:
                inst = song["instruments"][k]
                inst["volume"] = round(float(inst.get("volume", 0.5)) * 0.2 * 10 ** (want.get(k, -14) / 20.0) / peak, 4)
    got = synth.render_song(song)
    rms = seconds(got)
    loud = rms[len(rms) * 9 // 10]
    # hard limiting at 1 is what the file does: a few of the highest peaks may go, the rest must fit
    tops = sorted((abs(x) for x in got[::3]), reverse=True)
    room = 1.0 / max(1e-6, tops[len(tops) // 4000])
    song["volume"] = round(min(LOUD / max(1e-6, loud), room), 3)
    # the same without its melody: what is left is brought to the same loudness, so darker is not weaker
    from engine.audio import with_melody
    gone = [k for k in DOUBLES.get(name.split("_")[0], []) if k in song["instruments"]]
    song["melody"] = {"low": dict(MELODY, **{k: 0 for k in gone}), "none": {k: 0 for k in list(MELODY) + gone}}
    for how, mix in song["melody"].items():
        x = synth.render_song(with_melody(song, how))
        s, tops = seconds(x), sorted((abs(v) for v in x[::3]), reverse=True)
        mix["volume"] = round(min(1.5, LOUD / max(1e-6, s[len(s) * 9 // 10]), 1.0 / max(1e-6, tops[len(tops) // 4000])), 3)
        if wav:
            os.makedirs(wav, exist_ok=True)
            synth.write_wav(os.path.join(wav, "%s-%s.wav" % (name, how)), [v * mix["volume"] for v in x])
    if wav:
        os.makedirs(wav, exist_ok=True)
        synth.write_wav(os.path.join(wav, name + ".wav"), [x * song["volume"] for x in got])
    print("%-20s %5.1f s  volume %.2f  loud %.3f  (room for %.2f)" % (name, len(got) / sec, song["volume"], loud * song["volume"], room), flush=True)
    return name, song


BAKED = os.path.join(HERE, "baked")


def bake():
    """Every track of every soundtrack in game.json as Ogg Vorbis, and what each was made from (baked.json)."""
    import subprocess
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    from build import baked_tracks
    from engine.audio import synth
    os.makedirs(BAKED, exist_ok=True)
    index = os.path.join(BAKED, "baked.json")
    have = json.load(open(index, encoding="utf-8")) if os.path.exists(index) else {}
    want = baked_tracks()
    for name in os.listdir(BAKED):
        if name.endswith(".ogg") and name[:-4] not in want:
            os.remove(os.path.join(BAKED, name))

    def one(item):
        name, (song, mark) = item
        path = os.path.join(BAKED, name + ".ogg")
        if have.get(name) == mark and os.path.exists(path):
            return name, mark
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "a.wav")
            subprocess.run([sys.executable, synth.__file__, wav, "1.0"], input=json.dumps(song).encode(), check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "1", path], check=True)
        print("%-20s %4d KB" % (name, os.path.getsize(path) // 1024), flush=True)
        return name, mark
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        done = dict(pool.map(one, sorted(want.items())))
    with open(index, "w", encoding="utf-8") as f:
        json.dump(done, f, indent=1, sort_keys=True)
        f.write("\n")
    print("%d tracks baked, %.1f MB" % (len(done), sum(os.path.getsize(os.path.join(BAKED, n + ".ogg")) for n in done) / 1e6))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--eigenchip", default=os.environ.get("EIGENCHIP_HOME"), help="a checkout of eigenchip (or EIGENCHIP_HOME)")
    ap.add_argument("--bake", action="store_true", help="make the browser version's sound files of the songs as they are now")
    ap.add_argument("--clio", default=os.path.join(HERE, "..", "build", "clio"), help="CLIo, for its synthesizer (build/clio)")
    ap.add_argument("--only", help="one soundtrack")
    ap.add_argument("--wav", metavar="OUT", help="also render every song into this folder")
    args = ap.parse_args()
    if args.bake:
        sys.path.insert(0, args.clio)
        bake()
        raise SystemExit
    if not args.eigenchip:
        ap.error("--eigenchip: where is eigenchip? git clone https://github.com/eigensoundlab/eigenchip")
    sys.path[:0] = [args.eigenchip, args.clio]
    from eigenchip.arrangers import expand
    genres(expand)
    import subprocess
    from concurrent.futures import ProcessPoolExecutor
    jobs = [("%s_%s" % (sid, role), h) for sid, (_t, _a, how) in soundtracks().items() if not args.only or sid == args.only
            for role, h in how.items()]
    with ProcessPoolExecutor() as pool:
        done = dict(pool.map(finish, jobs, [args.wav] * len(jobs), [sys.path] * len(jobs)))
    old = {}
    if args.only and os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
    old.update(done)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in old.items()) + "\n}\n")
    print("%d songs in %s, %d KB" % (len(old), os.path.normpath(OUT), os.path.getsize(OUT) // 1024))
