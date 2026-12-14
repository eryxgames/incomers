# INCOMERS: design notes (prototype 0.3.0)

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

- Bunkers, and a two-part platform (gun and shield).
- A turret platform that aims by angle.
- Progress between modules (unlocks, grades, a table of records), and the simulation leaking in late PACIFY.
- More of the story than its three sets.
- An LED view.
- A table of records beyond the best score beside each module.
- Tuning by people.
