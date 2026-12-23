#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Daniel Sandner
"""Other players in the hall of fame that comes with the game: their codes, from the comments, into game.json.

    python tools/hall.py KX7-M781-77R5-Z9CR ...     what each code says; good ones go into games/incomers/game.json
    python tools/hall.py < comments.txt             the same, for every code found in a text (paste the comments whole)
    python tools/hall.py --look CODE ...            only says what they are
    python tools/hall.py                            who is in it now

They are "guests" there (invaders.hall.guests). Who plays the next version finds them in the tables. A code's check
finds a wrong sign, not a cheat: a score that looks too good, look at twice.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "games", "incomers", "game.json")


def main(argv):
    sys.path.insert(0, os.path.join(ROOT, "engine"))
    import hall                                          # (it needs nothing of the engine for codes)
    with open(GAME, encoding="utf-8") as f:
        game = json.load(f)
    spec = game["invaders"]["hall"]
    guests, look = spec.setdefault("guests", []), "--look" in argv
    given = [a for a in argv if not a.startswith("--")]
    if not given and not sys.stdin.isatty():
        given = re.findall(r"\b[A-Za-z0-9]{3}(?:-[A-Za-z0-9]{4}){3}\b", sys.stdin.read())
    new = 0
    with open(os.path.join(os.path.dirname(GAME), "waves.json"), encoding="utf-8") as f:
        waves = json.load(f)

    def said(code):
        n, season, e = hall.decode(game["id"], code)
        if n >= len(spec["boards"]) or season != spec.get("season", 1):
            raise ValueError("of another version (season %d, table %d)" % (season, n))
        board = spec["boards"][n]
        return board, "%s  %6d  %-22s %-9s %s" % (e["letters"], e["score"], waves[board]["name"], hall.said(e, waves[board]), e["date"])
    for code in given or guests:
        try:
            print("%s  %s" % (code.upper(), said(code)[1]), end="")
        except ValueError as e:
            print("%s  no: %s" % (code, e))
            continue
        code = code.upper()
        if given and not look and code not in guests:
            guests.append(code)
            new += 1
            print("  + added", end="")
        print()
    if new:
        with open(GAME, "w", encoding="utf-8") as f:
            f.write(json.dumps(game, ensure_ascii=False, indent=1) + "\n")
        print("%d added: they come with the next version." % new)
    elif not given:
        print("%d guests come with the game." % len(guests))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
