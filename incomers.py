#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""INCOMERS: They're just incoming.

    python incomers.py                  play
    python incomers.py --level p1       straight into a wave (h1 h2 h3: hold; p1 p2 p3: pacify)
    python incomers.py --edit           open the game in the CLIo editor, a page in your browser
    python incomers.py --check          validate the game's data files
    python incomers.py --get-picture    CLIo's optional downloads work as in any CLIo game (--get-motion too)

Every other option is CLIo's (``python incomers.py --help``). Needs only Python 3.8+.

The game is the folder games/incomers; it runs on the CLIo engine. Unpacked from a release zip the engine
is beside this file. In the repository it is put together the first time (tools/build.py: CLIo at a pinned
commit, with the wave engine in it), or set CLIO_HOME to a CLIo checkout that already has waves.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(ROOT, "games", "incomers")


def engine():
    if os.path.isfile(os.path.join(ROOT, "clio.py")):         # a release: the engine came with it
        return ROOT
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build
    return build.home()


def main(argv):
    home = engine()
    try:
        return subprocess.call([sys.executable, os.path.join(home, "clio.py"), GAME] + list(argv))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
