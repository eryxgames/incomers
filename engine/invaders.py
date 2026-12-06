# SPDX-License-Identifier: Apache-2.0
# Copyright 2024-2026 Daniel Sandner
"""Waves: a formation of invaders marching down on a platform, played from either side, in real time.

A wave (``waves.json``) is a field of slots, a formation, a platform and a side::

    "first_contact": {"name": "First contact", "side": "hold", "field": [11, 10], "land": 3,
                      "formation": ["gggggggg",
                                    "gggggggg",
                                    ".gsggsg."],
                      "platform": {"kind": "ship", "lives": 3}}

``side``: ``hold`` (the player is the platform; the wave is won when no invader is left) or ``send``
(the player is the invaders: a ``budget`` is spent on kinds of the ``roster``, set out on a ``grid``,
then led down against a platform flown by a ``profile``; won when ``land`` of them are down or the
platform is gone). The rules are the same on both sides: one table of kinds, one platform.

An invader kind (``invaders.json``) is a picture and what it can do::

    "shield": {"name": "Shield", "char": "s", "sprite": "inv_shield", "hp": 3, "cost": 3, "score": 30,
               "fire": 0, "skills": [{"skill": "armor", "power": 1}]}

``sprite`` names a sprite of ``sprites.json`` (its ``frames`` are its steps, its ``lod`` the smaller
drawings a small window gets). ``skills``: ``armor`` (a hit only opens it, for ``power`` seconds: the hits that follow count), ``bomb`` (slow
shots that burst, ``power`` slots wide), ``dive`` (it leaves the formation every ``every`` seconds and
goes for the platform), ``jam`` (the platform's gun heats by ``power`` a second while it lives),
``split`` (dead, it is ``count`` of ``into``), ``mark`` (those beside it fire ``power`` faster).

The formation steps on a beat, which shortens as its ranks thin. An invader with nobody beside it
leaves the formation: a rogue, quick, with one hit left, that goes for the platform. The platform's
gun heats with every shot and locks when it is too hot; pickups change its trigger, payload and barrel.

As engine/arcade.py it runs at a fixed rate on whole numbers alone, with no chance and no clock: the
same keys at the same ticks play it the same way.
"""
from __future__ import annotations

from .arcade import clamp, colour, sign
from .realtime import RATE, Controls

FP = 256                                             # a slot, in the units positions and speeds are kept in
HALF = FP // 2
SIDES = ("hold", "send")
SKILLS = {"armor": "a hit only opens it, for 'power' seconds: the hits that follow in that time count (piercing shots always do)",
          "bomb": "slow shots that burst 'power' slots wide where the platform stands",
          "dive": "leaves the formation every 'every' seconds and goes for the platform",
          "jam": "the platform's gun heats by 'power' a second while it lives",
          "split": "dead, it is 'count' of the kind 'into', loose",
          "mark": "the invaders beside it fire 'power' (0 to 1) faster"}
AIMS = ("sweep", "near", "value", "low")
PLATFORMS = ("ship", "rail")
SLOTS = ("trigger", "payload", "barrel")

# The keys (any of them): arrows, WASD, the vi keys; space or x fires (and sets down, in a draft).
LEFT, RIGHT = ("left", "a", "h"), ("right", "d", "l")
UP, DOWN = ("up", "w", "k"), ("down", "s", "j")
FIRE = ("space", "x")
PAUSE = ("esc", "p")
NEXT, PREV = ("tab", "]", "."), ("[", ",")
REMOVE = ("backspace", "delete", "z")
LAUNCH = ("enter",)

KIND = {"name": None, "char": None, "sprite": None, "color": "#e8e8e0", "hp": 1, "cost": 1, "score": 10,
        "fire": 5.0,       # seconds between its shots while nobody of its own is under it (0: it never fires)
        "shot": 3.6,       # slots a second, its shots
        "damage": 1, "skills": [], "drops": None, "about": ""}
GRUNT = {"name": "Grunt", "char": "g"}               # what a game with no invaders.json has

PLATFORM = {"kind": "ship", "sprite": None, "color": "#40c8ff",
            "speed": 7.0,          # slots a second
            "lives": 3,
            "stops": None,         # a rail's stops, in slots from the left (none: every second slot)
            "shot": 10.0,          # slots a second, its shots
            "every": 0.45,         # seconds between shots, at least
            "damage": 1,
            "heat": 16,            # a shot heats the gun by this
            "cool": 18,            # and it cools by this a second
            "limit": 100,          # at this it locks
            "resume": 40,          # until it is down to this
            "invulnerable": 1.5}   # seconds after a hit in which nothing hurts it

# What a pickup does: a slot of the gun set to something for a time, or the gun cooled, or a life.
MODS = {"rapid": {"name": "Rapid trigger", "slot": "trigger", "char": "R", "color": "#ffd84a", "time": 14},
        "burst": {"name": "Burst trigger", "slot": "trigger", "char": "U", "color": "#ffb04a", "time": 14},
        "pierce": {"name": "Piercing payload", "slot": "payload", "char": "P", "color": "#b07cff", "time": 14},
        "blast": {"name": "Blast payload", "slot": "payload", "char": "B", "color": "#ff7050", "time": 14},
        "twin": {"name": "Twin barrel", "slot": "barrel", "char": "T", "color": "#60e0ff", "time": 14},
        "spread": {"name": "Spread barrel", "slot": "barrel", "char": "S", "color": "#8fd14f", "time": 14},
        "coolant": {"name": "Coolant", "char": "C", "color": "#a0c8ff", "cool": True},
        "life": {"name": "Spare platform", "char": "+", "color": "#ff5a7a", "lives": 1}}

# Who flies the platform when the player does not. Each has a way it can be beaten (``hint`` says it).
PROFILES = {
    "sweeper": {"name": "Sweeper", "aim": "sweep", "dodge": 0, "calm": 100, "rogues": True, "think": 1,
                "hint": "Sweeps from edge to edge and fires at whatever is above. It never looks up, "
                        "and it runs its gun hot."},
    "sniper": {"name": "Sniper", "aim": "value", "dodge": 3, "calm": 70, "rogues": False, "think": 3,
               "hint": "Goes for the costliest invader it can see and steps out of the way of shots. "
                       "It has no eyes for a rogue."},
    "camper": {"name": "Camper", "aim": "near", "dodge": 3, "calm": 75, "rogues": True, "think": 3,
               "home": 0.2, "reach": 3.0,
               "hint": "Holds one side of the field and gives up nothing near it. The far side it leaves alone."},
    "ace": {"name": "Ace", "aim": "low", "dodge": 4, "calm": 85, "rogues": True, "think": 1,
            "hint": "Takes whatever is lowest, keeps its gun cool, and is hard to hit."},
}
PROFILE = {"aim": "near", "dodge": 0, "calm": 80, "rogues": True, "think": 2, "home": None, "reach": None}

# The orders a formation's leader can give (side ``send``), and what each takes of the command it has.
SIGNALS = {"shift": {"key": "1", "cost": 1, "label": "Shift", "about": "the formation turns round now"},
           "drop": {"key": "2", "cost": 2, "label": "Drop", "about": "it comes down a rank now"},
           "volley": {"key": "3", "cost": 2, "label": "Volley", "about": "every invader with a clear shot fires"},
           "break": {"key": "4", "cost": 1, "label": "Break", "about": "the leader leaves the formation, a rogue"}}
COMMAND = {"most": 6, "start": 2, "every": 4}        # command held at most, at the start; a point every so many beats

RULES = {"beat": [0.8, 0.12],      # seconds a beat lasts: a full formation's, the last invader's
         "step": 0.5,              # slots the formation moves a beat
         "drop": 0.4,              # slots it comes down at an edge
         "top": 0.5,               # slots from the top it starts at
         "rogue": 2.4,             # slots a second, a rogue coming down
         "shots": 5,               # invaders' shots in the air at most
         "pickup": 2.5}            # slots a second, a pickup falling

COLORS = {"sky": "#06080c", "star": "#1c2230", "ground": "#39424f", "line": "#5a1f24", "shot": "#fffff0",
          "enemy_shot": "#ff8a5c", "bomb": "#ffd84a", "blast": "#ffb060", "flash": "#ffffff", "lead": "#60e0ff", "open": "#ff9a6a",
          "cursor": "#ffd84a", "grid": "#34455c", "platform": "#40c8ff", "platform2": "#e8f8ff", "hot": "#ff5040"}

SOUNDS = {"march": ("march", "step"), "shoot": ("shoot", "tick"), "enemy_shoot": ("enemy_shoot", "tick"),
          "kill": ("kill", "enemy_down"), "clang": ("clang", "guard"), "hurt": ("hurt", None),
          "die": ("die", "lose"), "pickup": ("pickup", "pickup"), "overheat": ("overheat", "locked"),
          "land": ("land", "alarm"), "rogue": ("rogue", "special"), "blast": ("blast", "explosion"),
          "clear": ("clear", "win"), "place": ("place", "select"), "no": ("no", "error"),
          "signal": ("signal", "power"), "launch": ("launch", "teleport")}

# A picture for a kind that names no sprite (x: the kind's colour), and for the platform.
BUILTIN = {
    "invader": {"pixels": ["..x...x..", "...x.x...", "..xxxxx..", ".xx.x.xx.", "xxxxxxxxx", "x.x...x.x"],
                "frames": [["..x...x..", "x..x.x..x", "x.xxxxx.x", "xxx.x.xxx", ".xxxxxxx.", "..x...x.."]],
                "lod": [{"pixels": [".x..x.", "xxxxxx", "x.xx.x", ".x..x."],
                         "frames": [[".x..x.", "xxxxxx", "x.xx.x", "x....x"]]},
                        {"pixels": ["x.x", "xxx"], "frames": [["xxx", "x.x"]]}]},
    "platform": {"pixels": ["....x....", "...xxx...", ".xxxxxxx.", "xxxxxxxxx", "xxxxxxxxx"],
                 "lod": [{"pixels": ["..xx..", ".xxxx.", "xxxxxx"]}, {"pixels": [".x.", "xxx"]}]},
}


def _num(v, lo=None, hi=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return (lo is None or v >= lo) and (hi is None or v <= hi)


def settings_of(data):
    """game.json's ``invaders``: rules, the platform, mods, profiles, colours and sounds of all its waves."""
    cfg = (getattr(data, "config", None) or {}).get("invaders") or {}
    return cfg if isinstance(cfg, dict) else {}


def skills_of(spec):
    """A kind's skills as ``{skill: its own numbers}``."""
    out = {}
    for s in spec.get("skills") or []:
        if isinstance(s, str):
            s = {"skill": s}
        if isinstance(s, dict) and s.get("skill") in SKILLS:
            out[s["skill"]] = s
    return out


def kinds_of(data=None, spec=None):
    """The game's invader kinds (``invaders.json``), a wave's own over them; each whole, with its ``id``."""
    src = dict(getattr(data, "invaders", None) or {}) if data is not None else {}
    for k, v in ((spec or {}).get("kinds") or {}).items():
        if isinstance(v, dict):
            src[k] = dict(src.get(k, {}), **v)
    if not src:
        src = {"grunt": GRUNT}
    out = {}
    for k, v in src.items():
        if isinstance(v, dict):
            s = dict(KIND, **v)
            s["id"] = k
            s["name"] = s.get("name") or k.replace("_", " ").capitalize()
            s["char"] = s["char"] if isinstance(s.get("char"), str) and len(s["char"]) == 1 else k[:1]
            s["skill"] = skills_of(s)
            out[k] = s
    return out


def legend_of(kinds):
    return {s["char"]: k for k, s in kinds.items()}


def formation_rows(spec, key="formation"):
    m = spec.get(key)
    if isinstance(m, str):
        m = m.split("\n")
    return [r for r in m if isinstance(r, str)] if isinstance(m, list) else []


def profile_of(data, name):
    """A pilot's profile, whole: the engine's by that name with the game's over it (or just the game's)."""
    if isinstance(name, dict):
        return dict(PROFILE, **name)
    own = (settings_of(data).get("profiles") or {}).get(name) if data is not None else None
    base = PROFILES.get(name) or {}
    p = dict(PROFILE, **base)
    if isinstance(own, dict):
        p.update(own)
    p.setdefault("name", str(name).capitalize())
    return p


def mods_of(data):
    out = {k: dict(v) for k, v in MODS.items()}
    for k, v in ((settings_of(data).get("mods") if data is not None else None) or {}).items():
        if isinstance(v, dict):
            out[k] = dict(out.get(k, {}), **v)
    return out


class Unit:
    """An invader: in the formation at slot ``c, r``, or a rogue with a place and a speed of its own."""
    __slots__ = ("kind", "spec", "c", "r", "x", "y", "hp", "alive", "rogue", "timer", "dive", "flash", "cool",
                 "landed", "sway", "n", "open")

    def __init__(self, spec, c, r, n=0):
        self.kind, self.spec, self.c, self.r, self.n = spec["id"], spec, c, r, n
        self.x = self.y = 0
        self.hp = max(1, int(spec.get("hp", 1)))
        self.alive, self.rogue, self.landed = True, False, False
        self.timer = self.dive = self.flash = self.cool = self.sway = self.open = 0

    @property
    def cx(self):
        return self.x + HALF

    def key(self):
        return (self.kind, self.c, self.r, self.x, self.y, self.hp, self.alive, self.rogue, self.timer, self.dive,
                self.cool, self.landed, self.open)


class Shot:
    __slots__ = ("x", "y", "vx", "vy", "owner", "damage", "pierce", "blast", "alive")

    def __init__(self, x, y, vx, vy, owner, damage=1, pierce=0, blast=0):
        self.x, self.y, self.vx, self.vy, self.owner = x, y, vx, vy, owner
        self.damage, self.pierce, self.blast, self.alive = damage, pierce, blast, True

    def key(self):
        return (self.x, self.y, self.vx, self.vy, self.owner, self.pierce, self.blast)


class Platform:
    __slots__ = ("x", "y", "target", "lives", "invuln", "heat", "locked", "cool", "mods", "burst", "sliding",
                 "hits", "fired")

    def __init__(self):
        self.x = self.y = self.target = 0
        self.lives, self.invuln, self.heat, self.locked, self.cool = 3, 0, 0, False, 0
        self.mods = {}                                   # slot -> [what it is set to, ticks left]
        self.burst = 0
        self.sliding = 0
        self.hits = self.fired = 0

    @property
    def cx(self):
        return self.x + HALF

    def key(self):
        return (self.x, self.target, self.lives, self.invuln, self.heat, self.locked, self.cool, self.burst,
                tuple(sorted((k, v[0], v[1]) for k, v in self.mods.items())))


class Stage:
    """One wave being played: :meth:`step` it a tick at a time with :class:`engine.realtime.Controls`.

    ``result`` is ``won``, ``lost`` or ``quit`` as soon as it is decided; ``over`` follows when the wave
    has shown it. ``exact``: the keys are read by a terminal that says when one is let go (a held key
    then moves at once; elsewhere only after the time a terminal waits before it repeats)."""

    def __init__(self, spec, sid="wave", data=None, rate=RATE, exact=False):
        self.id, self.spec, self.rate, self.exact = sid, spec, rate, bool(exact)
        self.name = spec.get("title") or spec.get("name") or sid
        self.side = spec.get("side") if spec.get("side") in SIDES else "hold"
        cfg = settings_of(data)
        self.kinds = kinds_of(data, spec)
        self.legend = legend_of(self.kinds)
        self.mod_specs = mods_of(data)
        rules = dict(RULES, **(cfg.get("rules") or {}))
        rules.update(spec.get("rules") or {})
        self.rules = rules
        field = spec.get("field") if isinstance(spec.get("field"), (list, tuple)) and len(spec["field"]) == 2 else (11, 10)
        self.W, self.H = max(4, int(field[0])), max(5, int(field[1]))
        self.colors = {k: colour(v) for k, v in dict(COLORS, **(cfg.get("colors") or {}),
                                                     **(spec.get("colors") or {})).items()}
        self.sound_names = dict(SOUNDS)
        for src in (cfg.get("sounds"), spec.get("sounds")):
            for k, v in (src or {}).items():
                if isinstance(v, str):
                    self.sound_names[k] = (v, SOUNDS.get(k, (None, None))[1])
        ps = dict(PLATFORM, **(cfg.get("platform") or {}))
        ps.update(spec.get("platform") or {})
        self.pspec = ps
        r = float(rate)
        self.pv = {"speed": max(1, int(round(float(ps["speed"]) * FP / r))),
                   "shot": min(FP * 3 // 4, max(1, int(round(float(ps["shot"]) * FP / r)))),
                   "every": max(1, int(round(float(ps["every"]) * r))),
                   "heat": int(round(float(ps["heat"]) * 100)), "cool": max(0, int(round(float(ps["cool"]) * 100 / r))),
                   "limit": int(round(float(ps["limit"]) * 100)), "resume": int(round(float(ps["resume"]) * 100)),
                   "invuln": int(round(float(ps["invulnerable"]) * r)), "damage": max(1, int(ps.get("damage", 1)))}
        self.rail = ps.get("kind") == "rail"
        stops = ps.get("stops")
        if self.rail:
            if not (isinstance(stops, list) and stops):
                stops = list(range(0, self.W, 2))
            self.stops = sorted({clamp(int(round(float(s) * FP)), 0, (self.W - 1) * FP) for s in stops if _num(s)})
        else:
            self.stops = []
        beat = rules.get("beat")
        beat = beat if isinstance(beat, (list, tuple)) and len(beat) == 2 else RULES["beat"]
        self.beat_slow = max(2, int(round(float(beat[0]) * r)))
        self.beat_fast = max(2, min(self.beat_slow, int(round(float(beat[1]) * r))))
        self.step_x = max(1, int(round(float(rules["step"]) * FP)))
        self.drop_y = max(1, int(round(float(rules["drop"]) * FP)))
        self.rogue_v = max(1, int(round(float(rules["rogue"]) * FP / r)))
        self.pickup_v = max(1, int(round(float(rules["pickup"]) * FP / r)))
        self.max_shots = max(1, int(rules.get("shots", 6)))
        self.land_need = max(1, int(spec.get("land", 3)))
        self.hold_after = 3 if self.exact else max(3, int(round(0.55 * r)))
        self.signals = {k: dict(v) for k, v in SIGNALS.items()}
        for k, v in (cfg.get("signals") or {}).items():
            if k in self.signals and isinstance(v, dict):
                self.signals[k].update(v)
        self.cmd_spec = dict(COMMAND, **(cfg.get("command") or {}), **(spec.get("command") or {}))

        self.plat = p = Platform()
        p.lives = max(1, int(ps.get("lives", 3)))
        p.y = (self.H - 1) * FP
        p.x = p.target = self._snap((self.W - 1) * FP // 2)
        if self.rail:
            p.x = p.target = min(self.stops, key=lambda s: abs(s - p.x))
        self.profile = profile_of(data, spec.get("profile") or ("sweeper" if self.side == "send" else "ace"))
        self.pilot = Pilot(self, self.profile) if self.side == "send" else None

        self.units, self.shots, self.pickups, self.blasts = [], [], [], []
        self.ox = self.oy = 0
        self.dir = 1
        self.total = 0
        self.beat_left = self.beat_slow
        self.beats = 0
        self.landed = self.kills = self.score = self.lost_units = 0
        self.tick = self.ticks = 0
        self.result = self.over = self.why = None
        self.ending = 0
        self.events = []
        self.note = ("", "text", 0)
        self.key_dir = self.key_age = self.fire_age = 0
        # the side that sends: a draft first
        grid = spec.get("grid") if isinstance(spec.get("grid"), (list, tuple)) and len(spec["grid"]) == 2 else None
        rows = formation_rows(spec)
        cols = max([len(x) for x in rows] or [1])
        self.grid = (clamp(int(grid[0]), 1, self.W), clamp(int(grid[1]), 1, self.H - 2)) if grid \
            else (min(self.W, max(1, cols)), min(self.H - 2, max(1, len(rows))))
        self.budget = max(0, int(spec.get("budget", 0)))
        roster = spec.get("roster")
        self.roster = [k for k in roster if k in self.kinds] if isinstance(roster, list) and roster \
            else sorted(self.kinds, key=lambda k: (self.kinds[k].get("cost", 1), k))
        self.draft = {}
        self.cursor = [0, 0]
        self.pick = 0
        self.lead = 0                                    # the column the leader is in (side send)
        self.command = int(self.cmd_spec.get("start", 2))
        self.phase = "play"
        if self.side == "send":
            self.phase = "draft"
            for r_, row in enumerate(rows[:self.grid[1]]):   # a formation given is a draft to start from
                for c_, ch in enumerate(row[:self.grid[0]]):
                    k = self.legend.get(ch)
                    if k in self.roster and self.spent() + self.cost(k) <= self.budget:
                        self.draft[(c_, r_)] = k
        else:
            self._muster({(c_, r_): self.legend[ch] for r_, row in enumerate(rows) for c_, ch in enumerate(row)
                          if ch in self.legend})
        self.paused = "ready" if spec.get("intro") or spec.get("ready", True) else None

    # ---- set up ------------------------------------------------------------ #
    def _snap(self, x):
        return clamp((x + HALF // 2) // HALF * HALF, 0, (self.W - 1) * FP)

    def cost(self, kind):
        return max(0, int(self.kinds[kind].get("cost", 1)))

    def spent(self):
        return sum(self.cost(k) for k in self.draft.values())

    def _period(self, spec):
        f = float(spec.get("fire") or 0)
        return max(2, int(round(f * self.rate))) if f > 0 else 0

    def _muster(self, placed):
        """The formation from ``{(c, r): kind}``: in the middle of the field, at the top."""
        self.units = []
        if placed:
            c0 = min(c for c, _ in placed)
            r0 = min(r for _, r in placed)
        else:
            c0 = r0 = 0
        for n, ((c, r), kind) in enumerate(sorted(placed.items(), key=lambda kv: (kv[0][1], kv[0][0]))):
            u = Unit(self.kinds[kind], c - c0, r - r0, n)
            per = self._period(u.spec)
            u.timer = per // 2 + ((u.c * 37 + u.r * 17) % per) if per else 0
            dv = u.spec["skill"].get("dive")
            if dv:
                every = max(2, int(round(float(dv.get("every", 6)) * self.rate)))
                u.dive = every // 2 + ((u.c * 29 + u.r * 53) % every)
            self.units.append(u)
        cols = max([u.c for u in self.units] or [0]) + 1
        self.ox = clamp(((self.W - cols) * FP // 2) // self.step_x * self.step_x, 0, max(0, (self.W - cols) * FP))
        self.oy = int(round(float(self.rules["top"]) * FP))
        self.dir = 1
        self.total = len(self.units)
        self._place()
        self._loosen()
        self.beat_left = self._beat()
        self.lead = cols // 2
        self._lead_ok()

    def _place(self):
        for u in self.units:
            if u.alive and not u.rogue:
                u.x, u.y = self.ox + u.c * FP, self.oy + u.r * FP

    def formed(self):
        return [u for u in self.units if u.alive and not u.rogue]

    def rogues(self):
        return [u for u in self.units if u.alive and u.rogue]

    def _beat(self):
        n = len(self.formed())
        if self.total <= 1:
            return self.beat_slow
        k = max(0, n - 1)
        return self.beat_fast + (self.beat_slow - self.beat_fast) * k // max(1, self.total - 1)

    def exposed(self):
        """The lowest invader of each column of the formation: ``{c: unit}``."""
        low = {}
        for u in self.formed():
            if u.c not in low or u.r > low[u.c].r:
                low[u.c] = u
        return low

    def leader(self):
        return self.exposed().get(self.lead) if self.side == "send" else None

    def _lead_ok(self):
        low = self.exposed()
        if low and self.lead not in low:
            self.lead = min(low, key=lambda c: (abs(c - self.lead), c))

    def tell(self, text, role="text", seconds=2.5):
        self.note = (text, role, self.tick + int(seconds * self.rate))

    # ---- a tick ------------------------------------------------------------ #
    def step(self, c):
        """One tick: the keys, the platform, the formation's beat, the rogues, the shots, what hits what."""
        self.events = []
        self.tick += 1
        if self.over:
            return
        if c.hit("ctrl-d", "ctrl-c"):
            self.result = self.over = self.result or "quit"
            return
        if self.result:
            self.ending -= 1
            self._blasts()
            if self.ending <= 0:
                self.over = self.result
            return
        if self.paused:
            if c.hit("q"):
                self.result = self.over = "quit"
            elif c.pressed and (self.paused == "ready" or c.hit(*(PAUSE + ("enter", "space")))):
                self.paused = None
            return
        if c.hit(*PAUSE):
            self.paused = "paused"
            return
        if self.phase == "draft":
            self._draft(c)
            return
        self.ticks += 1
        if self.side == "hold":
            move, tap, fire = self._keys(c)
            self._platform(move, tap, fire)
        else:
            self._lead(c)
            move, fire = self.pilot.intent()
            self._platform(move, 0, fire, smooth=True)
        self._formation()
        self._rogues()
        self._shots()
        self._pickups()
        self._blasts()
        self._goal()

    # ---- the platform ------------------------------------------------------ #
    def _keys(self, c):
        """The player's keys as what the platform is asked: ``(slide, tap, fire)``."""
        hit = int(c.hit(*RIGHT)) - int(c.hit(*LEFT))
        ax = c.axis(LEFT, RIGHT)
        if hit:
            self.key_dir, self.key_age = hit, 0
        elif ax and ax == self.key_dir:
            self.key_age += 1
        else:
            self.key_dir = self.key_age = 0
        slide = self.key_dir if self.key_dir and self.key_age >= self.hold_after else 0
        fire = c.hit(*FIRE)
        if c.down(*FIRE):
            self.fire_age += 1
            fire = fire or self.fire_age >= self.hold_after
        else:
            self.fire_age = 0
        return slide, hit, fire

    def _platform(self, slide, tap, fire, smooth=False):
        p, v = self.plat, self.pv
        most = (self.W - 1) * FP
        if self.rail:
            want = tap or (slide if self.tick % 5 == 0 else 0)
            if smooth and slide and p.x == p.target:
                want = slide
            if want:
                near = [s for s in self.stops if (s > p.target if want > 0 else s < p.target)]
                if near:
                    p.target = min(near) if want > 0 else max(near)
        elif smooth:
            p.target = clamp(p.x + slide * v["speed"], 0, most)
        else:
            if tap:
                base = p.target if sign(p.target - p.x) in (0, tap) else p.x
                p.target = clamp(self._snap(base) + tap * HALF, 0, most)
                p.sliding = 0
            if slide:
                p.target = clamp(p.x + slide * v["speed"] * 2, 0, most)
                p.sliding = slide
            elif p.sliding:                              # let go: on to the next half slot that way
                d, p.sliding = p.sliding, 0
                p.target = clamp(-(-p.x // HALF) * HALF if d > 0 else p.x // HALF * HALF, 0, most)
        if p.x != p.target:
            p.x += clamp(p.target - p.x, -v["speed"], v["speed"])
        if p.invuln:
            p.invuln -= 1
        if p.cool:
            p.cool -= 1
        for slot in list(p.mods):
            p.mods[slot][1] -= 1
            if p.mods[slot][1] <= 0:
                del p.mods[slot]
        for u in self.units:                             # jammers heat the gun
            if u.alive and "jam" in u.spec["skill"]:
                p.heat += int(round(float(u.spec["skill"]["jam"].get("power", 4)) * 100 / self.rate))
        fired = False
        if p.burst and not p.locked and p.cool == 0:
            p.burst -= 1
            self._volley_up()
            p.cool = 2 if p.burst else v["every"] * 3 // 2
            fired = True
        elif fire and not p.locked and p.cool == 0:
            trigger = p.mods.get("trigger", ("single",))[0]
            heat = v["heat"]
            if trigger == "rapid":
                p.cool, heat = max(2, v["every"] // 2), heat * 6 // 10
            elif trigger == "burst":
                p.burst, p.cool, heat = 2, 2, heat * 2
            else:
                p.cool = v["every"]
            self._volley_up()
            p.heat += heat
            fired = True
        if not fired:
            p.heat = max(0, p.heat - v["cool"])
        if not p.locked and p.heat >= v["limit"]:
            p.locked, p.burst = True, 0
            p.heat = v["limit"]
            self.events.append("overheat")
            if self.side == "hold":
                self.tell("OVERHEATED. The gun is locked until it cools.", "hurt")
        elif p.locked and p.heat <= v["resume"]:
            p.locked = False

    def _volley_up(self):
        p, v = self.plat, self.pv
        payload = p.mods.get("payload", ("plain",))[0]
        barrel = p.mods.get("barrel", ("straight",))[0]
        pierce = 3 if payload == "pierce" else 0
        blast = FP * 5 // 4 if payload == "blast" else 0
        y = p.y - 1
        if barrel == "twin":
            where = [(p.cx - FP // 4, 0), (p.cx + FP // 4, 0)]
        elif barrel == "spread":
            side = max(1, v["shot"] // 5)
            where = [(p.cx, 0), (p.cx, -side), (p.cx, side)]
        else:
            where = [(p.cx, 0)]
        for x, vx in where:
            self.shots.append(Shot(x, y, vx, -v["shot"], "platform", v["damage"], pierce, blast))
        p.fired += 1
        self.events.append("shoot")

    def _hurt_platform(self, why="shot"):
        p = self.plat
        if p.invuln or self.result:
            return False
        p.lives -= 1
        p.hits += 1
        p.invuln = self.pv["invuln"]
        self.blasts.append([p.cx, p.y + HALF, 0, FP])
        if p.lives <= 0:
            self.events.append("die")
            self._end("won" if self.side == "send" else "lost", "platform")
        else:
            self.events.append("hurt")
            if self.side == "send":
                self.score += 100
                self.tell("A hit. The platform has %d left." % p.lives, "good")
        return True

    # ---- the formation ----------------------------------------------------- #
    def _formation(self):
        formed = self.formed()
        if not formed:
            return
        self.beat_left -= 1
        if self.beat_left <= 0:
            self._march(formed)
            formed = self.formed()
        low = self.exposed()
        marked = set()
        for u in formed:
            mk = u.spec["skill"].get("mark")
            if mk:
                for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    marked.add((u.c + dc, u.r + dr, float(mk.get("power", 0.5))))
        quick = {}
        for c_, r_, pw in marked:
            quick[(c_, r_)] = max(quick.get((c_, r_), 0), pw)
        in_air = sum(1 for s in self.shots if s.owner == "invader")
        for u in formed:
            if u.flash:
                u.flash -= 1
            if u.cool:
                u.cool -= 1
            if u.open:
                u.open -= 1
            if low.get(u.c) is not u:
                continue
            if u.timer > 0:
                u.timer -= 2 if quick.get((u.c, u.r), 0) >= 0.5 and self.tick % 2 else 1
                if u.timer <= 0 and self._period(u.spec):
                    if in_air < self.max_shots:
                        self._fire(u)
                        in_air += 1
                    else:
                        u.timer = 3
            if u.dive > 0:
                u.dive -= 1
                if u.dive == 0:
                    self._loose(u)

    def _march(self, formed):
        left = min(u.c for u in formed) * FP + self.ox
        right = (max(u.c for u in formed) + 1) * FP + self.ox
        if (self.dir > 0 and right + self.step_x > self.W * FP) or (self.dir < 0 and left - self.step_x < 0):
            self.oy += self.drop_y
            self.dir = -self.dir
        else:
            self.ox += self.dir * self.step_x
        self.beats += 1
        self._place()
        self.events.append("march")
        if self.side == "send" and self.beats % max(1, int(self.cmd_spec.get("every", 4))) == 0:
            self.command = min(int(self.cmd_spec.get("most", 6)), self.command + 1)
        self._landing()
        self.beat_left = self._beat()

    def _landing(self):
        line = (self.H - 2) * FP + HALF
        down = [u for u in self.formed() if u.y >= line]
        for u in down:
            u.alive, u.landed = False, True
            self.landed += 1
            self.blasts.append([u.cx, u.y + HALF, 0, HALF])
        if down:
            self.events.append("land")
            if self.side == "send":
                self.score += 50 * len(down)
            self.tell("%d DOWN. %d of %d." % (len(down), self.landed, self.land_need),
                      "good" if self.side == "send" else "hurt")
            self._loosen()
            self._lead_ok()

    def _fire(self, u, now=False):
        s = u.spec
        per = self._period(s) or self.rate * 4
        v = max(1, int(round(float(s.get("shot", 4.5)) * FP / self.rate)))
        bomb = s["skill"].get("bomb")
        if bomb:
            self.shots.append(Shot(u.cx, u.y + FP, 0, max(1, v * 6 // 10), "invader", int(s.get("damage", 1)), 0,
                                   int(float(bomb.get("power", 1)) * FP)))
        else:
            self.shots.append(Shot(u.cx, u.y + FP, 0, v, "invader", int(s.get("damage", 1))))
        u.timer = per
        u.cool = max(3, per // 3)
        self.events.append("enemy_shoot")

    def _loose(self, u):
        """An invader leaves the formation: a rogue."""
        if u.rogue or not u.alive:
            return
        u.rogue = True
        u.hp = 1
        u.sway = (u.n * 7) % 24
        self.events.append("rogue")

    def _loosen(self):
        """Whoever of the formation has nobody beside it leaves it (the last of all too)."""
        formed = self.formed()
        at = {(u.c, u.r) for u in formed}
        for u in formed:
            if not any((u.c + dc, u.r + dr) in at for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                self._loose(u)

    def _rogues(self):
        p = self.plat
        for u in self.rogues():
            if u.flash:
                u.flash -= 1
            u.sway += 1
            want = sign(p.cx - u.cx)
            zig = 1 if (u.sway // 12) % 2 else -1
            vx = want * self.rogue_v * 3 // 4 + zig * self.rogue_v // 2
            u.x = clamp(u.x + vx, 0, (self.W - 1) * FP)
            u.y += self.rogue_v
            if u.y + FP * 7 // 8 > p.y + FP // 4 and abs(u.cx - p.cx) < FP * 3 // 4 and u.y < p.y + FP:
                u.alive = False
                self.blasts.append([u.cx, u.y + HALF, 0, HALF])
                self._hurt_platform("ram")
                self.lost_units += 1
            elif u.y >= self.H * FP:
                u.alive = False
                self.lost_units += 1

    # ---- the leader (side send) ---------------------------------------------- #
    def _lead(self, c):
        low = self.exposed()
        if not low:
            return
        self._lead_ok()
        step = int(c.hit(*RIGHT)) - int(c.hit(*LEFT))
        for name in c.pressed:                           # a tap on a column
            if name.startswith("col:"):
                try:
                    col = int(name[4:])
                except ValueError:
                    continue
                if col in low:
                    if col == self.lead:
                        step = 0
                        self._lead_fire(low[col])
                    self.lead = col
        if step:
            cols = sorted(low)
            i = cols.index(self.lead) + step
            if 0 <= i < len(cols):
                self.lead = cols[i]
        if c.hit(*FIRE):
            self._lead_fire(low[self.lead])
        for name, s in self.signals.items():
            if c.hit(s["key"], "sig:" + name):
                self.signal(name)

    def _lead_fire(self, u):
        if u.cool or not self._period(u.spec):
            self.events.append("no")
            return False
        self._fire(u)
        return True

    def signal(self, name):
        """An order to the formation, if there is command for it. True when it was given."""
        s = self.signals.get(name)
        formed = self.formed()
        if s is None or not formed or self.phase != "play":
            return False
        cost = int(s.get("cost", 1))
        if self.command < cost:
            self.events.append("no")
            self.tell("%s takes %d command. You have %d." % (s["label"], cost, self.command), "alert", 1.5)
            return False
        if name == "shift":
            self.dir = -self.dir
        elif name == "drop":
            self.oy += self.drop_y
            self._place()
            self._landing()
        elif name == "volley":
            for u in self.exposed().values():
                if self._period(u.spec):
                    self._fire(u)
        elif name == "break":
            u = self.leader()
            if u is None:
                return False
            self._loose(u)
            self._loosen()
            self._lead_ok()
        self.command -= cost
        self.events.append("signal")
        return True

    # ---- shots, pickups, blasts -------------------------------------------- #
    def _hit_unit(self, u, damage, pierce=False):
        armor = u.spec["skill"].get("armor")
        if armor and not pierce and not u.rogue:
            was = u.open
            u.open = max(2, int(round(float(armor.get("power", 1.5)) * self.rate)))
            if not was:                                  # the first hit only opens it
                u.flash = 2
                self.events.append("clang")
                return False
        u.hp -= damage
        u.flash = 3
        if u.hp > 0:
            return False
        u.alive = False
        self.kills += 1
        self.lost_units += 1
        if self.side == "hold":
            self.score += int(u.spec.get("score", 10))
        self.blasts.append([u.cx, u.y + HALF, 0, HALF])
        self.events.append("kill")
        split = u.spec["skill"].get("split")
        if split and split.get("into") in self.kinds and not u.rogue:
            n = clamp(int(split.get("count", 2)), 1, 4)
            for i in range(n):
                k = Unit(self.kinds[split["into"]], u.c, u.r, len(self.units))
                k.x = clamp(u.x + (i * 2 - (n - 1)) * FP // 3, 0, (self.W - 1) * FP)
                k.y = u.y
                k.rogue, k.hp, k.sway = True, 1, i * 12
                self.units.append(k)
        drop = u.spec.get("drops")
        if drop in self.mod_specs and self.side == "hold":
            self.pickups.append([u.cx, u.y + HALF, drop])
        if not u.rogue:
            self._loosen()
            self._lead_ok()
        return True

    def _shots(self):
        p = self.plat
        units = [u for u in self.units if u.alive]
        for s in self.shots:
            s.x += s.vx
            s.y += s.vy
            if s.owner == "platform":
                if s.y < 0 or s.x < 0 or s.x >= self.W * FP:
                    s.alive = False
                    continue
                for u in sorted(units, key=lambda u: -u.y):
                    if u.alive and u.x + FP // 8 <= s.x < u.x + FP * 7 // 8 and u.y <= s.y < u.y + FP * 7 // 8:
                        dead = self._hit_unit(u, s.damage, bool(s.pierce))
                        if s.blast:
                            self.blasts.append([s.x, s.y, 0, s.blast])
                            self.events.append("blast")
                            for o in units:
                                if o.alive and o is not u and abs(o.cx - s.x) <= s.blast and abs(o.y + HALF - s.y) <= s.blast:
                                    self._hit_unit(o, 1)
                        if s.pierce and dead:
                            s.pierce -= 1
                        else:
                            s.alive = False
                        break
            else:
                if s.blast and s.y >= p.y + HALF:
                    s.alive = False
                    self.blasts.append([s.x, p.y + HALF, 0, s.blast])
                    self.events.append("blast")
                    if abs(s.x - p.cx) <= s.blast:
                        self._hurt_platform("bomb")
                elif s.y >= self.H * FP:
                    s.alive = False
                elif p.x + FP // 8 <= s.x < p.x + FP * 7 // 8 and p.y + FP // 4 <= s.y:
                    s.alive = False
                    self._hurt_platform()
        self.shots = [s for s in self.shots if s.alive]

    def _pickups(self):
        p = self.plat
        keep = []
        for pk in self.pickups:
            pk[1] += self.pickup_v
            if pk[1] >= p.y and abs(pk[0] - p.cx) < FP * 3 // 4:
                self._take(pk[2])
            elif pk[1] < self.H * FP:
                keep.append(pk)
        self.pickups = keep

    def _take(self, mod):
        m, p = self.mod_specs[mod], self.plat
        if m.get("slot") in SLOTS:
            ticks = int(float(m.get("time", 14)) * self.rate)
            p.mods[m["slot"]] = [m.get("set") or mod, ticks]
        if m.get("cool"):
            p.heat, p.locked = 0, False
        if m.get("lives"):
            p.lives += int(m["lives"])
        self.events.append("pickup")
        self.tell(m.get("name") or mod, "good")

    def _blasts(self):
        for b in self.blasts:
            b[2] += 1
        self.blasts = [b for b in self.blasts if b[2] < 6]

    # ---- how it ends ------------------------------------------------------- #
    def _end(self, result, why):
        if self.result:
            return
        self.result, self.why = result, why
        self.ending = self.rate * 2
        if result == "won":
            self.events.append("clear")
            if self.side == "hold":
                self.score += 100 * max(0, self.plat.lives)
            else:
                self.score += 25 * max(0, self.budget - self.spent()) + 2 * max(0, 200 - self.beats)

    def _goal(self):
        if self.result:
            return
        if self.landed >= self.land_need:
            self._end("won" if self.side == "send" else "lost", "landed")
        elif not any(u.alive for u in self.units):
            self._end("lost" if self.side == "send" else "won", "cleared")

    def stats(self):
        return {"result": self.result, "why": self.why, "side": self.side, "score": self.score, "kills": self.kills,
                "landed": self.landed, "lives": self.plat.lives, "shots": self.plat.fired, "beats": self.beats,
                "spent": self.spent() if self.side == "send" else 0, "budget": self.budget,
                "seconds": round(self.ticks / float(self.rate), 1)}

    def key(self):
        """All that decides what comes next, as one value (two runs alike have the same)."""
        return (self.tick, self.phase, self.ox, self.oy, self.dir, self.beat_left, self.landed, self.score,
                self.command, self.lead, self.result, self.plat.key(), tuple(u.key() for u in self.units),
                tuple(s.key() for s in self.shots), tuple(tuple(p) for p in self.pickups),
                tuple(sorted(self.draft.items())))

    # ---- the draft (side send) --------------------------------------------- #
    def _draft(self, c):
        gw, gh = self.grid
        cur = self.cursor
        cur[0] = clamp(cur[0] + int(c.hit(*RIGHT)) - int(c.hit(*LEFT)), 0, gw - 1)
        cur[1] = clamp(cur[1] + int(c.hit(*DOWN)) - int(c.hit(*UP)), 0, gh - 1)
        n = len(self.roster)
        if c.hit(*NEXT):
            self.pick = (self.pick + 1) % n
        if c.hit(*PREV):
            self.pick = (self.pick - 1) % n
        for name in c.pressed:
            if name.isdigit() and 1 <= int(name) <= n:
                self.pick = int(name) - 1
            elif name.startswith("pick:") and name[5:].isdigit() and int(name[5:]) < n:
                self.pick = int(name[5:])
            elif name.startswith("slot:"):
                try:
                    sc, sr = (int(v) for v in name[5:].split(":"))
                except ValueError:
                    continue
                if 0 <= sc < gw and 0 <= sr < gh:
                    cur[0], cur[1] = sc, sr
                    if self.draft.get((sc, sr)) == self.roster[self.pick]:
                        self.remove(sc, sr)
                    else:
                        self.place(sc, sr)
        if c.hit(*FIRE):
            self.place(cur[0], cur[1])
        if c.hit(*REMOVE):
            self.remove(cur[0], cur[1])
        if c.hit("r"):
            for x in range(gw):
                if self.draft.get((x, cur[1])) != self.roster[self.pick]:
                    self.place(x, cur[1], quiet=True)
            self.events.append("place")
        if c.hit("c"):
            self.draft = {}
        if c.hit(*LAUNCH):
            self.launch()

    def place(self, c, r, kind=None, quiet=False):
        """Set an invader of the kind picked (or ``kind``) down in the draft, if the budget allows. True if so."""
        kind = kind or self.roster[self.pick]
        had = self.draft.get((c, r))
        left = self.budget - self.spent() + (self.cost(had) if had else 0)
        if kind not in self.roster or self.cost(kind) > left or not (0 <= c < self.grid[0] and 0 <= r < self.grid[1]):
            if not quiet:
                self.events.append("no")
                if kind in self.roster and self.cost(kind) > left:
                    self.tell("%s costs %d. %d left." % (self.kinds[kind]["name"], self.cost(kind), left), "alert", 1.5)
            return False
        self.draft[(c, r)] = kind
        if not quiet:
            self.events.append("place")
        return True

    def remove(self, c, r):
        if self.draft.pop((c, r), None):
            self.events.append("place")

    def launch(self):
        """The draft becomes the formation and comes on. False (and a word why) with nobody in it."""
        if self.phase != "draft":
            return False
        if not self.draft:
            self.events.append("no")
            self.tell("Nobody is in the formation yet.", "alert")
            return False
        self._muster(dict(self.draft))
        self.phase = "play"
        self.events.append("launch")
        return True


def make(data, sid, rate=RATE, exact=False):
    """The wave ``sid`` of a game, ready to play."""
    spec = (getattr(data, "waves", None) or {}).get(sid)
    if not isinstance(spec, dict):
        raise KeyError("no wave '%s'" % sid)
    return Stage(spec, sid, data, rate, exact)


# --------------------------------------------------------------------------- #
# Who flies the platform when the player does not
# --------------------------------------------------------------------------- #
class Pilot:
    """A platform's pilot, as its profile says: where it aims, what it steps away from, how hot it lets
    its gun run. ``intent()`` is what it asks of the platform this tick: ``(-1 / 0 / 1, fire)``. It looks
    at the stage alone (no chance), and only every ``think`` ticks."""

    def __init__(self, stage, profile):
        self.st, self.p = stage, dict(PROFILE, **(profile or {}))
        self.dir = 1
        self.last = (0, False)

    def _threat(self, cx=None):
        """What is coming down on the platform (or on where it would be, ``cx``): ``(x, y, how wide)`` or None."""
        st, pl, prof = self.st, self.st.plat, self.p
        sight = int(float(prof.get("dodge") or 0) * FP)
        if sight <= 0:
            return None
        cx = pl.cx if cx is None else cx
        worst = None
        for s in st.shots:
            if s.owner != "invader" or s.y > pl.y + HALF or pl.y - s.y > sight:
                continue
            wide = (s.blast + FP // 4) if s.blast else FP * 5 // 8
            if abs(s.x - cx) < wide and (worst is None or s.y > worst[1]):
                worst = (s.x, s.y, wide)
        if prof.get("rogues"):
            for u in st.rogues():
                if pl.y - u.y <= FP * 3 // 2 and abs(u.cx - cx) < FP and (worst is None or u.y > worst[1]):
                    worst = (u.cx, u.y, FP)
        return worst

    def _way_out(self, tx):
        """Which way to step from what comes down at ``tx``: away from it, unless that way is worse."""
        st, pl = self.st, self.st.plat
        away = sign(pl.cx - tx) or (1 if pl.cx < st.W * FP // 2 else -1)
        for d in (away, -away):
            there = pl.cx + d * FP
            if HALF <= there <= st.W * FP - HALF and self._threat(there) is None:
                return d
        return away

    def _target(self):
        st, pl, prof = self.st, self.st.plat, self.p
        seen = list(st.exposed().values())
        if prof.get("rogues"):
            seen += st.rogues()
        reach = prof.get("reach")
        if reach is not None and prof.get("home") is not None:
            home = int(float(prof["home"]) * (st.W - 1) * FP) + HALF
            near = [u for u in seen if abs(u.cx - home) <= float(reach) * FP]
            seen = near or [u for u in seen if u.y >= (st.H - 3) * FP - HALF]     # what is nearly down it goes out for
            if not seen:
                return home
        if not seen:
            return None
        aim = prof.get("aim")
        if aim == "value":
            u = max(seen, key=lambda u: (int(u.spec.get("cost", 1)), -abs(u.cx - pl.cx), -u.n))
        elif aim == "low":
            u = max(seen, key=lambda u: (u.y + (FP * 4 if u.rogue else 0), -abs(u.cx - pl.cx), -u.n))
        else:
            u = min(seen, key=lambda u: (abs(u.cx - pl.cx), u.n))
        return u.cx

    def intent(self):
        st, pl, prof = self.st, self.st.plat, self.p
        if st.tick % max(1, int(prof.get("think", 1))):
            return self.last
        over = [u for u in st.units if u.alive and abs(u.cx - pl.cx) < FP * 3 // 8 and u.y < pl.y
                and (prof.get("rogues") or not u.rogue)]
        heat_ok = pl.heat + st.pv["heat"] <= st.pv["limit"] * float(prof.get("calm", 80)) / 100.0
        fire = bool(over) and heat_ok and not pl.locked
        move = 0
        if prof.get("aim") == "sweep":
            formed = st.formed() + st.rogues()
            lo = min([u.x for u in formed] or [0])
            hi = max([u.x for u in formed] or [(st.W - 1) * FP])
            if pl.x >= min(hi, (st.W - 1) * FP):
                self.dir = -1
            elif pl.x <= max(lo, 0):
                self.dir = 1
            move = self.dir
        else:
            tx = self._target()
            if tx is not None and abs(tx - pl.cx) > FP // 6:
                move = sign(tx - pl.cx)
        threat = self._threat()
        if threat is not None:                           # out from under it
            move = self._way_out(threat[0])
            if (move < 0 and pl.x <= 0) or (move > 0 and pl.x >= (st.W - 1) * FP):
                move = -move
        elif move and self._threat(pl.cx + move * FP * 3 // 4) is not None:
            move = 0                                     # not into it either: it waits
        self.last = (move, fire)
        return self.last


def autoplay(stage, profile="ace", data=None, ticks=20 * 240):
    """Fly a ``hold`` wave by a pilot (the demo, the tests): the stage, played to its end or ``ticks``."""
    pilot = Pilot(stage, profile_of(data, profile))
    stage.paused = None
    n = 0
    while not stage.result and n < ticks:
        move, fire = pilot.intent()
        stage.events = []
        stage.tick += 1
        stage.ticks += 1
        stage._platform(move, 0, fire, smooth=True)
        stage._formation()
        stage._rogues()
        stage._shots()
        stage._pickups()
        stage._blasts()
        stage._goal()
        n += 1
    return stage


# --------------------------------------------------------------------------- #
# Pictures
# --------------------------------------------------------------------------- #
def _versions(sprite, tint=None, base=None):
    """A sprite's drawings, largest first: ``[(w, h, [frame, ...])]``, a frame rows of ``(r, g, b)`` or None."""
    from . import pixels as px
    out = []
    if not isinstance(sprite, dict) or not sprite.get("pixels"):
        return out
    palette = sprite.get("palette") or {}
    if base is not None:
        palette = dict({"x": "#%02x%02x%02x" % base}, **palette)

    def images(d):
        frames = [d["pixels"]] + [f for f in (d.get("frames") or []) if isinstance(f, list)]
        got = []
        for f in frames:
            img = px.image(f, d.get("palette") or palette, tint)
            got.append([[colour(v) if v else None for v in row] for row in img])
        return got

    for d in [sprite] + [l for l in (sprite.get("lod") or []) if isinstance(l, dict) and l.get("pixels")]:
        frames = images(d)
        if frames and frames[0]:
            out.append((max(len(r) for r in frames[0]), len(frames[0]), frames))
    least = min((v[0] * v[1] for v in out), default=0)
    if least > 6:                                        # and smaller ones of the same, made here, for small windows
        from . import sprite as sp
        for factor in (2, 3, 4):
            small = {"pixels": sp.shrink(sprite["pixels"], factor, sprite.get("keep", "")),
                     "frames": [sp.shrink(f, factor, sprite.get("keep", "")) for f in (sprite.get("frames") or [])
                                if isinstance(f, list)]}
            frames = images(small)
            if frames and frames[0] and len(frames[0][0]) * len(frames[0]) < least:
                least = len(frames[0][0]) * len(frames[0])
                out.append((len(frames[0][0]), len(frames[0]), frames))
    out.sort(key=lambda v: -(v[0] * v[1]))
    return out


class View:
    """The picture of a stage: pixels (two a cell, in half blocks), or a character a slot."""

    def __init__(self, stage, data=None):
        self.st = stage
        self.sprites = (getattr(data, "sprites", None) or {}) if data is not None else {}
        self.cache = {}

    def versions(self, name, builtin, base, tint=None):
        key = (name, builtin, base, tint)
        v = self.cache.get(key)
        if v is None:
            v = _versions(self.sprites.get(name), tint) if name in self.sprites else []
            if not v:
                v = _versions(BUILTIN[builtin], tint, base)
            self.cache[key] = v
        return v

    def fit(self, versions, mw, mh):
        for v in versions:
            if v[0] <= mw and v[1] <= mh:
                return v
        return None

    def layout(self, cols, ph):
        """How big a slot is drawn and where the field starts: ``(sx, sy, x0, y0)`` in pixels."""
        st = self.st
        sx, sy = max(1, cols // st.W), max(1, ph // st.H)
        sx = min(sx, sy * 2 + 1)
        sy = min(sy, sx)
        return sx, sy, max(0, (cols - sx * st.W) // 2), max(0, (ph - sy * st.H) // 2)

    def _stamp(self, buf, cols, ph, versions, frame, px_, py_, sx, sy, fallback):
        """A picture in the slot whose top left pixel is ``px_, py_`` (the largest drawing that fits it)."""
        v = self.fit(versions, sx - (1 if sx > 3 else 0), sy - (1 if sy > 4 else 0))
        if v is None:
            for oy in range(max(1, sy - 1)):
                for ox in range(max(1, sx - 1)):
                    if 0 <= px_ + ox < cols and 0 <= py_ + oy < ph:
                        buf[py_ + oy][px_ + ox] = fallback
            return
        w, h, frames = v
        img = frames[frame % len(frames)]
        x0, y0 = px_ + (sx - w) // 2, py_ + (sy - h) // 2
        for oy, row in enumerate(img):
            y = y0 + oy
            if 0 <= y < ph:
                line = buf[y]
                for ox, c in enumerate(row):
                    if c is not None and 0 <= x0 + ox < cols:
                        line[x0 + ox] = c

    def pixels(self, cols, rows, phase=0):
        """Rows of cells ``(None, top, bottom)``: two pixels a cell."""
        st, C = self.st, self.st.colors
        ph = rows * 2
        sx, sy, x0, y0 = self.layout(cols, ph)
        sky = C["sky"]
        buf = [[sky] * cols for _ in range(ph)]
        for i in range(cols * ph // 90):                 # a few stars, the same every time
            n = (i * 2654435761 + 12345) & 0xffffffff
            buf[(n >> 8) % ph][n % cols] = C["star"]
        fw, fh = sx * st.W, sy * st.H

        def at(x, y):
            return x0 + x * sx // FP, y0 + y * sy // FP

        gy = min(ph - 1, y0 + fh)
        for x in range(max(0, x0), min(cols, x0 + fw)):
            if gy < ph:
                buf[gy][x] = C["ground"]
            ly = y0 + (st.H - 1) * sy - 1
            if 0 <= ly < ph and x % 3 == 0:
                buf[ly][x] = C["line"]
        if st.phase == "draft":
            self._draft(buf, cols, ph, sx, sy, x0, y0)
        else:
            lead = st.leader()
            for u in st.units:
                if not u.alive:
                    continue
                base = colour(u.spec.get("color"), (232, 232, 224))
                vs = self.versions(u.spec.get("sprite"), "invader", base, "flash" if u.flash else ("hurt" if u.open else None))
                px_, py_ = at(u.x, u.y)
                self._stamp(buf, cols, ph, vs, (st.tick // 4) if u.rogue else st.beats, px_, py_, sx, sy, base)
                if u is lead:
                    y = py_ + sy - 1 if sy > 2 else py_ + sy
                    for x in range(px_, px_ + max(1, sx - 1)):
                        if 0 <= y < ph and 0 <= x < cols and (x + phase) % 2 == 0:
                            buf[y][x] = C["lead"]
        p = st.plat
        if not (p.invuln and st.tick % 4 < 2) and not (st.result and st.why == "platform"):
            base = colour(st.pspec.get("color"), C["platform"])
            if p.locked:
                base = C["hot"]
            vs = self.versions(st.pspec.get("sprite"), "platform", base)
            px_, py_ = at(p.x, p.y)
            self._stamp(buf, cols, ph, vs, 0, px_, py_, sx, sy, base)
        for s in st.shots:
            x, y = at(s.x, s.y)
            c = C["shot"] if s.owner == "platform" else (C["bomb"] if s.blast else C["enemy_shot"])
            for oy in range(2 if sy > 2 else 1):
                for ox in range(2 if (s.blast and sx > 3) else 1):
                    if 0 <= x + ox < cols and 0 <= y - oy < ph:
                        buf[y - oy][x + ox] = c
        for x_, y_, mod in st.pickups:
            x, y = at(x_, y_)
            c = colour(st.mod_specs[mod].get("color"), C["cursor"])
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (2, 0)) if sx > 3 else ((0, 0), (1, 0)):
                if 0 <= x + ox < cols and 0 <= y + oy < ph:
                    buf[y + oy][x + ox] = c
        for bx, by, age, radius in st.blasts:
            x, y = at(bx, by)
            rx = max(1, radius * sx // FP * (age + 1) // 6)
            ry = max(1, radius * sy // FP * (age + 1) // 6)
            c = C["flash"] if age < 2 else C["blast"]
            for ox in range(-rx, rx + 1):
                for oy in (-ry, ry):
                    if 0 <= x + ox < cols and 0 <= y + oy < ph and (ox + age) % 2 == 0:
                        buf[y + oy][x + ox] = c
            for oy in range(-ry, ry + 1):
                for ox in (-rx, rx):
                    if 0 <= x + ox < cols and 0 <= y + oy < ph and (oy + age) % 2 == 0:
                        buf[y + oy][x + ox] = c
        return [[(None, buf[2 * r][x], buf[2 * r + 1][x]) for x in range(cols)] for r in range(rows)]

    def draft_origin(self):
        st = self.st
        return (st.W - st.grid[0]) // 2, 0

    def _draft(self, buf, cols, ph, sx, sy, x0, y0):
        st, C = self.st, self.st.colors
        gc, gr = self.draft_origin()
        top = y0 + int(float(st.rules["top"]) * sy)
        for (c, r), kind in st.draft.items():
            spec = st.kinds[kind]
            base = colour(spec.get("color"), (232, 232, 224))
            vs = self.versions(spec.get("sprite"), "invader", base)
            self._stamp(buf, cols, ph, vs, 0, x0 + (gc + c) * sx, top + (gr + r) * sy, sx, sy, base)
        for r in range(st.grid[1]):
            for c in range(st.grid[0]):
                x, y = x0 + (gc + c) * sx, top + (gr + r) * sy
                if (c, r) not in st.draft and 0 <= y + sy // 2 < ph and 0 <= x + sx // 2 < cols:
                    buf[y + sy // 2][x + sx // 2] = C["grid"] if [c, r] != st.cursor else C["cursor"]
        c, r = st.cursor
        x, y = x0 + (gc + c) * sx - (1 if sx > 3 else 0), top + (gr + r) * sy - (1 if sy > 4 else 0)
        w, h = sx, sy
        for ox, oy in ((0, 0), (1, 0), (0, 1), (w - 1, 0), (w - 2, 0), (w - 1, 1), (0, h - 1), (1, h - 1), (0, h - 2),
                       (w - 1, h - 1), (w - 2, h - 1), (w - 1, h - 2)):
            if 0 <= x + ox < cols and 0 <= y + oy < ph and w > 2:
                buf[y + oy][x + ox] = C["cursor"]

    def slot_cells(self, cols, rows):
        """Where the draft's slots (or the formation's columns) are on the screen, in cells of the picture:
        ``[(x0, y0, x1, y1, key)]`` for taps."""
        st = self.st
        sx, sy, x0, y0 = self.layout(cols, rows * 2)
        out = []
        if st.phase == "draft":
            gc, gr = self.draft_origin()
            top = y0 + int(float(st.rules["top"]) * sy)
            for r in range(st.grid[1]):
                for c in range(st.grid[0]):
                    x, y = x0 + (gc + c) * sx, top + (gr + r) * sy
                    out.append((x, y // 2, x + sx, max(y // 2 + 1, (y + sy + 1) // 2), "slot:%d:%d" % (c, r)))
        elif st.side == "send":
            for c, u in st.exposed().items():
                x = x0 + u.x * sx // FP
                out.append((x, 0, x + sx, rows, "col:%d" % c))
        else:
            third = max(1, cols // 3)
            out += [(0, 0, third, rows, "left"), (cols - third, 0, cols, rows, "right"), (third, 0, cols - third, rows, "space")]
        return out

    def glyphs(self, cols, rows, color=True, unicode=True):
        """Rows of cells ``(char, fg, bg)``: a character a slot (as wide as the window allows)."""
        st, C = self.st, self.st.colors
        cw = max(1, min(4, cols // st.W))
        x0 = max(0, (cols - cw * st.W) // 2)
        sky = C["sky"] if color else None
        out = [[(" ", None, sky)] * cols for _ in range(rows)]
        scale = max(1, min(2, rows // st.H))

        def put(x, y, ch, fg):
            cx, cy = x0 + x * cw // FP + (cw - 1) // 2, y * scale // FP
            if 0 <= cx < cols and 0 <= cy < rows:
                out[cy][cx] = (ch, fg if color else None, sky)

        gy = min(rows - 1, st.H * scale)
        for x in range(x0, min(cols, x0 + cw * st.W)):
            if gy < rows:
                out[gy][x] = ("─" if unicode else "-", C["ground"] if color else None, sky)
        if st.phase == "draft":
            gc, _ = self.draft_origin()
            for r in range(st.grid[1]):
                for c in range(st.grid[0]):
                    kind = st.draft.get((c, r))
                    ch = st.kinds[kind]["char"] if kind else ("·" if unicode else ".")
                    fg = colour(st.kinds[kind].get("color")) if kind else C["grid"]
                    if [c, r] == st.cursor:
                        ch, fg = (ch.upper() if kind else "_"), C["cursor"]
                    put((gc + c) * FP, (r + 1) * FP, ch, fg)
        else:
            lead = st.leader()
            for u in st.units:
                if u.alive:
                    ch = u.spec["char"]
                    put(u.x, u.y, ch.upper() if (u is lead or u.rogue) else ch,
                        C["lead"] if u is lead else colour(u.spec.get("color")))
        for s in st.shots:
            put(s.x - HALF, s.y, ("|" if s.owner == "platform" else "o" if s.blast else ":"),
                C["shot"] if s.owner == "platform" else C["enemy_shot"])
        for x_, y_, mod in st.pickups:
            put(x_ - HALF, y_, st.mod_specs[mod].get("char", "?"), colour(st.mod_specs[mod].get("color")))
        p = st.plat
        if not (p.invuln and st.tick % 4 < 2):
            put(p.x, p.y, "A", C["hot"] if p.locked else C["platform"])
        return out

    # ---- words -------------------------------------------------------------- #
    def _heat(self, unicode, n=8):
        st, p = self.st, self.st.plat
        full = clamp(p.heat * n // max(1, st.pv["limit"]), 0, n)
        on, off = ("█", "░") if unicode else ("#", "-")
        return on * full + off * (n - full)

    def hud(self, unicode=True, width=80):
        """The line above the picture: ``[(text, role)]``."""
        st, p = self.st, self.st.plat
        heart = "♥" if unicode else "*"
        short = width < 60
        parts = [] if short else [(st.name + "  ", "title")]
        if st.phase == "draft":
            left = st.budget - st.spent()
            parts += [("REQUISITION %d/%d" % (left, st.budget), "ammo" if left else "dim"),
                      ("  UNITS %d" % len(st.draft), "text"),
                      ("  LAND %d" % st.land_need, "info"), ("  VS %s" % st.profile.get("name", "?").upper(), "alert")]
            return parts
        if st.side == "hold":
            parts += [(heart * max(0, p.lives) if p.lives <= 5 else "%s%d" % (heart, p.lives), "hurt"),
                      ("  HEAT " if not short else " ", "dim"), (self._heat(unicode, 8 if not short else 5),
                                                                "hurt" if p.locked else "ammo")]
            mods = "".join(st.mod_specs.get(v[0], {}).get("char", "?") for _, v in sorted(p.mods.items()))
            if mods:
                parts.append(("  [%s]" % mods, "good"))
            parts += [("  DOWN %d/%d" % (st.landed, st.land_need), "alert" if st.landed else "info"),
                      ("  LEFT %d" % sum(1 for u in st.units if u.alive), "text"),
                      ("  %d" % st.score if short else "  SCORE %d" % st.score, "text")]
        else:
            most = int(st.cmd_spec.get("most", 6))
            on, off = ("●", "○") if unicode else ("#", "-")
            parts += [("CMD ", "dim"), (on * st.command + off * max(0, most - st.command), "prompt"),
                      ("  DOWN %d/%d" % (st.landed, st.land_need), "good" if st.landed else "info"),
                      ("  UNITS %d" % sum(1 for u in st.units if u.alive), "text"),
                      ("  TARGET " if not short else " ", "dim"), (heart * max(0, p.lives), "hurt"),
                      (" " + self._heat(unicode, 6 if not short else 4), "hurt" if p.locked else "ammo")]
        return parts

    def info(self, width=80, unicode=True):
        """Lines under the picture while a draft is made: the roster, and the kind picked."""
        st = self.st
        if st.phase != "draft":
            return []
        left = st.budget - st.spent()
        row = []
        long = sum(len("%d %s %d  " % (i + 1, st.kinds[k]["name"], st.cost(k))) for i, k in enumerate(st.roster))
        for i, k in enumerate(st.roster):
            s = st.kinds[k]
            text = "%d %s %d  " % (i + 1, s["name"] if long <= width else s["name"][:4], st.cost(k))
            row.append((text, "title" if i == st.pick else ("text" if st.cost(k) <= left else "dim")))
        s = st.kinds[st.roster[st.pick]]
        about = s.get("about") or ", ".join(sorted(s["skill"])) or "holds the line"
        return [row, [("%s: %s" % (s["name"], about), "info")]]

    def banner(self):
        """Lines shown over the picture now (the intro, paused, the end), or []."""
        st = self.st
        if st.result in ("won", "lost"):
            s = st.stats()
            if st.side == "hold":
                head = ("WAVE HELD", "good") if st.result == "won" else \
                    (("THEY ARE DOWN" if st.why == "landed" else "PLATFORM LOST"), "hurt")
                return [head, ("Score %d" % s["score"], "text")]
            head = ("TARGET PACIFIED", "good") if st.result == "won" else ("FORMATION SPENT", "hurt")
            return [head, ("Score %d   spent %d of %d" % (s["score"], s["spent"], s["budget"]), "text")]
        if st.paused == "ready":
            intro = st.spec.get("intro") or []
            lines = [(st.name, "title"), ("", "text")]
            lines += [(t, "text") for t in (intro if isinstance(intro, list) else [intro])]
            if st.side == "send" and st.profile.get("hint"):
                lines += [("", "text"), ("RECON: " + st.profile["hint"], "info")]
            return lines + [("", "text"), ("Press any key to start.", "prompt")]
        if st.paused:
            return [("PAUSED", "title"), ("P, Esc or Enter goes on; Q leaves the wave.", "dim")]
        return []


def help_line(stage, unicode=True, menu=False):
    lr = "←→" if unicode else "<>"
    end = "Esc menu" if menu else "P pause"
    if stage.phase == "draft":
        return ("%s%s move  SPACE set  Z take  1-%d kind  R row  C clear  ENTER launch  %s"
                % ("↑↓" if unicode else "^v", lr, len(stage.roster), end))
    if stage.side == "send":
        sig = "  ".join("%s %s(%d)" % (s["key"], s["label"], s["cost"]) for s in stage.signals.values())
        return "%s leader  SPACE fire  %s  %s" % (lr, sig, end)
    return "%s move (tap: a step)  SPACE fire  %s" % (lr, end)


def help_lines(stage):
    """The keys a line each, ``(keys, what they do)``, for the menu's page of them."""
    if stage.side == "send":
        out = [("Arrows", "Draft: move the cursor"), ("Space, Z", "Draft: set down, take back"),
               ("1-9, Tab", "Draft: the kind"), ("R, C", "Draft: fill the row, clear"), ("Enter", "Launch"),
               ("Lt / Rt", "Choose the leader"), ("Space", "The leader fires")]
        return out + [(s["key"], "%s: %s (%d command)" % (s["label"], s["about"], s["cost"]))
                      for s in stage.signals.values()]
    return [("Lt / Rt", "Move: a tap is a step, held it slides"), ("Space", "Fire (held: keeps firing)")]


# --------------------------------------------------------------------------- #
# Playing it
# --------------------------------------------------------------------------- #
class Runner:
    """A wave on the terminal for :class:`engine.realtime.Loop`: steps it, plays its sounds, draws it."""

    def __init__(self, stage, screen=None, audio=None, data=None):
        self.stage, self.screen, self.audio = stage, screen, audio
        self.view = View(stage, data)
        self.frames = 0

    @property
    def over(self):
        return self.stage.over

    def pause_key(self, name):
        st = self.stage
        return self.__dict__.get("menu_on", False) and name in PAUSE and not st.paused and not st.result

    def backdrop(self):
        scr = self.screen
        W, H = scr.size()
        return self.rows(W, H, scr.paint.depth, scr.unicode and scr.glyphs.get("half") == "▀")

    def step(self, c):
        st = self.stage
        st.step(c)
        if self.audio is not None:
            played = set()
            for name in st.events:
                if name in played or len(played) >= 2:
                    continue
                played.add(name)
                own, fallback = st.sound_names.get(name, (name, None))
                try:
                    self.audio.sfx(own, fallback) if fallback else self.audio.sfx(own)
                except Exception:
                    pass

    def rows(self, W, H, depth=3, unicode=True):
        """The screen's rows: the line above, the picture, with any banner over it; a draft's lines under."""
        from .frame import Painter
        st = self.stage
        paint = self.screen.paint if self.screen is not None else Painter(depth)
        info = self.view.info(W, unicode)
        vh = max(3, H - 3 - len(info))
        if unicode and depth:
            pic = self.view.pixels(W, vh, st.tick // 3)
        else:
            pic = self.view.glyphs(W, vh, color=bool(depth), unicode=unicode)
        rows = [paint.text(self.view.hud(unicode, W), W)] + pic
        lines = self.view.banner()
        if lines:
            wrapped = []
            for text, role in lines:
                while len(text) > W - 2:
                    cut = text.rfind(" ", 0, W - 2)
                    cut = cut if cut > 0 else W - 2
                    wrapped.append((text[:cut], role))
                    text = text[cut:].strip()
                wrapped.append((text, role))
            top = 1 + max(0, (vh - len(wrapped)) // 2)
            for i, (text, role) in enumerate(wrapped):
                if top + i < len(rows):
                    pad = max(0, (W - len(text)) // 2)
                    rows[top + i] = paint.text([(" " * pad + text + " " * max(0, W - pad - len(text)), role)], W)
        pointer = self.__dict__.get("pointer")
        if pointer is not None:
            if st.paused or st.result:
                pointer.hits = [(0, 0, W, H, "enter")]
            else:
                hits = [(x0, y0 + 1, x1, y1 + 1, k) for x0, y0, x1, y1, k in self.view.slot_cells(W, vh)]
                x = 0
                if info:                                 # the roster's names choose a kind; the last line launches
                    for i, (text, _role) in enumerate(info[0]):
                        hits.append((x, 1 + vh, x + len(text), 2 + vh, "pick:%d" % i))
                        x += len(text)
                    hits.append((0, 2 + vh, W, H, "enter"))
                elif st.side == "send":                  # the footer names the orders
                    line, at = help_line(st, unicode, self.__dict__.get("menu_on", False)), 0
                    for name, s in st.signals.items():
                        word = "%s %s(%d)" % (s["key"], s["label"], s["cost"])
                        at = line.find(word)
                        if at >= 0:
                            hits.append((at, 1 + vh, at + len(word), H, "sig:" + name))
                pointer.hits = hits
        return rows + [paint.text(line, W) for line in info]

    def status(self):
        st = self.stage
        text, role, until = st.note
        return text if text and st.tick < until else ""

    def draw(self):
        if self.screen is None:
            return
        self.frames += 1
        scr = self.screen
        W, H = scr.size()
        unicode = scr.unicode and scr.glyphs.get("half") == "▀"
        rows = self.rows(W, H, scr.paint.depth, unicode)
        scr.frame(rows, status=self.status(),
                  footer=scr.paint.text([(help_line(self.stage, unicode, self.__dict__.get("menu_on", False)), "dim")], W))


def play_frame(stage, term, audio=None, keys=None, clock=None, game=None, data=None, touch=None):
    """Play a wave on the terminal's own screen until it is over. The Recorder (its journal) is returned.
    ``game``: the game round it - Esc and P then open its menu over the picture, time standing.
    ``touch``: taps on the picture are keys (None: wherever mouse reports can be told from keys)."""
    import os
    from . import menu as menus
    from .frame import Screen
    from .keys import KeyReader
    from .realtime import Loop, Pointer
    screen = Screen(term, None, {}, term.animate)
    runner = Runner(stage, screen, audio, data if data is not None else getattr(game, "data", None))
    keys = keys or KeyReader()
    if touch is None:
        touch = os.name != "nt"
    if touch:
        runner.pointer = Pointer()
    mouse = menus.MOUSE_ON if touch else ""
    opened = None
    if game is not None:
        runner.menu_on = True

        def opened(loop):
            if menus.paused(game, screen, loop.keys, runner.backdrop, title=stage.name,
                            help_lines=help_lines(stage), leave="Leave the wave",
                            sure="Leave the wave? It ends as it stands.", after=mouse) == "quit":
                stage.result = stage.over = stage.result or "quit"
    loop = Loop(runner, keys, stage.rate, clock=clock, menu=opened)
    start = keys.start

    def started(events=True):                            # how the keys are read is known once they are
        start(events=events)
        if stage.tick == 0:
            stage.exact = getattr(keys, "mode", None) in ("kitty", "console")
            stage.hold_after = 3 if stage.exact else max(3, int(round(0.55 * stage.rate)))
    keys.start = started
    screen.start()
    out = getattr(term, "out", None)
    try:
        if mouse and out is not None:
            out.write(mouse)
            out.flush()
        loop.run()
    except KeyboardInterrupt:
        stage.result = stage.over = stage.result or "quit"
    finally:
        keys.start = start
        if mouse and out is not None:
            out.write(menus.MOUSE_OFF)
            out.flush()
        screen.stop()
    return loop.recorder


WORDS = {"left": "left", "l": "left", "right": "right", "r": "right", "up": "up", "u": "up", "down": "down",
         "d": "down", "fire": "space", "f": "space", "set": "space", "take": "z", "next": "tab", "launch": "enter",
         "shift": "1", "drop": "2", "volley": "3", "break": "4", "wait": None, "w": None}
TEXT_HELP = ("Moves, a comma between them: keys for a number of ticks (%d a second), e.g. 'right 6, fire, wait 10'. "
             "Words: left right up down fire wait; in a draft: set take next launch; leading a formation: "
             "shift drop volley break. 'quit' leaves the wave. An empty line waits half a second.")


def parse_moves(line, default=4):
    """A typed line as ``[(keys, ticks), ...]``; ``None`` for quit; raises ValueError on a word not known."""
    line = line.strip().lower()
    if line in ("q", "quit", "exit"):
        return None
    if not line:
        return [((), 10)]
    out = []
    for part in line.replace(";", ",").split(","):
        words = part.split()
        if not words:
            continue
        keys, n = [], default
        for w in words:
            if w.isdigit():
                n = max(1, min(400, int(w)))
            elif w in WORDS:
                if WORDS[w]:
                    keys.append(WORDS[w])
            else:
                raise ValueError(w)
        out.append((tuple(keys), n))
    return out


def text_picture(stage, cols=44, rows=None, data=None):
    view = View(stage, data)
    rows = rows or stage.H + 1
    lines = ["".join(ch for ch, _, _ in r).rstrip() for r in view.glyphs(cols, rows, color=False, unicode=False)]
    hud = "".join(t for t, _ in view.hud(unicode=False))
    return [hud] + lines + ["".join(t for t, _ in line) for line in view.info(cols, False)]


def play_text(stage, write, read):
    """A wave a typed line at a time (no screen of its own: piped input, a screen reader): each line is
    moves, each move keys for some ticks (pressed on the first of them); the picture after each line."""
    stage.paused = None
    intro = stage.spec.get("intro") or []
    write(stage.name)
    for t in (intro if isinstance(intro, list) else [intro]):
        write(t)
    write(TEXT_HELP % stage.rate)
    held = frozenset()
    tick = 0
    while not stage.result:
        for line in text_picture(stage):
            write(line)
        text, role, until = stage.note
        if text and stage.tick < until:
            write(text)
        line = read("> ")
        if line is None:
            stage.result = stage.over = "quit"
            break
        if line.strip().lower() in ("help", "?"):
            write(TEXT_HELP % stage.rate)
            continue
        try:
            moves = parse_moves(line)
        except ValueError as e:
            write("Not a move: %s. %s" % (e, "Type help for the words."))
            continue
        if moves is None:
            stage.result = stage.over = "quit"
            break
        for keys, n in moves:
            now = frozenset(keys)
            for i in range(n):
                pressed = sorted(now) if i == 0 else ()
                released = sorted(held - now) if i == 0 else ()
                stage.step(Controls(tick, now, pressed, released))
                held = now
                tick += 1
                if stage.result:
                    break
            if stage.result:
                break
    if stage.result in ("won", "lost"):
        for line in text_picture(stage):
            write(line)
        for text, _role in View(stage).banner():
            write(text)
    stage.over = stage.result
    return stage.result


def play_scene(game, scene):
    """Play the wave of a CLIo scene, then go on with the story: the scene's (or the wave's) effects for a
    win or a loss; a loss with none ends the game."""
    from . import conditions
    w, term, settings = game.world, game.term, game.settings
    sid = scene.get("wave")
    spec = game.data.waves.get(sid) or {}
    stage = make(game.data, sid)
    size_ok = True
    try:
        cols, rows = term.size()
        size_ok = cols >= 24 and rows >= 12
    except Exception:
        pass
    if spec.get("music"):
        try:
            game.audio.music(spec["music"])
        except Exception:
            pass
    frame = term.is_tty and term.ansi and size_ok and term.inp is None and not settings.get("lines") \
        and not settings.get("scroll_levels")
    if frame:
        play_frame(stage, term, game.audio, game=game, touch=settings.get("touch"))
    else:
        def read(prompt):
            try:
                return term.read(prompt)
            except Exception as e:
                if e.__class__.__name__ == "QuitGame":
                    return None
                raise
        play_text(stage, term.line, read)
    outcome = stage.result
    w.vars.setdefault("waves", {})[sid] = stage.stats()
    best = w.vars.setdefault("wave_best", {})
    if outcome == "won":
        w.flags["%s_won" % sid] = True
        best[sid] = max(best.get(sid, 0), stage.score)
        effects = scene.get("on_wave_won") or spec.get("on_won")
        if effects:
            conditions.run(effects, game)
        else:
            game.say("Wave won. Score %d." % stage.score, "success")
    elif outcome == "lost":
        effects = scene.get("on_wave_lost") or spec.get("on_lost")
        if effects:
            conditions.run(effects, game)
        else:
            game.end_game("lose", spec.get("death_text") or "outro_lose")
    else:
        effects = scene.get("on_wave_quit")
        if effects:
            conditions.run(effects, game)
        else:
            game.over = "quit"
    if not game.over:
        game.resume_music()
    return outcome


# --------------------------------------------------------------------------- #
# Checking
# --------------------------------------------------------------------------- #
def problems(data):
    """What is wrong with a game's invaders and waves (for --check)."""
    out = []
    waves = getattr(data, "waves", None) or {}
    raw = getattr(data, "invaders", None) or {}
    sprites = getattr(data, "sprites", None) or {}
    cfg = settings_of(data)
    chars = {}
    for k, v in raw.items():
        where = "invader '%s'" % k
        if not isinstance(v, dict):
            out.append("%s should be an object" % where)
            continue
        ch = v.get("char") if isinstance(v.get("char"), str) and len(v["char"]) == 1 else k[:1]
        if ch in (".", " "):
            out.append("%s: its char is the one for an empty slot" % where)
        elif ch in chars:
            out.append("%s: its char '%s' is also that of '%s' (give one a char of its own)" % (where, ch, chars[ch]))
        chars.setdefault(ch, k)
        if v.get("sprite") and v["sprite"] not in sprites:
            out.append("%s: unknown sprite '%s'" % (where, v["sprite"]))
        for key, lo in (("hp", 1), ("cost", 0), ("score", 0), ("fire", 0), ("shot", 0.5), ("damage", 0)):
            if v.get(key) is not None and not _num(v[key], lo):
                out.append("%s: %s should be a number, at least %s" % (where, key, lo))
        if v.get("drops") and v["drops"] not in mods_of(data):
            out.append("%s: drops '%s', which is not a mod (%s)" % (where, v["drops"], ", ".join(sorted(mods_of(data)))))
        if v.get("skills") is not None and not isinstance(v["skills"], list):
            out.append("%s: skills should be a list" % where)
        for s in v.get("skills") or []:
            name = s.get("skill") if isinstance(s, dict) else s
            if name not in SKILLS:
                out.append("%s: skill '%s' is not one of %s" % (where, name, ", ".join(SKILLS)))
            elif isinstance(s, dict):
                if name == "split" and s.get("into") not in raw:
                    out.append("%s: split into '%s', which is not an invader" % (where, s.get("into")))
                for key in ("power", "every", "count"):
                    if s.get(key) is not None and not _num(s[key], 0):
                        out.append("%s: skill %s: %s should be a number" % (where, name, key))
    for k, v in (cfg.get("mods") or {}).items():
        if not isinstance(v, dict):
            out.append("invaders mod '%s' should be an object" % k)
        elif v.get("slot") is not None and v["slot"] not in SLOTS:
            out.append("invaders mod '%s': slot should be one of %s" % (k, ", ".join(SLOTS)))
    for k, v in (cfg.get("profiles") or {}).items():
        if not isinstance(v, dict):
            out.append("invaders profile '%s' should be an object" % k)
        elif v.get("aim") is not None and v["aim"] not in AIMS:
            out.append("invaders profile '%s': aim should be one of %s" % (k, ", ".join(AIMS)))
    profiles = set(PROFILES) | set(cfg.get("profiles") or {})
    for sid, spec in waves.items():
        where = "wave '%s'" % sid
        if not isinstance(spec, dict):
            out.append("%s should be an object" % where)
            continue
        if spec.get("side") is not None and spec["side"] not in SIDES:
            out.append("%s: side should be hold or send" % where)
        side = spec.get("side", "hold")
        kinds = kinds_of(data, spec)
        legend = legend_of(kinds)
        field = spec.get("field")
        if field is not None and not (isinstance(field, list) and len(field) == 2 and _num(field[0], 4, 40)
                                      and _num(field[1], 5, 30)):
            out.append("%s: field should be [slots across (4 to 40), slots down (5 to 30)]" % where)
            field = None
        fw, fh = (int(field[0]), int(field[1])) if field else (11, 10)
        rows = formation_rows(spec)
        unknown = sorted({ch for r in rows for ch in r if ch not in legend and ch not in ". "})
        if unknown:
            out.append("%s: the formation has characters no invader has: %s" % (where, " ".join(unknown)))
        if rows and (max(len(r) for r in rows) > fw or len(rows) > fh - 2):
            out.append("%s: the formation (%d by %d) does not fit the field (%d by %d, two rows kept free)"
                       % (where, max(len(r) for r in rows), len(rows), fw, fh))
        if side == "hold" and not any(ch in legend for r in rows for ch in r):
            out.append("%s: a wave to hold needs a formation" % where)
        if side == "send":
            if not _num(spec.get("budget"), 1):
                out.append("%s: a wave to send needs a budget" % where)
            grid = spec.get("grid")
            if grid is not None and not (isinstance(grid, list) and len(grid) == 2 and _num(grid[0], 1, fw)
                                         and _num(grid[1], 1, fh - 2)):
                out.append("%s: grid should be [columns, rows], inside the field" % where)
            for k in spec.get("roster") or []:
                if k not in kinds:
                    out.append("%s: roster names '%s', which is not an invader" % (where, k))
            roster = [k for k in (spec.get("roster") or kinds) if k in kinds]
            if _num(spec.get("budget"), 1) and roster and min(int(kinds[k].get("cost", 1)) for k in roster) > spec["budget"]:
                out.append("%s: the budget buys nobody of its roster" % where)
        prof = spec.get("profile")
        if prof is not None and not isinstance(prof, dict) and prof not in profiles:
            out.append("%s: unknown profile '%s' (%s)" % (where, prof, ", ".join(sorted(profiles))))
        if spec.get("land") is not None and not _num(spec["land"], 1):
            out.append("%s: land should be a number, at least 1" % where)
        plat = spec.get("platform")
        if plat is not None and not isinstance(plat, dict):
            out.append("%s: platform should be an object" % where)
        elif plat:
            if plat.get("kind") is not None and plat["kind"] not in PLATFORMS:
                out.append("%s: the platform's kind should be one of %s" % (where, ", ".join(PLATFORMS)))
            if plat.get("sprite") and plat["sprite"] not in sprites:
                out.append("%s: the platform's sprite '%s' is unknown" % (where, plat["sprite"]))
            for key in PLATFORM:
                if key in ("kind", "sprite", "color", "stops"):
                    continue
                if plat.get(key) is not None and not _num(plat[key], 0):
                    out.append("%s: the platform's %s should be a number" % (where, key))
        for k, v in (spec.get("rules") or {}).items():
            if k not in RULES:
                out.append("%s: rules '%s' is not one of %s" % (where, k, ", ".join(RULES)))
    for sid, sc in (getattr(data, "scenes", None) or {}).items():
        if sc.get("wave") and sc["wave"] not in waves:
            out.append("scene '%s': unknown wave '%s'" % (sid, sc["wave"]))
    return out
