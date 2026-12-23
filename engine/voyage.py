# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dan Sandner
"""A voyage: what comes before the planet. One incomer sets out, more join it on the way, and those that are left
when it gets there have a platform to pacify.

A wave that is sent (``"side": "send"``) may have a ``voyage``: sectors of space that go by under the formation -
rocks, mines, pickets that fire, drones that hunt - flown by hand, forward and back too. The wave itself is the last
stage: its platform, its pilot, its cover. How the formation grows is ``recruit``:

- ``depot``: what is shot down leaves cores; between two sectors they are spent in the draft every wave has;
- ``call``: cores again, but spent on the way: a digit calls one in, at once, where there is room beside the others;
- ``docking``: strays drift by, each of its kind; one that is touched joins on the side it was touched on;
- ``gates``: gates two by two, each with who waits behind it; the formation goes through one of them.

Among the sectors there can be planets too (``{"planet": {...}}``: what is other there than in the wave itself). One
that is pacified is left behind: those that landed come back, a few who lived there join, and the voyage goes on.

The course is the same for all four (the same rocks at the same times), and the same every time: it is made from the
sector's numbers and a seed. Whole numbers and no chance, as in :mod:`engine.invaders`, which steps and draws it."""
from __future__ import annotations

from . import bricks
from .arcade import clamp, colour, sign
from .invaders import DOWN, FIRE, FP, HALF, LEFT, RIGHT, UP, Pilot, Shot, Stage, Unit

RECRUITS = ("depot", "call", "docking", "gates")
VAR = "wave_recruit"                                     # the player's choice, in the world's variables
# ``most``: columns and ranks a formation can have. ``speed``: slots a second, of one alone and of a full formation.
# ``gun``: seconds between two shots of an invader (a bomb takes three times that). ``shot``: how much faster than
# over a planet its shots go. ``forward``: how far up the field it may go, of it all. ``fare``: what one that is
# called in costs over its price at a depot; ``toll``: what a depot takes, in cores, for opening.
VOYAGE = {"recruit": "depot", "start": "g", "most": [8, 3], "speed": [7.0, 4.5], "gun": 0.32, "shot": 2.4,
          "forward": 0.55, "seed": 1, "fare": 0, "toll": 0, "sectors": []}
SECTOR = {"name": None, "say": None, "seconds": 28, "speed": 2.2, "rock": 6, "mine": 0, "picket": 0, "drone": 0,
          "core": 6, "strays": [], "gates": [], "belt": 0, "swarm": 0, "things": {}, "music": None, "melody": None}
# ``belt``: rocks side by side across the whole field, with a gap three slots wide. ``swarm``: five drones in a wedge.
# ``things``: what is other of the things in this sector.
GAP = 3
# What a planet among the sectors has of its own; all else is as in the wave. ``gift``: who joins there.
PLANET = ("name", "say", "gift", "won", "platform", "profile", "cover", "land", "rules", "music", "melody")
# What flies there. ``speed``: how fast it comes, of the sector's. ``pass``: nothing hits it, touching it does no harm.
THINGS = {
    "rock": {"hp": 2, "speed": 1.0, "score": 5, "sprite": "rock", "color": "#8a8478", "worth": 0},
    "mine": {"hp": 1, "speed": 0.8, "score": 10, "sprite": "mine", "color": "#ff7a50", "blast": 1.3, "worth": 0},
    "picket": {"hp": 2, "speed": 0.55, "score": 30, "sprite": "picket", "color": "#40c8ff", "fire": 1.9, "shot": 4.6,
               "sway": 1.4, "worth": 2},
    "drone": {"hp": 1, "speed": 1.45, "score": 20, "sprite": "drone", "color": "#7fd0ff", "seek": 1.6, "worth": 1},
    "core": {"hp": 1, "speed": 0.8, "score": 0, "sprite": "core", "color": "#ffd84a", "pass": True, "worth": 1},
    "stray": {"hp": 1, "speed": 0.65, "score": 0, "sprite": None, "color": "#60e0ff", "pass": True, "worth": 0},
    "gate": {"hp": 1, "speed": 0.8, "score": 0, "sprite": None, "color": "#60e0ff", "pass": True, "worth": 0},
}
HAZARDS = ("rock", "mine", "picket", "drone")
BUILTIN = {
    "rock": {"pixels": ["..xxxx...", ".xxxxxxx.", "xxxxxxxxx", "xxxxxxxx.", ".xxxxxxxx", "..xxxxx.."],
             "lod": [{"pixels": [".xxxx.", "xxxxxx", "xxxxx."]}, {"pixels": ["xx.", "xxx"]}]},
    "mine": {"pixels": ["x...x...x", ".x.xxx.x.", "..xxxxx..", "xxxxxxxxx", "..xxxxx..", ".x.xxx.x."],
             "lod": [{"pixels": ["x.xx.x", ".xxxx.", "x.xx.x"]}, {"pixels": ["x.x", ".x."]}]},
    "picket": {"pixels": ["xxxxxxxxx", ".xxxxxxx.", "..x.x.x..", "....x....", "....x...."],
               "lod": [{"pixels": ["xxxxxx", ".xxxx.", "..xx.."]}, {"pixels": ["xxx", ".x."]}]},
    "drone": {"pixels": ["x.......x", ".xx...xx.", "..xxxxx..", "...xxx...", "....x...."],
              "lod": [{"pixels": ["x....x", ".xxxx.", "..xx.."]}, {"pixels": ["x.x", ".x."]}]},
    "core": {"pixels": ["...x...", "..xxx..", ".xxxxx.", "..xxx..", "...x..."],
             "lod": [{"pixels": [".xx.", "xxxx", ".xx."]}, {"pixels": ["xx", "xx"]}]},
}


def player_recruit(world):
    """How the player chose to recruit (``wave_recruit``), or None: as the voyage says."""
    v = (getattr(world, "vars", None) or {}).get(VAR)
    return v if v in RECRUITS else None


class Thing:
    """Something in space: a rock, a picket, a core, a stray (``what`` its kind), a gate (``what`` who waits there)."""
    __slots__ = ("kind", "spec", "x", "y", "hp", "alive", "timer", "n", "flash", "what", "home")

    def __init__(self, kind, spec, x, y, n=0, what=None):
        self.kind, self.spec, self.x, self.y, self.n, self.what = kind, spec, x, y, n, what
        self.hp, self.alive, self.timer, self.flash, self.home = int(spec["hp"]), True, 0, 0, x

    @property
    def cx(self):
        return self.x + HALF

    def key(self):
        return (self.kind, self.x, self.y, self.hp, self.alive, self.timer, self.what)


def pair_of(g):
    """A pair of gates as it is written: ``"ggg | b"``, or two texts in a list; None: it is neither."""
    pair = g.split("|") if isinstance(g, str) else g
    if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(isinstance(p, str) for p in pair):
        return None
    return pair[0].strip(), pair[1].strip()


def gate_of(g, legend):
    """Who waits at a gate, ``"gg"``, ``"b"``: ``(kind, ...)``."""
    return tuple(legend[ch] for ch in str(g) if ch in legend)


class Voyage(Stage):
    """A stage with space before it. ``phase`` is ``fly`` in a sector, ``draft`` at a depot, ``arrive`` while the
    planet comes near, and then ``play``, a wave like any other."""
    own_phases = ("fly", "arrive", "leave")
    handheld = False                                     # played on a touch screen (play_frame says)

    def __init__(self, spec, sid="wave", data=None, rate=20, exact=False, view=None, recruit=None):
        spec = dict(spec, side="send", lead="direct")
        Stage.__init__(self, spec, sid, data, rate, exact, view)
        v = self.v = dict(VOYAGE, **(spec.get("voyage") or {}))
        self.recruit = recruit if recruit in RECRUITS else v["recruit"] if v["recruit"] in RECRUITS else "depot"
        self.legs = [dict(SECTOR, **s) if "planet" not in s else {"planet": dict(s["planet"] or {})}
                     for s in v["sectors"] if isinstance(s, dict)] or [dict(SECTOR)]
        self.sectors = [s for s in self.legs if "planet" not in s]
        self.leg = 0                                     # where in all that it is; past the last leg is the wave itself
        self.planet = None                               # the planet it is over, or going to: None for the last
        self.pacified = 0
        self.whole_name = self.name
        self.base = {k: dict(s, **((v.get("things") or {}).get(k) or {})) for k, s in THINGS.items()}
        self.specs = self.base
        self.most = (clamp(int(v["most"][0]), 1, self.W), clamp(int(v["most"][1]), 1, self.H - 4))
        self.grid = (self.most[0], self.most[1])
        self.things = []
        self.points = max(0, int(v.get("points", 0)))
        self.got = 0                                     # how many joined on the way
        self.lost_way = 0
        self.scroll = 0                                  # how far it has come, for the stars
        self.rise = 0                                    # how far off the planet still is
        self.ages = {}
        self.course, self.sector, self.at = [], 0, 0
        start = {}
        for r, row in enumerate(v["start"] if isinstance(v["start"], list) else [v["start"]]):
            for c, ch in enumerate(row):
                if ch in self.legend:
                    start[(c, r)] = self.legend[ch]
        self.draft = {}
        self.phase = "fly"
        self.flag = None
        self._muster(start or {(0, 0): self.roster[0]})
        self.leg = -1
        self._onward()

    @property
    def auto(self):
        """Whether the guns fire by themselves on the way: where a terminal cannot tell two keys held at once, and on
        a touch screen (a thumb steers)."""
        return self.handheld or not self.exact

    def mood(self):
        """For the music: ``fly`` on the way (and at a depot), ``planet`` from the time one comes near."""
        return "planet" if self.phase in ("arrive", "play") else "fly"

    def track(self):
        return self._scored(self.mood(), self.sectors[self.sector] if self.mood() == "fly" else self.planet)

    def tracks(self):
        out = []
        for leg in self.legs + [{"planet": None}]:       # (the last planet is the wave itself)
            t = self._scored("planet", leg["planet"]) if "planet" in leg else self._scored("fly", leg)
            if t and t not in out:
                out.append(t)
        return out

    # ---- the sectors -------------------------------------------------------- #
    def _sail(self, i):
        """Into sector ``i``: its course is laid out."""
        s = self.sectors[i]
        self.specs = {k: dict(t, **((s.get("things") or {}).get(k) or {})) for k, t in self.base.items()}
        self.sector, self.at, self.phase = i, 0, "fly"
        self.length = max(self.rate * 4, int(float(s["seconds"]) * self.rate))
        self.speed = max(1, int(round(float(s["speed"]) * FP / self.rate)))
        n = (int(self.v.get("seed", 1)) * 7919 + i * 104729 + 17) & 0x7FFFFFFF
        course = []

        def chance(most):
            nonlocal n
            n = (n * 1103515245 + 12345) & 0x7FFFFFFF
            return (n >> 8) % max(1, most)
        for kind in HAZARDS + ("core",):                 # (always all of them, so that every way to recruit has the same course)
            count = max(0, int(s.get(kind) or 0))
            for j in range(count):
                gap = self.length * 9 // 10 // count
                course.append((j * gap + chance(gap), kind, chance((self.W - 1) * FP), None))
        strays = [self.legend[ch] for ch in str(s.get("strays") or "") if ch in self.legend] \
            if isinstance(s.get("strays"), str) else [k for k in s.get("strays") or [] if k in self.kinds]
        for j, kind in enumerate(strays):
            gap = self.length * 9 // 10 // len(strays)
            course.append((j * gap + chance(gap), "stray", chance((self.W - 1) * FP), kind))
        pairs = [g for g in map(pair_of, s.get("gates") or []) if g]
        for j, (a, b) in enumerate(pairs):
            t = self.length * (j + 1) // (len(pairs) + 1)
            course.append((t, "gate", 0, (0, gate_of(a, self.legend))))
            course.append((t, "gate", 0, (1, gate_of(b, self.legend))))
        slots = self.W
        for j in range(max(0, int(s.get("belt") or 0))):    # (after all the others: a sector without has the course it had)
            t = self.length * (2 * j + 1) // (2 * int(s["belt"])) + chance(self.rate)
            gap = chance(slots - GAP + 1)
            for c in range(slots):
                if not gap <= c < gap + GAP:
                    course.append((t + chance(4), "rock", c * FP, None))
        for j in range(max(0, int(s.get("swarm") or 0))):
            t, x = self.length * (j + 1) // (int(s["swarm"]) + 1), (2 + chance(max(1, slots - 5))) * FP
            for k in (0, -1, 1, -2, 2):
                course.append((t + abs(k) * 5, "drone", clamp(x + k * FP, 0, (slots - 1) * FP), k * FP))
        skip = {"depot": ("stray", "gate"), "call": ("stray", "gate"), "docking": ("core", "gate"),
                "gates": ("core", "stray")}[self.recruit]
        self.course = sorted([e for e in course if e[1] not in skip], key=lambda e: (e[0], e[1], e[2]))
        self.next = 0
        self.tell(str(s.get("say") or s.get("name") or "Sector %d of %d" % (i + 1, len(self.sectors))), "info", 3)

    def _own(self, c):
        """A tick in space."""
        self.ticks += 1
        self._fly(c)
        if self.phase == "arrive":
            self._arrive()
            return
        if self.phase == "leave":
            self._leave()
            return
        self.scroll += self.speed
        self._guns(c)
        if self.recruit == "call":
            for i, kind in enumerate(self.roster[:9]):
                if c.hit(str(i + 1), "call:%d" % i):
                    self.call(kind)
        self.at += 1
        while self.next < len(self.course) and self.course[self.next][0] <= self.at:
            _, kind, x, what = self.course[self.next]
            self.next += 1
            self.things.append(Thing(kind, self.specs[kind], x, self.H * FP, self.next, what))
        self._things()
        self._strays_off()
        self._shots_fly()
        self._touch()
        self._blasts()
        self.things = [t for t in self.things if t.alive]
        self._happen()
        if not any(u.alive for u in self.units):
            self._end("lost", "spent")
        elif not self.formed():                          # only strays of its own are left: they are the formation
            self._gather()
        elif self.at >= self.length and not any(t.kind in HAZARDS or t.kind == "gate" for t in self.things):
            self._through()

    def _through(self):
        """A sector is behind it: on to the next one, by way of a depot if that is where it recruits."""
        self.score += 100
        self.shots, self.things = [], []
        self.events.append("clear")
        self._gather()
        self._shop()

    def _shop(self):
        """By way of a depot, if that is where it recruits and there is something to spend; then on."""
        toll = max(0, int(self.v.get("toll", 0)))
        if self.recruit == "depot" and self.points - toll >= min(self.cost(k) for k in self.roster):
            self.points -= toll
            c0, r0 = min(u.c for u in self.formed()), min(u.r for u in self.formed())
            wide = max(u.c for u in self.formed()) - c0 + 1
            left = (self.grid[0] - wide) // 2
            self.draft = {(u.c - c0 + left, u.r - r0): u.kind for u in self.formed()}
            self.budget = self.spent() + self.points
            self.cursor = [left, 0]
            self.phase = "draft"
            self.tell("The depot opens%s." % (" for %d" % toll if toll else ""), "info", 3)
            return
        self._onward()

    def _onward(self):
        """The next leg: a sector, a planet among them, or the wave itself."""
        self.leg += 1
        if self.leg < len(self.legs) and "planet" not in self.legs[self.leg]:
            self._sail(sum(1 for s in self.legs[:self.leg] if "planet" not in s))
            return
        self.planet = self.legs[self.leg]["planet"] if self.leg < len(self.legs) else None
        self._sight(self.planet)
        self.phase, self.rise, self.at = "arrive", 4 * FP, 0
        said = (self.planet.get("say") or "%s. Somebody is at home." % self.planet.get("name", "A planet")) if self.planet \
            else self.v.get("arrive") or "The planet. Somebody is at home."
        self.tell(str(said), "alert", 3)

    def next_name(self):
        """What comes after this, for the depot to say."""
        if self.leg + 1 >= len(self.legs):
            return "the planet"
        s = self.legs[self.leg + 1]
        if "planet" in s:
            return str(s["planet"].get("name") or "a planet")
        return str(s.get("name") or "sector %d" % (self.sector + 2))

    def _sight(self, planet):
        """What stands on the planet ahead: a platform, its pilot and its cover, new."""
        spec = {k: v for k, v in self.spec.items() if k not in ("voyage", "formation", "intro", "events")}
        for k, v in (planet or {}).items():
            if k in ("platform", "rules"):
                spec[k] = dict(spec.get(k) or {}, **v)
            elif k in ("profile", "cover", "land"):
                spec[k] = v
        st = Stage(spec, self.id, self.data, self.rate, self.exact, None)
        for k in ("pspec", "pv", "rail", "stops", "plat", "profile", "cover", "land_need", "rules", "beat_slow", "beat_fast",
                  "step_x", "drop_y", "advance_y", "gun_gap", "rogue_v", "pickup_v", "max_shots"):
            setattr(self, k, getattr(st, k))
        self.pilot = Pilot(self, self.profile)
        self.command = int(self.cmd_spec.get("start", 2))
        self.landed = self.beats = 0
        self.fire_gap = 0
        self.name = str(planet.get("name") or self.whole_name) if planet else self.whole_name

    def _pacified(self):
        """A planet on the way is behind it: who landed comes back, and it goes on."""
        p = self.planet or {}
        self.pacified += 1
        self.score += 300
        self.shots, self.pickups = [], []
        back = [u.kind for u in self.units if u.landed]
        self.units = [u for u in self.units if u.alive]
        if not self.units:                               # all of them landed, or fell winning it: one gets up again
            u = Unit(self.kinds[back.pop(0) if back else self.roster[0]], 0, 0, 0)
            u.x, u.y = (self.W // 2) * FP, 3 * FP
            u.rogue = True
            self.units = [u]
        self.flag = None if self.flag is None or not self.flag.alive or self.flag.rogue else self.flag
        self._gather()
        for kind in back:
            if self.join(kind):
                self.got -= 1                            # (it had joined before)
        gift = [self.legend[ch] for ch in str(p.get("gift") or "") if ch in self.legend]
        if gift and self.recruit in ("depot", "call"):
            self.points += sum(self.cost(k) for k in gift)
        else:
            for kind in gift:
                self.join(kind)
        self._loosen()
        self.tell(str(p.get("won") or "%s is pacified. On." % self.name), "good", 3)

    def _leave(self):
        """The planet falls behind; then a depot, or the next leg."""
        if self.at == 0:
            self._pacified()
        self.at += 1
        self.rise += 4 * FP // (2 * self.rate)
        if self.at >= 2 * self.rate:
            self.rise, self.name = 0, self.whole_name
            self._shop()

    def launch(self):
        """The depot is left with what was set out."""
        if self.phase != "draft":
            return False
        if not self.draft:
            self.events.append("no")
            self.tell("Nobody is in the formation yet.", "alert")
            return False
        self.points = self.budget - self.spent()
        had = len(self.formed())
        x, y = self.ox, self.oy
        self.phase = "fly"
        self.flag = None
        self._muster(dict(self.draft))
        self.got += max(0, len(self.draft) - had)
        self.draft, self.budget = {}, 0
        self.oy = y
        self._hold_in(x if had == len(self.units) else self.ox, y)
        self.events.append("launch")
        self._onward()
        return True

    def _arrive(self):
        """The planet comes up; the formation goes back to where a wave starts."""
        self.at += 1
        self.rise = max(0, self.rise - 4 * FP // (2 * self.rate))
        top = int(round(float(self.rules["top"]) * FP))
        r0 = min(u.r for u in self.formed())
        self.oy += clamp(top - r0 * FP - self.oy, -FP // 10, FP // 10)
        self._place()
        if self.rise == 0 and self.at >= 2 * self.rate:
            self.phase = "play"
            c0 = min(u.c for u in self.formed())
            for u in self.formed():
                u.c, u.r, u.cool = u.c - c0, u.r - r0, 0
            self.ox += c0 * FP
            self.ox = clamp((self.ox + self.step_x // 2) // self.step_x * self.step_x, 0, self.W * FP)
            self.oy = top
            self.total = len(self.units)
            self._place()
            self._loosen()
            self.beat_left = self._beat()
            self.key_dir = self.key_age = 0
            self.lead = self.formed()[0].c if self.formed() else 0

    # ---- the formation flown -------------------------------------------------- #
    def leader(self):
        return self.flag if self.phase in self.own_phases else Stage.leader(self)

    def _gather(self):
        """Its own strays come back in, where there is room; with nobody else left, one of them is the formation."""
        back = self.rogues()
        if back and not self.formed():
            u = self.flag = back.pop(0)
            u.rogue, u.c, u.r = False, 0, 0
            self.ox, self.oy = u.x, u.y
        for u in back:
            at = self._room((u.cx, u.y + HALF))
            if at is not None:
                u.rogue, u.c, u.r = False, at[0], at[1]
        self._hold_in(self.ox, self.oy)

    def _loosen(self):
        """As in any wave, whoever has nobody beside it leaves the formation - but never the last of it: one
        incomer, the one that leads, is a formation. That holds over a planet too, for who has come so far."""
        if self.phase == "play":
            self.flag = Stage.leader(self) or self.flag
        formed = self.formed()
        if not formed:
            return
        at = {(u.c, u.r) for u in formed}
        alone = [u for u in formed if not any((u.c + dc, u.r + dr) in at for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        if self.flag is None or not self.flag.alive or self.flag.rogue:
            old = self.flag
            pool = [u for u in formed if u not in alone] or formed
            self.flag = min(pool, key=lambda u: (abs(u.cx - old.cx) + abs(u.y - old.y), u.n)) if old is not None \
                else min(pool, key=lambda u: (-u.r, abs(u.c * 2 - max(o.c for o in formed)), u.c))
        for u in alone:
            if u is not self.flag:
                self._loose(u)

    def _slide(self, c, name, neg, pos):
        """One axis of the keys: a tap is half a slot at once, held it slides."""
        hit = int(c.hit(*pos)) - int(c.hit(*neg))
        ax = c.axis(neg, pos)
        way, age = self.ages.get(name, (0, 0))
        if hit:
            self.ages[name] = (hit, 0)
            return hit * HALF
        if ax and ax == way:
            self.ages[name] = (way, age + 1)
            if age + 1 >= self.hold_after:
                lone, full = (float(s) for s in self.v["speed"])
                n = min(12, len(self.formed()))
                return way * max(1, int(round((lone - (lone - full) * (n - 1) / 11.0) * FP / self.rate)))
        else:
            self.ages[name] = (0, 0)
        return 0

    def _fly(self, c):
        dx = self._slide(c, "x", LEFT, RIGHT)
        dy = self._slide(c, "y", UP, DOWN)
        if self.flip:                                    # seen from behind, up is forward
            dy = -dy
        if self.phase != "fly":
            dy = 0
        if dx or dy:
            self._hold_in(self.ox + dx, self.oy + dy)
        for u in self.formed():
            if u.flash:
                u.flash -= 1
            if u.cool:
                u.cool -= 1
            if u.open:
                u.open -= 1

    def _hold_in(self, ox, oy):
        """The formation at ``ox, oy``, or as near as the field lets it be."""
        formed = self.formed()
        if not formed:
            return
        c0, c1 = min(u.c for u in formed), max(u.c for u in formed)
        r0, r1 = min(u.r for u in formed), max(u.r for u in formed)
        self.ox = clamp(ox, -c0 * FP, (self.W - 1 - c1) * FP)
        far = max((r1 - r0) * FP, int((self.H - 1) * FP * float(self.v["forward"])))
        self.oy = clamp(oy, -r0 * FP, far - r1 * FP)
        self._place()

    def _guns(self, c):
        """Space (held), or by themselves: the lowest of every column that has a gun and is ready fires."""
        if not (self.auto or c.down(*FIRE)):
            return
        for u in self.exposed().values():
            if not u.cool and self._period(u.spec):
                self._fire(u)
                u.cool = max(2, int(round(float(self.v["gun"]) * self.rate))) * (3 if u.spec["skill"].get("bomb") else 1)
                s = self.shots[-1]
                s.vy = min(FP * 3 // 4, int(s.vy * float(self.v["shot"])))

    # ---- who joins ------------------------------------------------------------- #
    def _room(self, near=None):
        """A free slot beside the formation: the nearest to ``near`` (a place in the field), or else beside the one
        that leads, in its rank before the others. None if it is as large as it can be."""
        formed = self.formed()
        at = {(u.c, u.r) for u in formed}
        c0, c1 = min(c for c, _ in at), max(c for c, _ in at)
        r0, r1 = min(r for _, r in at), max(r for _, r in at)
        free = set()
        for c, r in at:
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = (c + dc, r + dr)
                if k not in at and max(c1, k[0]) - min(c0, k[0]) < self.most[0] and max(r1, k[1]) - min(r0, k[1]) < self.most[1]:
                    free.add(k)
        if not free:
            return None
        if near is not None:
            return min(free, key=lambda k: (abs(self.ox + k[0] * FP + HALF - near[0]) + abs(self.oy + k[1] * FP + HALF - near[1]), k))
        f = self.flag or formed[0]
        return min(free, key=lambda k: (k[1] > f.r, abs(k[1] - f.r) * 3 + abs(k[0] - f.c), k))

    def join(self, kind, near=None):
        """One more of ``kind``, where there is room. True if there was."""
        at = self._room(near)
        if at is None:
            return False
        u = Unit(self.kinds[kind], at[0], at[1], len(self.units))
        dv = u.spec["skill"].get("dive")
        if dv:
            u.dive = max(2, int(round(float(dv.get("every", 6)) * self.rate)))
        self.units.append(u)
        self.total = max(self.total, len(self.formed()))
        self.got += 1
        self._hold_in(self.ox, self.oy)
        self.events.append("pickup")
        return True

    def fee(self, kind):
        return self.cost(kind) + max(0, int(self.v.get("fare", 0)))

    def call(self, kind):
        """``call``: one of ``kind`` for its price in cores (and the fare), now."""
        if self.fee(kind) > self.points:
            self.events.append("no")
            self.tell("%s takes %d. You have %d." % (self.kinds[kind]["name"], self.fee(kind), self.points), "alert", 1.5)
            return False
        if not self.join(kind):
            self.events.append("no")
            self.tell("The formation is full.", "alert", 1.5)
            return False
        self.points -= self.fee(kind)
        return True

    # ---- what is out there ------------------------------------------------------- #
    def _things(self):
        lead = self.flag
        for t in self.things:
            s = t.spec
            if t.flash:
                t.flash -= 1
            t.y -= int(self.speed * float(s["speed"]))
            t.timer += 1
            if s.get("sway"):                            # to and fro, a turn every few seconds
                turn = 4 * self.rate
                k = (t.timer + t.n * 13) % turn
                k = k if k < turn // 2 else turn - k
                t.x = clamp(t.home + int((k - turn // 4) * float(s["sway"]) * FP * 4 // turn), 0, (self.W - 1) * FP)
            if s.get("seek") and lead is not None:
                to = lead.cx + (t.what if isinstance(t.what, int) else 0)       # (one of a swarm keeps its place in it)
                t.x = clamp(t.x + sign(to - t.cx) * min(abs(to - t.cx), int(float(s["seek"]) * FP / self.rate)),
                            0, (self.W - 1) * FP)
            if s.get("fire") and t.y < (self.H - 1) * FP and t.timer % max(2, int(float(s["fire"]) * self.rate)) == 0:
                v = max(1, int(float(s["shot"]) * FP / self.rate))
                if not lead or t.y > lead.y + FP:
                    self.shots.append(Shot(t.cx, t.y, 0, -v, "platform"))
                    self.events.append("enemy_shoot")
            if t.y < -FP:
                t.alive = False

    def _strays_off(self):
        """An incomer out of formation goes for what is nearest ahead and takes it along; else it is gone."""
        for u in self.rogues():
            if u.flash:
                u.flash -= 1
            u.sway += 1
            ahead = [t for t in self.things if t.alive and t.kind in HAZARDS and t.y > u.y - HALF]
            goal = min(ahead, key=lambda t: (abs(t.cx - u.cx) + t.y - u.y, t.n)) if ahead else None
            zig = 1 if (u.sway // 6) % 2 else -1
            v = FP * 4 // self.rate
            u.x = clamp(u.x + (sign(goal.cx - u.cx) * min(abs(goal.cx - u.cx), v) if goal else zig * v // 3), 0, (self.W - 1) * FP)
            u.y += v
            if u.y > self.H * FP:
                u.alive = False
                self.lost_units += 1

    def _break(self, t, damage=1):
        """A thing is hit: it may be gone, and leave a core where cores are what recruits."""
        if not t.alive or t.spec.get("pass"):
            return False
        t.hp -= damage
        t.flash = 2
        if t.hp > 0:
            self.events.append("clang")
            return False
        t.alive = False
        self.score += int(t.spec["score"])
        self.blasts.append([t.cx, t.y + HALF, 0, HALF])
        self.events.append("kill")
        if t.spec.get("blast"):
            self._bang(t.cx, t.y + HALF, int(float(t.spec["blast"]) * FP))
        if t.spec.get("worth") and self.recruit in ("depot", "call"):
            core = Thing("core", dict(self.specs["core"], worth=int(t.spec["worth"])), t.x, t.y, t.n)
            self.things.append(core)
        return True

    def _bang(self, x, y, radius):
        """Something bursts: it hits all that is near, of both sides."""
        self.blasts.append([x, y, 0, radius])
        self.events.append("blast")
        for o in list(self.things):
            if o.alive and o.kind in HAZARDS and abs(o.cx - x) <= radius and abs(o.y + HALF - y) <= radius:
                self._break(o)
        for u in [u for u in self.units if u.alive]:
            if u.alive and abs(u.cx - x) <= radius and abs(u.y + HALF - y) <= radius:
                self._hit_unit(u, 1)

    def _shots_fly(self):
        for s in self.shots:
            s.x += s.vx
            s.y += s.vy
            if s.y < 0 or s.y >= self.H * FP + HALF or not 0 <= s.x < self.W * FP:
                s.alive = False
                continue
            if s.owner == "invader":
                for t in sorted((t for t in self.things if t.alive and t.kind in HAZARDS), key=lambda t: (t.y, t.n)):
                    if t.x + FP // 16 <= s.x < t.x + FP * 15 // 16 and t.y <= s.y < t.y + FP * 7 // 8 + s.vy // 2:
                        s.alive = False
                        self._break(t, s.damage)
                        if s.blast:
                            self.blasts.append([s.x, s.y, 0, s.blast])
                            self.events.append("blast")
                            for o in list(self.things):
                                if o.alive and o is not t and o.kind in HAZARDS and abs(o.cx - s.x) <= s.blast \
                                        and abs(o.y + HALF - s.y) <= s.blast:
                                    self._break(o)
                        break
            else:
                for u in sorted((u for u in self.units if u.alive), key=lambda u: -u.y):
                    if u.x + FP // 8 <= s.x < u.x + FP * 7 // 8 and u.y <= s.y < u.y + FP * 7 // 8:
                        s.alive = False
                        self._hit_unit(u, s.damage)
                        break
        self.shots = [s for s in self.shots if s.alive]

    def _touch(self):
        """What the formation runs into."""
        formed = self.formed()
        front = max([u.y for u in formed] or [0]) + FP * 3 // 4
        took = None
        for t in list(self.things):
            if not t.alive:
                continue
            if t.kind == "gate":
                if t.y <= front and self.flag is not None:
                    t.alive = False
                    side = 1 if self.flag.cx >= self.W * FP // 2 else 0
                    if t.what[0] == side:
                        took = t.what[1]
                continue
            near = FP * 3 // 4 if t.kind != "core" else FP
            for u in formed + ([] if t.spec.get("pass") else self.rogues()):
                if not (u.alive and abs(u.cx - t.cx) < near and abs(u.y - t.y) < near):
                    continue
                if t.kind == "core":
                    t.alive = False
                    self.points += int(t.spec["worth"])
                    self.score += 5 * int(t.spec["worth"])
                    self.events.append("pickup")
                elif t.kind == "stray":
                    if self.join(t.what, (t.cx, t.y + HALF)):
                        t.alive = False
                        self.tell("%s joins." % self.kinds[t.what]["name"], "good", 1.2)
                    elif not t.flash:
                        t.flash = self.rate
                        self.tell("The formation is full.", "alert", 1.2)
                else:                                    # each has it from the other; an armoured one only once
                    self._break(t, 9)
                    if t.kind != "mine":
                        self._hit_unit(u, 1, True)
                break
        if took is not None:
            n = sum(1 for kind in took if self.join(kind))
            self.tell("%d joined." % n if n else ("The formation is full." if took else "Nobody was there."),
                      "good" if n else "alert", 1.5)

    # ---- how it ends, and what is said of it ----------------------------------- #
    def _end(self, result, why):
        if not self.result and self.phase == "leave":
            return                                       # (won already, this very tick)
        if result == "won" and not self.result and self.planet is not None and self.phase == "play":
            self.phase, self.at, self.rise = "leave", 0, 0      # the rest is done when this tick is over (_leave)
            self.events.append("clear")
            return
        if not self.result and result == "won":
            self.score += 50 * sum(1 for u in self.units if u.alive)
        Stage._end(self, result, why)

    def stats(self):
        s = Stage.stats(self)
        s.update(draft=None, recruit=self.recruit, sector=self.sector + 1, sectors=len(self.sectors), joined=self.got,
                 reached=self.phase == "play" and self.planet is None, pacified=self.pacified,
                 over_planet=self.phase == "play", units=sum(1 for u in self.units if u.alive), points=self.points)
        return s

    def key(self):
        return Stage.key(self) + (self.leg, self.sector, self.at, self.points, self.rise, tuple(t.key() for t in self.things))

    def hud_own(self, unicode, short):
        """The line above the picture on the way (None over the planet: a wave's own)."""
        cores = self.recruit in ("depot", "call")
        if self.phase == "draft":
            left = self.budget - self.spent()
            where = self.next_name()
            return [("DEPOT  " if not short else "", "title"), ("CORES %d" % left, "ammo" if left else "dim"),
                    ("  UNITS %d" % len(self.draft), "text"), ("  NEXT: %s" % where, "info")]
        if self.phase not in self.own_phases:
            return None
        on, off = ("█", "░") if unicode else ("#", "-")
        n = 10 if not short else 5
        done = clamp(self.at * n // max(1, self.length), 0, n) if self.phase == "fly" else n
        parts = [] if short else [(self.name + "  ", "title")]
        parts += [("SECTOR %d/%d " % (self.sector + 1, len(self.sectors)), "info"), (on * done + off * (n - done), "prompt"),
                  ("  UNITS %d" % sum(1 for u in self.units if u.alive), "text")]
        if cores:
            parts.append(("  CORES %d" % self.points, "ammo" if self.points else "dim"))
        parts.append(("  %d" % self.score if short else "  SCORE %d" % self.score, "text"))
        return parts

    def calls(self):
        """``call``: what the digits call in, as the last line says it: ``[(word, key), ...]``."""
        if self.recruit != "call" or self.phase != "fly":
            return []
        return [("%d %s(%d)" % (i + 1, self.kinds[k]["name"], self.fee(k)), "call:%d" % i) for i, k in enumerate(self.roster[:9])]

    def help_own(self, unicode, end):
        if self.phase not in self.own_phases:
            return None
        keys = ["%s fly" % ("←→↑↓" if unicode else "<>^v")] + (["guns by themselves"] if self.auto else ["SPACE fire"])
        return "  ".join(keys + [w for w, _ in self.calls()] + [end])

    def help_page(self):
        how = {"depot": "Cores are spent at the depot between two sectors", "call": "1-9: call one in for its price in cores",
               "docking": "Touch a stray: it joins on that side", "gates": "Fly through the gate of those you want"}
        return [("Arrows", "Fly: a tap is half a slot, held it slides"),
                ("Space", "Fire, held: keeps firing" + (" (here they fire by themselves)" if self.auto else "")),
                ("To grow", how[self.recruit]), ("", "One with nobody beside it leaves, and rams what is ahead"),
                ("Planet", "Space fires the gun nearest over it; Up comes on a rank; 3 volley; 4 break"),
                ("V", "The picture: pixels, dots, letters")]

    def ended(self):
        """The words over the picture at the end, or None: a wave's own."""
        s = self.stats()
        if self.result == "won":
            return [("PLANET PACIFIED" if not self.pacified else "ALL %d PLANETS PACIFIED" % (self.pacified + 1), "good"), ("%d of %d came through." % (s["units"], s["joined"] + 1), "text"),
                    ("Score %d" % s["score"], "text")]
        where = "over the planet" if s["reached"] else "over %s" % self.name if s["over_planet"] else "in sector %d of %d" % (s["sector"], s["sectors"])
        return [("LOST %s" % where.upper(), "hurt"), ("Score %d   %d had joined" % (s["score"], s["joined"]), "text")]

    # ---- its picture --------------------------------------------------------------- #
    def paint(self, view, buf, cols, ph, at, sx, sy):
        """What only space has, into the picture's pixels (:meth:`engine.invaders.View._paint` asks)."""
        ground = self.colors
        for t in self.things:
            s = t.spec
            px_, py_ = at(t.x, t.y)
            base = colour(s.get("color"), (200, 200, 200))
            if t.kind == "gate":
                self._gate(view, buf, cols, ph, at, sx, sy, t, base)
                continue
            if t.kind == "stray":
                ks = self.kinds[t.what]
                b = colour(ks.get("color"), (232, 232, 224))
                vs = view.versions(ks.get("sprite"), "invader", b)
                view._stamp(buf, cols, ph, vs, self.tick // 5, px_, py_, sx, sy, b)
                if self.tick % 10 < 6:                   # a ring of light: it waits to be taken along
                    for ox, oy in ((-1, 0), (-1, sy - 1), (sx - 1, 0), (sx - 1, sy - 1), (-1, sy // 2), (sx - 1, sy // 2)):
                        if 0 <= px_ + ox < cols and 0 <= py_ + oy < ph:
                            buf[py_ + oy][px_ + ox] = base
                continue
            if t.flash:
                base = ground["flash"]
            name = s.get("sprite")
            vs = view.versions(name if name in view.sprites else None, "space:" + t.kind, base, "flash" if t.flash else None)
            view._stamp(buf, cols, ph, vs, self.tick // 4, px_, py_, sx, sy, base)

    def _gate(self, view, buf, cols, ph, at, sx, sy, t, base):
        """A gate: a bar over its half of the field, and who waits there in the middle of it."""
        half = self.W * FP // 2
        x0, y = at(t.what[0] * half, t.y)
        x1 = at((t.what[0] + 1) * half, t.y)[0]
        mine = self.flag is not None and (self.flag.cx >= half) == bool(t.what[0])
        for yy in (y, y + sy):
            if 0 <= yy < ph:
                for x in range(max(0, x0), min(cols, x1)):
                    if (x + self.tick // 2) % (2 if mine else 4) == 0:
                        buf[yy][x] = base
        for x in (x0, x1 - 1):
            for yy in range(y, y + sy + 1):
                if 0 <= x < cols and 0 <= yy < ph:
                    buf[yy][x] = base
        who = t.what[1]
        w = (x1 - x0 - 2) // max(1, len(who)) if who else 0
        w = min(w, sx)
        px_ = (x0 + x1 - w * len(who)) // 2
        for k in who:
            ks = self.kinds[k]
            b = colour(ks.get("color"), (232, 232, 224))
            view._stamp(buf, cols, ph, view.versions(ks.get("sprite"), "invader", b), 0, px_, y, w, sy, b)
            px_ += w

    def letters(self, put):
        """The same in letters: ``put(x, y, character, colour)``."""
        marks = {"rock": "O", "mine": "*", "picket": "T", "drone": "V", "core": "+"}
        for t in self.things:
            c = colour(t.spec.get("color"), (200, 200, 200))
            if t.kind == "stray":
                put(t.x, t.y, self.kinds[t.what]["char"], colour("#60e0ff"))
            elif t.kind == "gate":
                x0 = t.what[0] * self.W * FP // 2
                for i in range(self.W // 2):
                    put(x0 + i * FP + HALF * t.what[0], t.y, "=", c)
                for i, k in enumerate(t.what[1]):
                    put(x0 + (self.W // 4 + i) * FP, t.y, self.kinds[k]["char"], colour(self.kinds[k].get("color")))
            else:
                put(t.x, t.y, marks.get(t.kind, "?"), c)


def problems(where, spec, legend, kinds, covers=None, profiles=None):
    """What is wrong with a wave's ``voyage``."""
    v = spec.get("voyage")
    if v is None:
        return []
    out = []
    if not isinstance(v, dict):
        return ["%s: voyage should be an object" % where]
    if spec.get("side") != "send":
        out.append("%s: only a wave that is sent has a voyage" % where)
    if v.get("recruit") is not None and v["recruit"] not in RECRUITS:
        out.append("%s: its voyage's recruit should be one of %s" % (where, ", ".join(RECRUITS)))
    for k in v:
        if k not in VOYAGE and k not in ("things", "arrive", "points"):
            out.append("%s: voyage '%s' is not one of %s" % (where, k, ", ".join(sorted(set(VOYAGE) | {"things", "arrive", "points"}))))
    for k in ("most", "speed"):
        p = v.get(k)
        if p is not None and not (isinstance(p, list) and len(p) == 2 and all(isinstance(n, (int, float)) and n > 0 for n in p)):
            out.append("%s: its voyage's %s should be two numbers" % (where, k))
    start = v.get("start", "g")
    text = "".join(start) if isinstance(start, list) else str(start)
    if not any(ch in legend for ch in text):
        out.append("%s: nobody sets out (its voyage's start, '%s', names no invader)" % (where, text))
    sectors = v.get("sectors")
    if not isinstance(sectors, list) or not sectors:
        return out + ["%s: a voyage needs sectors" % where]
    if isinstance(sectors[-1], dict) and "planet" in sectors[-1]:
        out.append("%s: its last leg is a planet, and the wave itself comes right after: put a sector between" % where)
    for i, s in enumerate(sectors):
        at = "%s, sector %d" % (where, i + 1)
        if not isinstance(s, dict):
            out.append("%s should be an object" % at)
            continue
        if "planet" in s:
            p = s["planet"]
            if not isinstance(p, dict) or len(s) > 1:
                out.append("%s: a planet is an object, and alone: {\"planet\": {...}}" % at)
                continue
            for k in p:
                if k not in PLANET:
                    out.append("%s: a planet's '%s' is not one of %s" % (at, k, ", ".join(PLANET)))
            if any(ch not in legend for ch in str(p.get("gift") or "")):
                out.append("%s: a gift no invader has: %s" % (at, p["gift"]))
            for k in ("platform", "rules"):
                if p.get(k) is not None and not isinstance(p[k], dict):
                    out.append("%s: a planet's %s should be an object" % (at, k))
            if covers is not None:
                out.extend(bricks.problems(at, p.get("cover"), covers))
            if profiles is not None and isinstance(p.get("profile"), str) and p["profile"] not in profiles:
                out.append("%s: its pilot '%s' is not one of %s" % (at, p["profile"], ", ".join(sorted(profiles))))
            if p.get("melody") not in (None, "full", "low", "none"):
                out.append("%s: melody should be full, low or none" % at)
            continue
        if s.get("melody") not in (None, "full", "low", "none"):
            out.append("%s: melody should be full, low or none" % at)
        for k, n in s.items():
            if k not in SECTOR:
                out.append("%s: '%s' is not one of %s" % (at, k, ", ".join(SECTOR)))
            elif k in HAZARDS + ("core", "belt", "swarm", "seconds", "speed") and (not isinstance(n, (int, float)) or isinstance(n, bool) or n < 0):
                out.append("%s: %s should be a number, at least 0" % (at, k))
        strays = s.get("strays")
        bad = [ch for ch in strays if ch not in legend] if isinstance(strays, str) else [k for k in strays or [] if k not in kinds]
        if bad:
            out.append("%s: strays no invader has: %s" % (at, " ".join(map(str, bad))))
        for g in s.get("gates") or []:
            pair = pair_of(g)
            if pair is None:
                out.append("%s: gates come two by two, as \"gg | b\"" % at)
            elif any(ch not in legend for ch in "".join(pair)):
                out.append("%s: a gate with characters no invader has: %s" % (at, " | ".join(pair)))
    return out
