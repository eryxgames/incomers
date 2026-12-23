# INCOMERS: design notes (prototype 0.6.0)

## The frame

IN/CO, the Instruction & Neuro-Conditioning Office, conditions exosoldiers in simulation. The name is in the
title: IN/CO/MERS, the units IN/CO ships. Both modes are modules of one curriculum, and they share one rulebook:
the same table of incomers, the same platform, the same numbers. HOLD teaches what PACIFY then uses.

## One rule that both sides play around

An incomer with nobody beside it (left, right, above, below) leaves the formation: a **rogue**. It is quick, has
one hit left, homes on the platform and rams it. So the defender chooses where to cut a formation, and the sender
chooses what to brace and when to break a unit off on purpose.

## The beat

The formation steps half a slot a beat and comes down 0.4 of a slot at each edge. A beat is 0.8 s with every rank
and shortens to 0.12 s with the last incomer. Only the lowest incomer of a column fires. Whoever reaches the
platform's row is down; three down end the wave. All of it runs on whole numbers at 20 ticks a second with no
chance, so a run is its keys.

## The platform

| | |
| --- | --- |
| Movement | A tap is half a slot (it lines up with columns). A held key slides. A rail platform moves only between stops. |
| Heat | A shot heats the gun by 16, it cools by 18 a second, locks at 100 and fires again at 40. About one shot a second can be kept up; six quick ones lock it. |
| Mods | Three slots, set by pickups for 14 s: trigger (rapid, burst), payload (pierce, blast), barrel (twin, spread). Coolant and a spare platform besides. |

## The incomers

| Kind | Cost | Hits | What it does | What answers it |
| --- | --- | --- | --- | --- |
| Grunt | 1 | 1 | Fires every 9 s. Holds the formation together. | Anything |
| Shield | 3 | 2 | Armour: one hit only opens it for 1.5 s. Never fires. | Repeated fire, or a piercing payload |
| Bomber | 4 | 2 | Slow bombs that burst 1.2 slots wide. | Move early; shoot it first |
| Diver | 2 | 1 | Leaves the formation every 7 s and rams. | Shoot it on the way down |
| Jammer | 4 | 1 | Heats the gun by 5 a second while it lives. | Priority target |
| Carrier | 4 | 2 | Shot down, it is two rogues. | Leave it for last, or be ready |
| Marker | 3 | 1 | Those beside it fire twice as often. | Cut it out |

## PACIFY

1. **Requisition.** A budget, a roster, a grid. A line of recon says how the pilot flies.
2. **The descent.** The formation marches by itself. The player chooses the leader (the lowest of a column) and
   makes it fire, and gives orders paid in command (a point every four beats, six at most): Shift 1, Drop 2,
   Volley 2, Break 1.

Won by three down, or the platform gone. The score is what was not spent, and the beats saved.

| Pilot | How it flies | Its habit |
| --- | --- | --- |
| Sweeper | Edge to edge, fires at whatever is above | Never looks up, runs its gun hot: aimed fire, a volley while it is locked |
| Sniper | Goes for the costliest it can see, steps out of the way of shots | Has no eyes for a rogue: nothing costly to shoot at, leaders broken off over it |
| Camper | Holds the left of the field | Leaves the far side alone: turn before its reach, and come down |

## Cover (0.4.0, a trial)

Two or three rows of bricks, a quarter of a slot each: at 80 by 24 it is two or three pixels high, half a slot to
three quarters. It lies between the landing line and the lowest the formation can hang before it is down, so it
takes nothing from the field and does not stop a landing.

What it adds is one question for both sides: **where is it open, and for whom?** A hole lets shots through both ways.
A tap of the gun takes two bricks beside each other, so a two-row wall is open after two shots at one place.

| Cover | What it asks | Opened best by |
| --- | --- | --- |
| Bunkers | Which gap, and when to step out of the shade | Time: they wear away from both sides |
| Wall | Who opens it first, and where | A bomb, a rogue (*Break* in PACIFY becomes a battering ram) |
| City | Which house to shoot from without losing it: 50 a house | Shooting one below 45% of its bricks |
| Mending wall | Use the hole while it is there: eight seconds | A volley, then fire through it |
| Convoy | Walk with the shelter, or let the gap come | Patience |

With a pilot at the platform (`ace`) and no cover all three HOLD modules are held; with one, 13 of 15 are (it loses
HOLD 3 behind bunkers, and behind the mending wall). The sweeper, which shoots its own roof down, loses nearly
always. Twelve formations a module led by hand by a script win PACIFY 1 two or three times without cover, and with
it mostly five to nine times; PACIFY 3 about as often either way; PACIFY 2 as often behind bunkers and city, and
hardly ever behind a wall or a mending wall, where the sniper sits out what is thrown at it. What they do to the
nerves is for hands to say.

Worth keeping apart when choosing: a **wall** changes the opening of every wave, **bunkers** and **city** its
middle, **mending** its rhythm. They would suit different modules rather than one winner for all.

## Arcade (0.4.0, longer in 0.5.0)

A wave may have a `voyage` before it. The wave stays what it is and becomes the last stage: its platform, pilot and
cover are the planet. In space the player's formation is flown freely, and the rule that made it a formation holds:
who has nobody beside it leaves, and rams what is ahead. Never the last one, though: one is a formation.

So shape matters on the way as it does over a planet. Wide is more guns (only the lowest of a column fires) and a
larger target; deep is spare parts; a thin line falls to pieces at one hit.

| To grow | The decision | Its risk |
| --- | --- | --- |
| Depots | What to buy, and how to set it out, between sectors | Cores are dropped where pickets die: go and get them |
| Call in | When: now a grunt, or save for a bomber | The digits, in the middle of a fight |
| Docking | Whether to go for it, and which side it joins | Steering a grown formation onto a small thing |
| Gates | This half or that | The rocks that come through with them |

All four fly the same rocks at the same times, made from a seed: a run can be learned, as in the old ones.

A scripted flier (16 courses, each flown once looking up every 0.15 s and once every 0.4 s; over the planet it
misses one move in four), 32 runs a way:

| To grow | Won the short run |
| --- | --- |
| Depots | 22 of 32 |
| Call in | 15 |
| Docking | 19 |
| Gates | 18 |

Nearly every run reaches the planet; it is the planet that decides. Space is kinder on purpose: a person starts with
one incomer and one life. The depot costs a core to open, or it wins nearly every time: a formation set out whole just
before the planet is worth more than a bigger ragged one.

### The long way (0.5.0)

Seven sectors, and three planets among them: an outpost after the second, a relay after the fourth, home at the end.
The short run is a sprint in which the formation only grows. The long one needs a shape of its own, so it breathes:

| | What is new | What it asks |
| --- | --- | --- |
| Low orbit | Nothing | Grow |
| The belt | Rows of rock with a gap | Get a wide formation through a narrow place, or shoot the place wider |
| OUTPOST | One slow gun, bunkers | A first landing, hard to lose: two down, and three come along |
| Slow mines | Mines, drones | Slow down |
| Picket line | Pickets, a swarm | Cores lie where the pickets fired from |
| RELAY | The camper, behind a wall | Come down on the side it does not watch |
| The long dark | Fast and nearly empty, then swarms | Hold together |
| Second belt | A belt with pickets in it | The two at once |
| Home fleet | All of it | Arrive with something left |
| Home | The ace behind a city, eight lives | |

**Landing is no loss on the way.** Over the last planet whoever lands is gone from the formation, as in PACIFY; over
the earlier ones they come back up, and the planet adds some of its own. So a planet is a reward for a formation that
is still in order, and the long run can be hard later without starving a player early.

The same scripted flier, over twelve courses twice each: depots 11 won of 24, calling in 18, docking 18, gates 14. A won
run takes about 4:50 and scores about 5,000.

The course the game has is number 5 (`seed`), chosen from 24: with eight reaction times for each way to grow, depots,
calling in, docking and gates win 6, 6, 7 and 6 of 8 on it, and nobody is lost before the first planet. (Number 11, the
first pick, killed three of seven fliers with depots in its first eleven seconds.)

Next, if it is kept: a table of scores, one large thing in a sector, carriers or markers among the strays, and a third
run with a course of the day (the seed is one number).

## Soundtracks (0.5.0)

Seven, to compare; in the end the game may keep two or three.

| | Made with | Character | Beats a minute: wave, rush, space, planet |
| --- | --- | --- | --- |
| **Legion** (the main one) | eigenchip: orchestral | Kettledrums, horns, choir | 118, 144, 126, 132 |
| Incoming | eigenchip: metal march, metal and rock, an orchestra laid over them | Guitars in step, the tune in the trumpet | 126, 156, 138, 144 |
| Machine | eigenchip: industrial, acid | A floor drum, a sequencer | 118, 140, 134, 142 |
| Cartridge | eigenchip's battle, on CLIo's plain chip | Square, triangle, noise | 140, 172, 150, 158 |
| Classics | eigenchip, from tunes out of copyright | Known at once, and a joke | 124, 164, 92, 138 |
| House band | CLIo's `generate`, on its `rich` instruments | Another tune with another seed | its own |
| As before | CLIo's `generate`, on the chip | Quiet | its own |

A soundtrack plays the same tunes in five parts, so the ear knows where it is: *console* slow, *battle*, *rush* (a
quarter of the wave left, or low, or the platform on its last life, or one short of landing), *fly*, *planet*. A rush
does not go back to battle in the same wave.

### With the melody, and without

A tune on top says that somebody is winning. Without it the same music is a place: the horns' second line, the choir,
the drums. So the lead is a thing the game can give and hold back, in three steps: `none`, `low` (42% of it, under the
horns) and `full`. In Legion the bells, which double the trumpet, go with it.

| | None | Low | Full |
| --- | --- | --- | --- |
| Console | always | | |
| HOLD and PACIFY 1 | all of it | | |
| HOLD and PACIFY 2 | the wave | its last stretch | |
| HOLD and PACIFY 3, story set 3 | | | all of it |
| Arcade, short | the way | | the planet |
| Arcade, long | to OUTPOST | to RELAY | home |

It changes only where the music changes anyway (a planet, a last stretch), as another version is another piece and starts
from its beginning. What is left is brought to the loudness of the whole, so that darker is not weaker: in Legion the
range from 400 to 2000 Hz is 3 to 5 dB lower against what is under it, and no second is emptier than before.

*Classics* keep theirs whatever the level says: without the tune nobody would know them. The player's choice goes over
everything.

What eigenchip's genres do not have, `soundtrack/make.py` adds: a low boom under the kick, a large snare, a riser and a
beat of silence before a new part, a crash when it comes. It also sets the parts' loudness by measuring them: the lead
over the guitars, the drums over both.

All of it is notes for CLIo's synthesiser (22 kHz, one channel), so "epic" is in the writing and the drums, not in the
sound of a real orchestra. If a recorded or sampled one is wanted later, a sound file can stand in for any part: a
song's name in `music_sets` may be a file.

## The hall of fame (0.6.0)

Three letters, because three letters are a name one makes up, not one that one has: nothing personal is kept, and it
is over in three keys. Those who want none get a consonant, a digit and a consonant, which is never a word.

The house scores are the scripted players' own: the best the fliers do in each run (2,200 and 4,900) is the first
place, and from there it goes down to what a first try brings. Seven of ten places are taken at the most, so a first
run comes in whatever it is.

A code is 60 bits: 4 for the season, 5 for the table, 1 won, 5 how far, 12 the day, 20 the score, and 13 of a check that
covers the letters too. The bits are mixed, so two runs of a kind do not look alike. One wrong sign in some thousands
would get by.

### Scores of everyone, live

What there is needs no server: codes in the comments, `tools/hall.py`, the next version. If the game is played enough to
want more:

| | What it takes | For | Against |
| --- | --- | --- | --- |
| Codes, as now | Nothing | No server, no data of anyone, works on a disk | New guests come with a new version |
| **A small server** (a Cloudflare Worker with a table) | An account, some sixty lines, the code as what is sent | Live; the free plan's 100,000 requests a day are plenty | Somebody has to keep it, and throw out cheats |
| A leaderboard service | An account there, its key in the game | Quick | The key can be read by everyone; the service can end |
| GitHub: a score as an issue, a workflow that files it | A workflow | Free, open, can play the run again to check it | Players need a GitHub account |

itch.io has no scores of its own. Whatever is chosen, a code is already the right thing to send. A score can be proven
too: a wave is whole numbers and a seed, so a run is its keys, and plays again from them to the same score. The keys of
five minutes are a few kilobytes: too long to type, short enough to send.

## PACIFY by hand (0.3.0, a trial)

The other way to lead: you are the formation as in HOLD you are the platform.

| | |
| --- | --- |
| Move | Left / Right step the whole formation half a slot (held: it slides). It never moves sideways by itself. |
| Come on | A little every beat by itself (0.03 of a slot; more in the later modules). Down or Up is the Drop order, for command. |
| Fire | Space fires **the ready gun nearest over the platform**; the mark under a column says whose shot is next. A gun then loads for a third of its `fire`; the formation as a whole fires at most every 0.45 s. Nobody fires unasked. |
| Slip | The columns have gaps. A shot coming up at the middle of a column goes between two if you step aside in time. |
| Orders | Volley and Break stay. Shift is gone: turning is yours. |

Why that fire rule: it makes position the aim. You point by moving, as the platform does, and the answer to "who
fires" is always visible. Three others were weighed and can be tried in data later:

- **A cursor that sweeps** the lowest rank on the beat, Space fires where it is: a game of timing, harder to read on
  a phone.
- **Round robin**, left to right: a rhythm of its own, but the shot is rarely where you want it.
- **Two fire keys**, the left half and the right: more control, more keys than a phone has room for.

What the simulation says: a formation nobody moves is shot away in every module; with a scripted player that slips
and fires, module 1 is won at once (so its platform has five lives by hand), modules 2 and 3 take 30 to 55 seconds
and a broad cheap formation. Whether it is fun is for hands to say: the slip is the part to watch, at 10 slots a
second a shot gives a quarter of a second to answer it.

## The story as data (0.3.0)

`campaigns.json`: sets in order. A set names the module it is and says only what is different: a name, an intro, a
view, events, whose draft comes back. `events` are `when` (beats, seconds, landed, kills, left, lives) and what then
(a view laid over the picture, a line, a sound): the feed "corrected" in set 2 is one. A longer arc is more sets and
more campaigns in that file; branches would be a campaign's `on_done` going to a scene that offers the next ones.

## Modes, and the table turned (0.2.0)

- **Simulator**: the six modules, free.
- **Story**: three recruit sets (now `campaigns.json`). Sets 1 and 2 are PACIFY 1 and 2 with `flip`: the field is drawn the other way up,
  so the player's formation is at the foot of the screen and advances, as the heroes of any shooter do. The rules
  and the keys are the same; only the picture and three words change (Advance, THROUGH, the draft's cursor). Set 3
  is a "defence drill": HOLD, the right way up, on an amber tube, against the formation the player filed in set 2.
  That is the first turn of the story: the thing you sent is the thing you are sent against.

Where it can go: the flip itself as an event (the picture turning over in the middle of a set when the simulation
leaks), sets whose intro lies about which side the player is on, and HOLD sets drafted by an earlier player
choice rather than the last one.

## The picture

One painter, three ways to put it on the screen, and two things done to it on the way.

| | |
| --- | --- |
| `pixel` | Half blocks: two pixels a cell, each its own colour. The default. |
| `dots` | Braille: eight pixels a cell, one colour a cell. Twice as fine each way, so a window of 80 by 24 shows the 11×8 drawings. |
| `letters` | A character a slot. Also what a terminal with no colour or no Unicode gets. |
| `tint`, `scan` | All of it in shades of one colour; every other line darker. Together: a tube. |
| `flip` | The other way up. |

A wave says its own (`view`), the player's choice lies over it (Options, or V in a wave), and a game can set
either as an effect: a jammed feed in letters, a locked gun in red.

## The console

A scene with `wave_menu`: CLIo's menu system (here the `terminal` look) drawn over waves that play themselves
with a pilot at the platform. Nothing of the text adventure shows unless the terminal can only take typed lines.

## How it was balanced

By simulation, not by feel yet. `tests/test_incomers.py` keeps these true:

- a competent pilot (the `ace` profile) holds all three HOLD waves, in 30 to 60 s each;
- a platform nobody flies is lost, and a formation nobody leads is spent, in every wave;
- each pilot is beaten by a plan that uses its habit (one plan each, as a scripted leader).

A search over random drafts with a few scripted leaders put the share of wins at about four in ten for wave P1
with aimed fire, one in seven for P2 and one in four for P3. Hands on keys will move these; the levers are
`budget`, `land`, the platform's `lives`, `rules.drop` and the pilots' `calm` and `think`.

## Not in the prototype

- A two-part platform (gun and shield).
- A turret platform that aims by angle.
- Progress between modules (unlocks, grades, a table of records), and the simulation leaking in late PACIFY.
- More of the story than its three sets.
- An LED view.
- A table of records beyond the best score beside each module.
- Tuning by people.
