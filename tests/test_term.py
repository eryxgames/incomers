# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""CLIo's own terminal for a web page (engine/editor/web/term.mjs): what the engine writes, read as a terminal reads
it, and the keys it sends. Run in node, where there is one (its picture needs a browser)."""
import json
import os
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "engine", "editor", "web")
NODE = shutil.which("node")
SCRIPT = """
import { Grid, encodeKey } from %s;
const said = [];
const host = { bell() {}, answer(t) { said.push(t); }, osc(t) { said.push("osc " + t); }, mouse(m) { said.push("mouse " + m); },
  keyboard(lead, n) { said.push("keys " + lead + n); } };
const jobs = JSON.parse(await new Promise((r) => { let s = ""; process.stdin.on("data", (d) => s += d).on("end", () => r(s)); }));
const out = jobs.map((job) => {
  if (job.key) return encodeKey(...job.key);
  said.length = 0;
  const g = new Grid(job.size[0], job.size[1], { foreground: "#ffffff", background: "#000000" });
  for (const part of job.write) Array.isArray(part) ? g.size(part[0], part[1]) : g.write(part, host);
  const at = job.at ? Array.from(g.cell.slice((job.at[1] * g.cols + job.at[0]) * 4, (job.at[1] * g.cols + job.at[0]) * 4 + 4)) : null;
  return { text: g.text(), x: g.x, y: g.y, at, said: [...said] };
});
console.log(JSON.stringify(out));
"""


def ask(*jobs):
    from pathlib import Path
    script = SCRIPT % json.dumps(Path(WEB, "term.mjs").resolve().as_uri())
    run = subprocess.run([NODE, "--input-type=module", "-e", script], input=json.dumps(jobs), capture_output=True, text=True,
                         encoding="utf-8", timeout=60)
    if run.returncode:
        raise AssertionError(run.stderr)
    return json.loads(run.stdout)


def put(*parts, size=(10, 4), at=None):
    return {"write": list(parts), "size": size, "at": at}


@unittest.skipUnless(NODE, "needs node")
class GridTests(unittest.TestCase):
    def test_text_lines_and_the_cursor(self):
        a, b, c, d = ask(put("ab\ncd"), put("0123456789xy"), put("1\n2\n3\n4\n5"), put("\x1b[2;3Hx\x1b[1;1Hy\x1b[9;99Hz"))
        self.assertEqual(a["text"], "ab\ncd\n\n")
        self.assertEqual(b["text"], "0123456789\nxy\n\n")
        self.assertEqual(c["text"], "2\n3\n4\n5")
        self.assertEqual(d["text"], "y\n  x\n\n         z")

    def test_a_sequence_may_come_in_pieces(self):
        whole = put("\x1b[38;2;10;20;30mX", at=(0, 0))
        cut = put("\x1b", "[38;2;1", "0;20;3", "0mX", at=(0, 0))
        a, b = ask(whole, cut)
        self.assertEqual(a["at"][:2], [88, (10 << 16) | (20 << 8) | 30])
        self.assertEqual(a["at"], b["at"])

    def test_colours_and_what_is_laid_on_them(self):
        a, b, c, d = ask(put("\x1b[38;5;196;48;5;16mX", at=(0, 0)), put("\x1b[31mX\x1b[0m", at=(0, 0)),
                         put("\x1b[38;2;200;0;0;48;2;0;0;100;7mX", at=(0, 0)), put("\x1b[1;4mX\x1b[22;24mY", at=(1, 0)))
        self.assertEqual(a["at"][1:3], [0xff0000, 0])
        self.assertEqual(b["at"][1], 0xcd3131)
        self.assertEqual(c["at"][1:3], [100, 200 << 16])
        self.assertEqual(d["at"][3], 0)

    def test_clearing(self):
        a, b = ask(put("aaaa\nbbbb\ncccc\x1b[2;3H\x1b[K"), put("aaaa\nbbbb\ncccc\x1b[2;3H\x1b[J"))
        self.assertEqual(a["text"], "aaaa\nbb\ncccc\n")
        self.assertEqual(b["text"], "aaaa\nbb\n\n")

    def test_the_other_screen_and_back(self):
        a, b = ask(put("menu\x1b[?1049h\x1b[Hgame"), put("menu\x1b[?1049h\x1b[Hgame", [12, 5], "\x1b[?1049l"))
        self.assertEqual(a["text"].split("\n")[0], "game")
        self.assertEqual(b["text"].split("\n")[0], "menu")

    def test_a_smaller_window_keeps_the_last_lines(self):
        a, = ask(put("1\n2\n3\n4", [6, 2]))
        self.assertEqual((a["text"], a["y"]), ("3\n4", 1))

    def test_what_it_answers(self):
        a, = ask(put("\x1b[?u\x1b[c\x1b[>11u\x1b[<u\x1b[?1000h\x1b[?1006h\x1b[?1000l\x1b]0;Name\x07\x1b[2;3H\x1b[6n"))
        self.assertEqual(a["said"], ["keys ?0", "\x1b[?62;22c", "keys >11", "keys <0", "mouse 1000", "mouse null", "osc 0;Name", "\x1b[2;3R"])

    def test_it_reads_what_the_engine_draws(self):
        """A frame of the engine's own painter shows as it was meant."""
        from engine.frame import Painter
        paint = Painter(3)
        line = paint.text([("HEAT ", "dim"), ("███", "ammo")], 10)
        a, = ask(put("\x1b[H" + (line if isinstance(line, str) else "".join(c[0] or "" for c in line))))
        self.assertEqual(a["text"].split("\n")[0], "HEAT ███")


@unittest.skipUnless(NODE, "needs node")
class KeyTests(unittest.TestCase):
    def keys(self, *names, kitty=True, **mods):
        return ask(*[{"key": [n, k, mods, kitty]} for n, k in names])

    def test_the_engine_reads_every_key_it_sends(self):
        from engine.keys import kitty_event
        names = {"ArrowLeft": "left", "ArrowUp": "up", " ": "space", "Enter": "enter", "Escape": "esc", "Tab": "tab", "a": "a",
                 "3": "3", "PageDown": "pgdn", "Backspace": "backspace", "Delete": "delete", "Home": "home", "ř": "ř"}
        kinds = {1: "press", 2: "repeat", 3: "release"}
        jobs = [(n, k) for n in names for k in kinds]
        for (n, k), text in zip(jobs, self.keys(*jobs)):
            e = kitty_event(text[1:])
            self.assertIsNotNone(e, (n, k, text))
            self.assertEqual((e.name, e.kind), (names[n], kinds[k]))

    def test_a_plain_terminals_keys_where_nobody_asked_for_more(self):
        got = self.keys(("ArrowLeft", 1), ("ArrowLeft", 2), ("ArrowLeft", 3), ("Enter", 1), ("x", 1), ("F5", 1), ("Shift", 1), kitty=False)
        self.assertEqual(got, ["\x1b[D", "\x1b[D", None, "\r", "x", "\x1b[15~", None])
        self.assertEqual(self.keys(("c", 1), kitty=False, ctrl=True), ["\x03"])


class PageTests(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(WEB, name), encoding="utf-8") as f:
            return f.read()

    def test_the_page_can_have_either(self):
        page = self.read("play.mjs")
        self.assertIn('"./term.mjs"', page)
        self.assertIn("lib/xterm.mjs", page)

    def test_the_page_has_what_it_asks_of_a_terminal(self):
        term = self.read("term.mjs")
        for name in ("onData(", "onResize(", "onTitleChange(", "write(", "focus(", "fit(", "clearTextureAtlas(", "get cols(", "get rows(",
                     "get events(", "hold(", "release("):
            self.assertIn(name, term)

    def test_python_waits_for_a_message_where_nothing_is_shared(self):
        worker = self.read("play.js")
        self.assertIn("run_sync", worker)
        self.assertIn('"runPythonAsync"', worker)
        self.assertIn("WebAssembly.Suspending", self.read("play.mjs"))

    def test_at_the_end_the_page_can_be_clicked(self):
        page, script = self.read("play.html"), self.read("play.mjs")
        self.assertRegex(page, r"#screen \{[^}]*isolation: isolate")       # xterm.js lays a canvas over all it can reach
        self.assertIn("ALONE ? [[", script)                                # one game in the pack: no list of others
        self.assertIn("registerOscHandler(52", script)                     # and a code can be copied out of it
        self.assertIn("registerOscHandler", self.read("term.mjs"))

    def test_opened_from_a_disk_the_game_starts_once(self):
        page, script = self.read("play.html"), self.read("play.mjs")
        self.assertIn('location.protocol === "file:"', page)       # local.js starts it, with the files...
        self.assertRegex(script, r'if \(LOCAL \|\| location\.protocol !== "file:"\) \{\n  main\(\)')  # ...and the page's own script does not


if __name__ == "__main__":
    unittest.main()
