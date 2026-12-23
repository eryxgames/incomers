#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""Put INCOMERS together with the CLIo engine.

    python tools/build.py                       build/clio: CLIo at the pinned commit, with waves in it
    python tools/build.py --clio PATH           the same, from a CLIo checkout you already have (it is copied)
    python tools/build.py --web  dist/incomers-html5.zip      the upload for an itch.io HTML project
    python tools/build.py --web  ZIP --player clio            the same, shown in CLIo's own terminal (docs/TERMINAL.md)
    python tools/build.py --zip  dist/incomers-desktop.zip    engine + game + launcher, to unpack and play
    python tools/build.py --test                the engine's wave tests and the game's own, in build/clio

The game is ``games/incomers`` (data only). What it needs of the engine and CLIo does not have yet is here
too: ``engine/invaders.py`` (a new kind of scene; ``bricks.py`` its cover, ``voyage.py`` the way to it) and ``patches/clio-waves.patch`` (the few lines that tell
CLIo's loader, scenes and editor about it). A second pair is of no game in particular: ``engine/editor/web/term.mjs``
(CLIo's own terminal for a web page) and ``patches/clio-terminal.patch`` (the play page's switch to it). When CLIo
has them, this script only fetches and packs.

Standard library only. Git is used to fetch CLIo if it is there; otherwise GitHub's zip of the commit.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIO_REPO = "https://github.com/eryxgames/CLIo"
CLIO_PIN = "22894e7b2ed3131e1d061db771b6cde556d652ca"     # CLIo main: what the patches are cut for
BUILD = os.path.join(ROOT, "build", "clio")
GAME = "incomers"
STAMP = ".incomers-build"
OVERLAY = ("engine/invaders.py", "engine/bricks.py", "engine/voyage.py", "engine/hall.py", "engine/editor/web/term.mjs",
           "tests/test_invaders.py", "tests/test_voyage.py", "tests/test_term.py", "tests/test_soundtracks.py",
           "tests/test_hall.py")
PATCHES = ("clio-waves.patch", "clio-music.patch", "clio-terminal.patch")      # see README.md
LEFT_OUT = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "build", "dist", "saves", ".editor-backup")


def say(text):
    print(text, flush=True)


# ----------------------------------------------------------------- the engine
def fetch(into):
    """CLIo at the pinned commit, into an empty folder."""
    os.makedirs(os.path.dirname(into), exist_ok=True)
    if shutil.which("git"):
        say("Fetching CLIo %s with git…" % CLIO_PIN[:7])
        try:
            subprocess.run(["git", "init", "-q", into], check=True)
            subprocess.run(["git", "-C", into, "fetch", "-q", "--depth", "1", CLIO_REPO, CLIO_PIN], check=True)
            subprocess.run(["git", "-C", into, "checkout", "-q", "FETCH_HEAD"], check=True)
            shutil.rmtree(os.path.join(into, ".git"), ignore_errors=True)
            return
        except (subprocess.CalledProcessError, OSError):
            shutil.rmtree(into, ignore_errors=True)
            say("git could not fetch it; trying the zip.")
    say("Fetching CLIo %s as a zip…" % CLIO_PIN[:7])
    with urllib.request.urlopen("%s/archive/%s.zip" % (CLIO_REPO, CLIO_PIN), timeout=120) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        top = z.namelist()[0].split("/")[0] + "/"
        for name in z.namelist():
            if name.endswith("/") or not name.startswith(top):
                continue
            path = os.path.join(into, *name[len(top):].split("/"))
            if os.path.commonpath([os.path.abspath(path), os.path.abspath(into)]) != os.path.abspath(into):
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(z.read(name))


def apply_patch(text, root):
    """Apply a unified diff to the files under ``root``. A hunk goes where its own lines are found (so a file
    that has moved on a little still takes it); one whose new lines are already there is passed over.
    Returns ``(changed, already)``; raises ValueError where a hunk of code fits nowhere (one of a guide or a
    changelog, a ``.md``, is only said and left out: the game runs without it)."""
    changed, already = [], []
    files = re.split(r"(?m)^diff --git .*$", text)
    for part in files:
        m = re.search(r"(?m)^\+\+\+ b/(.+)$", part)
        if not m:
            continue
        name = m.group(1).strip()
        path = os.path.join(root, *name.split("/"))
        with open(path, encoding="utf-8", newline="") as f:
            body = f.read()
        eol = "\r\n" if "\r\n" in body else "\n"
        lines = body.replace("\r\n", "\n").split("\n")
        touched = False
        for hunk in re.split(r"(?m)^@@ .*$", part)[1:]:
            rows = [r for r in hunk.split("\n")[1:] if not r.startswith("\\")]
            while rows and rows[-1] == "":
                rows.pop()
            old = [r[1:] for r in rows if r[:1] in (" ", "-")]
            new = [r[1:] for r in rows if r[:1] in (" ", "+")]

            def find(block):
                n = len(block)
                return next((i for i in range(len(lines) - n + 1) if lines[i:i + n] == block), None)
            at = find(old)
            if at is None:
                if find(new) is not None:
                    continue
                if name.endswith(".md"):
                    say("  (a note for %s no longer fits there; left out)" % name)
                    continue
                raise ValueError("%s: a part of the patch fits nowhere (CLIo has changed there):\n%s"
                                 % (name, "\n".join(rows[:6])))
            lines[at:at + len(old)] = new
            touched = True
        if touched:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(eol.join(lines))
            changed.append(name)
        else:
            already.append(name)
    return changed, already


def has_waves(home):
    """Whether a CLIo tree already knows waves by itself (the patch is in it)."""
    try:
        with open(os.path.join(home, "engine", "data.py"), encoding="utf-8") as f:
            return '"waves"' in f.read() and os.path.isfile(os.path.join(home, "engine", "invaders.py"))
    except OSError:
        return False


def build(source=None, quiet=False):
    """build/clio, whole: the engine (fetched, or copied from ``source``), the overlay and the patch."""
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    if source:
        source = os.path.abspath(source)
        if not os.path.isfile(os.path.join(source, "clio.py")):
            raise SystemExit("%s is not a CLIo checkout (no clio.py in it)." % source)
        say("Copying CLIo from %s…" % source)
        shutil.copytree(source, BUILD, ignore=LEFT_OUT)
    else:
        fetch(BUILD)
    for name in OVERLAY:
        target = os.path.join(BUILD, *name.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, *name.split("/")), target)
    changed, already = [], []
    for name in PATCHES:
        with open(os.path.join(ROOT, "patches", name), encoding="utf-8") as f:
            did, had = apply_patch(f.read(), BUILD)
        changed, already = changed + did, already + had
    # the list of files CLIo's web pages fetch has a new module in it
    subprocess.run([sys.executable, "-m", "engine.editor.hosted"], check=True, cwd=BUILD, stdout=subprocess.DEVNULL)
    with open(os.path.join(BUILD, STAMP), "w", encoding="utf-8") as f:
        json.dump({"clio": source or CLIO_PIN, "patched": changed, "already": already}, f)
    if not quiet:
        say("build/clio is ready (%d files patched%s)."
            % (len(changed), ", %d had it already" % len(already) if already else ""))
    return BUILD


def stale():
    """Whether build/clio is missing, or older than the overlay it was made from."""
    stamp = os.path.join(BUILD, STAMP)
    if not os.path.isfile(stamp):
        return True
    made = os.path.getmtime(stamp)
    watched = list(OVERLAY) + ["patches/" + name for name in PATCHES]
    return any(os.path.getmtime(os.path.join(ROOT, *n.split("/"))) > made for n in watched)


def home():
    """The CLIo this game runs on: ``CLIO_HOME`` if it knows waves, else build/clio (built when needed)."""
    own = os.environ.get("CLIO_HOME")
    if own:
        if has_waves(own):
            return os.path.abspath(own)
        say("CLIO_HOME (%s) has no waves in it yet; using build/clio." % own)
    if stale():
        build(quiet=True)
    return BUILD


def put_game(tree):
    """The game as it is now, into a tree's games/ (for packing and tests)."""
    target = os.path.join(tree, "games", GAME)
    if os.path.isdir(target):
        shutil.rmtree(target)
    shutil.copytree(os.path.join(ROOT, "games", GAME), target, ignore=LEFT_OUT)
    return target


# ---------------------------------------------------------------- what is made
INDEX = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>INCOMERS</title>
<style>
  html { background: #06080c; color: #e8e8e0; font: 16px/1.5 "DejaVu Sans Mono", Consolas, Menlo, monospace; }
  body { max-width: 40em; margin: 0 auto; padding: 3em 1.2em; text-align: center; }
  a { color: #40c8ff; }
</style>
<script>
  // the game, in this same frame; what the address carried (itch.io's own, ?edit) goes with it
  var q = location.search.replace(/^\\?/, "");
  if (/(^|&)edit(=|&|$)/.test(q)) location.replace("engine/editor/web/index.html");
  else location.replace("engine/editor/web/play.html?game=%(game)s" + (q ? "&" + q : "") + location.hash);
</script>
</head>
<body>
<h1>INCOMERS</h1>
<p>They're just incoming.</p>
<p><a href="engine/editor/web/play.html?game=%(game)s">Play</a> &middot;
   <a href="engine/editor/web/index.html">Open it in the CLIo editor</a></p>
</body>
</html>
"""
PACKER = """
import sys
sys.path.insert(0, %(tree)r)
from engine.editor import hosted
hosted.DEMOS = (%(game)r,)       # the game the editor's page offers to open
hosted.PLAYED = (%(game)r,)      # the game play.html plays
print(hosted.pack(%(out)r))
"""


def baked_tracks():
    """What the browser version needs as sound files: ``{file name: (song, mark)}`` for every track of every
    soundtrack in game.json, with its melody, with it far off and without it. The mark is of the song, to know a file
    made from another one."""
    return {name: (song, mark) for _sid, _role, _how, name, song, mark in _pieces()}


def _pieces():
    import hashlib
    tree = os.path.join(BUILD)
    if tree not in sys.path:
        sys.path.insert(0, tree)
    from engine.audio import MELODY, with_melody
    from engine.audio.compose import compose
    sets, songs = _sets()
    seen = {}
    for sid, tracks in sets.items():
        for role, track in tracks.items():
            if role in ("name", "about", "melody"):
                continue
            g = track["generate"] if isinstance(track, dict) else None
            whole = compose(g["seed"], g["mood"], g.get("bars", 16), sound=g.get("sound", "chip"), form=g.get("form")) if g \
                else songs[track]
            for how in MELODY:
                song = with_melody(whole, how)
                mark = hashlib.sha1(json.dumps(song, sort_keys=True).encode("utf-8")).hexdigest()[:16]
                name = seen.setdefault(mark, "%s_%s%s" % (sid, role, "" if how == "full" else "-" + how))
                yield sid, role, how, name, song, mark


def _sets():
    with open(os.path.join(ROOT, "games", GAME, "game.json"), encoding="utf-8") as f:
        sets = json.load(f).get("music_sets") or {}
    with open(os.path.join(ROOT, "games", GAME, "music.json"), encoding="utf-8") as f:
        return sets, json.load(f)


def with_baked(game):
    """game.json for the browser: every track of every soundtrack is a sound file. The file names, for the page."""
    pieces = list(_pieces())
    want = {name: mark for _sid, _role, _how, name, _song, mark in pieces}
    folder = os.path.join(ROOT, "soundtrack", "baked")
    with open(os.path.join(folder, "baked.json"), encoding="utf-8") as f:
        have = json.load(f)
    old = sorted(n for n, m in want.items() if have.get(n) != m or not os.path.exists(os.path.join(folder, n + ".ogg")))
    if old:
        raise SystemExit("Not baked, or from an older song: %s. Run: python soundtrack/make.py --bake" % ", ".join(old))
    for sid, role, how, name, _song, _mark in pieces:
        if how == "full":
            game["music_sets"][sid][role] = {}
        game["music_sets"][sid][role]["file" if how == "full" else how] = "music/%s.ogg" % name
    return game, sorted(want)


LOCAL_JS = """// Made by tools/build.py: what index.html needs when it is opened from a disk, where a browser fetches nothing.
(async () => {
  const say = (t) => { document.getElementById("say").textContent = t; };
  try {
    const packed = Uint8Array.from(atob("%s"), (c) => c.charCodeAt(0));
    const files = JSON.parse(await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream("gzip"))).text());
    const web = "engine/editor/web/", js = (text) => URL.createObjectURL(new Blob([text], { type: "text/javascript" }));
    self.CLIO_LOCAL = { files, term: js(files[web + "term.mjs"]), 
      worker: "data:text/javascript;charset=utf-8," + encodeURIComponent(files[web + "play.js"]) };     // (a module from a blob: is refused here)
    await import(js(files[web + "play.mjs"]));
  } catch (err) { say("This browser could not open the game from a disk (" + (err && err.message || err) + "). Serve the folder: python -m http.server, then http://localhost:8000"); }
})();
"""


PLAYERS = {"xterm": 'const OWN = query.get("term") === "clio";', "clio": 'const OWN = query.get("term") !== "xterm";'}


def web(out, player="xterm"):
    """The itch.io HTML upload: index.html at the top (it goes straight to the game), CLIo's play page and its
    editor, the engine, and this game alone."""
    tree = home()
    put_game(tree)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    raw = out + ".tmp"
    subprocess.run([sys.executable, "-c", PACKER % {"tree": tree, "game": GAME, "out": raw}], check=True, cwd=tree,
                   stdout=subprocess.DEVNULL)
    notice = open(os.path.join(ROOT, "NOTICE"), encoding="utf-8").read()
    n = 0
    web_ = "engine/editor/web/"
    at = "games/%s/" % GAME
    packed = {}                                          # the files for local.js, as they go into the zip
    with zipfile.ZipFile(raw) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        manifest = json.loads(src.read(web_ + "manifest.json").decode("utf-8"))
        game, tracks = with_baked(json.loads(src.read(at + "game.json").decode("utf-8")))
        manifest["later"] = [at + "music/%s.ogg" % t for t in tracks]
        needed = set(manifest["engine"]) | set(manifest["play"]) | {web_ + f for f in ("play.js", "play.mjs", "term.mjs", "manifest.json")}
        for item in src.infolist():
            if item.filename == at + "music.json":       # (the songs are files here; their notes are not needed)
                data = "{}\n"
                dst.writestr(item, data)
            elif item.filename == at + "game.json":
                data = json.dumps(game, ensure_ascii=False, indent=1) + "\n"
                dst.writestr(item, data)
            elif item.filename == web_ + "manifest.json":
                data = json.dumps(manifest, indent=1) + "\n"
                dst.writestr(item, data)
            elif item.filename == "index.html":
                dst.writestr("index.html", INDEX % {"game": GAME})
            elif item.filename == "NOTICE":
                dst.writestr("NOTICE", notice + "\n----\n\n" + src.read(item).decode("utf-8"))
            elif item.filename.endswith("/web/play.mjs"):       # the play page starts only games it knows by name
                page = src.read(item).decode("utf-8")
                known = "const GAMES = {"
                if page.count(known) != 1:
                    raise SystemExit("play.mjs has changed: its list of games (%s) was not found." % known)
                if page.count(PLAYERS["xterm"]) != 1:
                    raise SystemExit("play.mjs has changed: its choice of terminal was not found.")
                rest = page.index("}", page.index(known))              # (this one alone: there are no others in the zip)
                page = page[:page.index(known)] + '%s %s: "INCOMERS" ' % (known, GAME) + page[rest:]
                dst.writestr(item, page.replace(PLAYERS["xterm"], PLAYERS[player]))
                data = page.replace(PLAYERS["xterm"], PLAYERS["clio"])     # (from a disk: always CLIo's own terminal)
            else:
                data = src.read(item)
                dst.writestr(item, data)
            if item.filename in needed:
                packed[item.filename] = data if isinstance(data, str) else data.decode("utf-8")
            n += 1
        for t in tracks:
            dst.write(os.path.join(ROOT, "soundtrack", "baked", t + ".ogg"), at + "music/%s.ogg" % t, zipfile.ZIP_STORED)
            n += 1
        import base64
        import gzip
        blob = gzip.compress(json.dumps(packed, ensure_ascii=False).encode("utf-8"), 9, mtime=0)
        dst.writestr("local.js", LOCAL_JS % base64.b64encode(blob).decode("ascii"))
        n += 1
    os.remove(raw)
    say("%s: %d files, %.1f MB. On itch.io: an HTML project, this zip as the upload, 'This file will be played "
        "in the browser', and SharedArrayBuffer support ticked." % (os.path.relpath(out, ROOT), n,
                                                                  os.path.getsize(out) / 1e6))
    return out


def desktop(out):
    """Engine, game and launcher as one folder to unpack: ``python incomers.py`` plays."""
    tree = home()
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    top = "incomers/"
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, base in ((os.path.join(tree, "engine"), "engine"), (os.path.join(ROOT, "games", GAME), "games/" + GAME)):
            for where, dirs, names in os.walk(folder):
                dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", "saves", ".editor-backup"))
                for name in sorted(names):
                    if name.endswith(".pyc"):
                        continue
                    full = os.path.join(where, name)
                    z.write(full, top + base + "/" + os.path.relpath(full, folder).replace(os.sep, "/"))
                    n += 1
        z.write(os.path.join(tree, "clio.py"), top + "clio.py")
        z.write(os.path.join(tree, "LICENSE"), top + "LICENSE")
        z.write(os.path.join(ROOT, "incomers.py"), top + "incomers.py")
        z.write(os.path.join(ROOT, "README.md"), top + "README.md")
        z.writestr(top + "NOTICE", open(os.path.join(ROOT, "NOTICE"), encoding="utf-8").read() + "\n----\n\n"
                   + open(os.path.join(tree, "NOTICE"), encoding="utf-8").read())
        n += 5
    say("%s: %d files, %.1f MB." % (os.path.relpath(out, ROOT), n, os.path.getsize(out) / 1e6))
    return out


def test():
    tree = home()
    put_game(tree)
    shutil.copyfile(os.path.join(ROOT, "tests", "test_incomers.py"), os.path.join(tree, "tests", "test_incomers.py"))
    return subprocess.call([sys.executable, "-m", "unittest", "tests.test_invaders", "tests.test_voyage",
                            "tests.test_term", "tests.test_soundtracks", "tests.test_hall", "tests.test_incomers"], cwd=tree,
                           env=dict(os.environ, INCOMERS_REPO=ROOT))


def version():
    """The game's version, as its game.json has it."""
    with open(os.path.join(ROOT, "games", GAME, "game.json"), encoding="utf-8") as f:
        return str(json.load(f).get("version") or "0")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Put INCOMERS together with the CLIo engine.")
    ap.add_argument("--clio", metavar="PATH", help="a CLIo checkout to build from (copied; default: fetch the pinned commit)")
    ap.add_argument("--web", metavar="ZIP", help="write the itch.io HTML upload")
    ap.add_argument("--player", choices=sorted(PLAYERS), default="xterm", help="the terminal --web shows it in (docs/TERMINAL.md)")
    ap.add_argument("--zip", metavar="ZIP", help="write engine + game + launcher as one zip")
    ap.add_argument("--test", action="store_true", help="run the wave tests and the game's tests")
    ap.add_argument("--version", action="store_true", help="print the game's version (games/incomers/game.json)")
    args = ap.parse_args(argv)
    if args.version:
        print(version())
        return 0
    if args.clio or not (args.web or args.zip or args.test) or stale():
        build(args.clio)
    code = 0
    if args.test:
        code = test()
    if args.web:
        web(args.web, args.player)
    if args.zip:
        desktop(args.zip)
    return code


if __name__ == "__main__":
    sys.exit(main())
