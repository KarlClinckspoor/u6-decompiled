# Fixes of the original game's faults

The native port can correct the faults of the original program that the code review rated
critical or high (docs/CODE_REVIEW.md, sections 5.1 and 5.2), and the smaller ones that Nuvie
corrects too (docs/NUVIE_DEVIATIONS.md, section 8). Every fix is **off by default**: off, the port plays
exactly as DOS does, and that is what the replay tests prove. A player turns them on all at once:

    u6 --fixes all                 # this session
    u6 --fixes list                # what each one does

or for good, in `u6port.cfg` in the home folder:

    fixes=all

A list of names turns on only those (`--fixes vortex-cube,keg-fuse`); `-name` turns one off
(`--fixes all,-lens-beam`); `none` turns them all off. The finding's number also works as a name
(`--fixes cr-004`).

In the game, the settings screen (F11) has a **Fixes** tab and an **Enhance** tab: a row for each,
and one that turns them all on or off. They write `fixes=` and `enhance=`, so a change applies at
the next start: a session keeps its set from start to end, as its recording does. A row whose
saved choice differs from the running session's says "On, next start" or "Off, next start".
`--fixes` and `--enhance` add to what the file chooses, for that session only.

## What turning them on changes

| Name | Finding | The original | With the fix |
|---|---|---|---|
| `vortex-cube` | CR-001 | Dropping any eight items whose frames are 0 to 7 onto the vortex cube ends the game like the eight moonstones: eight potions, or a mix such as two moonstones and six potions (a potion's colour and a moonstone's phase are the same frame, below). An item with a frame of 8 or more writes past an 8-entry array on the stack. | The cube counts only moonstones. |
| `inventory-scroll` | CR-002 | With 13 or more items carried, readying an item from an open bag and then scrolling down hangs the game for good. | Scrolling stops at the end of the bag's items. |
| `cast-target` | CR-003 | Casting at a creature or item on the map (the mouse, with the spellbook open) takes one away from a byte of memory chosen by the target's object number, not from the spell's count. | The spell's own line of the spellbook is counted down. |
| `keg-fuse` | CR-004 | When a lit powder keg is gone before its fuse runs out (blown up, vanished, doused, left on another level), whatever object takes its place is blown up 3 minutes later, quest items included. | The fuse only blows up a lit powder keg. A keg left lit on another level stays lit and harmless. |
| `healer-body` | CR-005 | A healer raises the first dead body found anywhere after the carrier in the object list: a temporary creature's corpse before the friend's. The gold is taken, the friend stays dead, and the creature's slot is brought back to life. | The healer raises a body the party member carries, and only a person's. A creature's corpse alone: the gold is still taken (the conversation script takes it first), but nothing is raised. |
| `lens-beam` | CR-006 | At the edge of the view a lens beam is put outside the view's tables. In practice one beam is missing there; with an NPC in a certain cell of the area, the object cache would be corrupted. | The beams are drawn where they belong. |
| `full-object-table` | CR-007 | When an area does not fit in the object table (2,815 objects) as it loads, the rest of it is dropped, and the next save writes the areas without it. A test lost 1,111 objects: 93 of a crowded area and all of Britain's (944) and the area beside it (74). | The objects that do not fit stay in the area's file and are written back with it. They are not in the world while it is that full. |
| `fountain-wish` | CR-008 | A wish at a fountain is compared with 10 entries of a 5-entry table; an empty wish matches one of the 5 read past it and can grant food. | Only the five wishes listed (Food, Mutton, Wine, Fruit, Meat). |
| `map-seam` | CR-010 | Where the map wraps around (x 1023 to 0), the object cache's order is not the object list's, and an object moved there is linked after the wrong one. A test with a ship at each edge of the ocean put the list out of order. | An object moved there is linked in the right place. |
| `thief-steal` | CR-011 | A thief's mode is set to "loiter" before it is tested, so thieves never steal: they start a conversation. | A thief steals 10 to 30 gold from the member it reaches, as its mode intends. |
| `shrine-eggs` | CR-012 | A rune frees a shrine of only the first gargoyle egg within 20 tiles: deleting it moves the search's cursor onto freed slots. Every shrine of the shipped game has one egg, so this needs an edited map. | Every gargoyle egg within 20 tiles goes. |
| `archer-ammo` | CR-013 | A companion or creature out of arrows or bolts still picks its bow or crossbow (the best damage), cannot fire it, and stands still every turn. | A bow or crossbow without its ammunition is passed over; the next best weapon is used. |
| `weight-255` | CR-014 | A stack whose total weight comes to exactly 255 counts as immovable: 51 torches, or 2,550 to 2,559 gold. On the ground: "Not possible"; carried: every later pickup is "too heavy". | Only a type whose own weight is 255 is immovable. |
| `page-cast` | CR-015 | Choose a spell, page the book to a full page, then cast at a creature on the map: the reagent check reads past the page's counts, and the spell is cast with no reagents. | A spell not on the page shown is judged by the reagents the caster carries. |
| `pickpocket-karma` | CR-016 | Pickpocket lowers karma by 5 without the clamp every other loss has: at karma 0 to 4 it wraps to 251 to 255. | Karma stops at 0. |
| `dismiss-active` | CR-017 | Dismissing a companion in combat leaves the turn's index where it was. It can point past the party: commands say "Not while aboard ship", the prompt shows a blank name, and control may never come back. | The member whose turn it is keeps it. |
| `seance-look` | CR-018 | "look" during a Seance runs the dead person's script from the previous conversation's description offset, which belongs to another NPC ("You see us"). | "look" gives the dead person's own description. |
| `cache-rebuild` | CR-019 | After the window of loaded regions shifts, the object cache is rebuilt only when the area's origin moves. For a few steps the objects just across the boundary are not seen: no blocking, look, get or use there. | The cache is rebuilt when new objects come in. |
| `drop-stack` | CR-022 | Dropping or giving part of a stack takes the items from the first stack of that type, not the one chosen: with a lit torch carried, dropping 2 torches from the stack puts the lit one out (it becomes a fresh torch). | The items come from the stack chosen. |
| `fishing-water` | CR-057 | The fishing pole looks for water only at the north-west and south-east corners (and under the Avatar): with the water only to the east, as at (309, 374) in Lord British's castle, "You need to stand next to water." | Water on any of the eight sides counts, as the code meant. |
| `explosion-area` | — | The powder kegs an explosion sets off and the doors it blows open are looked for in a 5×4 area, from 2 rows north to 1 row south: a keg 2 rows south of a blast stays. | A 5×5 area. |
| `egg-modes` | CR-047 | Every creature an egg hatches takes the combat mode of its first kind: an egg of a rat that stays put and wolves meant to attack hatches wolves that stay put too. | Each kind keeps the mode its egg gives it. |
| `submission-amulet` | — | The Amulet of Submission makes hatched gargoyles graze only if the Avatar carries it: a companion's does nothing. | It counts whoever in the party carries it. |

The last four are the original faults that Nuvie corrects too (docs/NUVIE_DEVIATIONS.md, section 8;
the fifth there, Pickpocket's karma, is `pickpocket-karma`). `explosion-area` and
`submission-amulet` are in FINDINGS.md without a finding number (`---` in `--fixes list`).

**Potions and moonstones in the vortex cube.** The cube's test reads each item's frame, never its
type. A potion's frame is its colour and a moonstone's is its phase, frame for frame (sessions
`potions`, `potions2` and `potionsmix`; docs/GAME_MECHANICS.md, the endgame trigger):

| Frame | Potion | Moonstone (virtue, moongate) |
|---|---|---|
| 0 | orange, awaken | Honesty |
| 1 | red, cure | Compassion |
| 2 | yellow, heal | Valor |
| 3 | green, poison | Justice |
| 4 | blue, sleep | Sacrifice |
| 5 | purple, protection | Honor |
| 6 | black, invisibility | Spirituality |
| 7 | white, x-ray vision | Humility |

Not here:
- **CR-009**: the talk interpreter's read below its stack is harmless in DOS by accident, and the
  port makes it harmless by design, unconditionally (SRC/talkdr.c, gate 3 of 3). Nothing to turn on.
- **CR-008's crash on the host** (the 5 pointers past the table) is also handled unconditionally
  (SRC/u6port.h's FOUNTAIN_WISH). The fix above only changes what an empty wish does.
- **CR-020** (`AddObj` returns nothing, and callers use its value) and **CR-021** (a classless
  creature's possessions read past the table) are host hazards, harmless in DOS. The port handles
  both unconditionally, as DOS behaves. Nothing to turn on.

## Enhancements

Changes to what the original does by design, not faults. They are kept apart from the fixes, so
`--fixes all` does not turn them on. They are also off by default and are recorded and replayed
the same way.

    u6 --enhance moonstone-guard   # or enhance=moonstone-guard in u6port.cfg; --enhance list

| Name | The original | With it |
|---|---|---|
| `moonstone-guard` | Using a moonstone on grass or earth buries it at once ("buried."). From then on, its phase's moongates lead there, and its own moongate stands on it, so the player can lose track of where it is. Burying is not permanent: Get takes it back when both moons are down. | The game asks "Bury the moonstone here?" first (Y or N, as "Save game?" does). N leaves it in the pack: "Not buried." |
| `grouped-finds` | Looking at a body or an open container beside you searches it and lists each object: "a throwing axe, a throwing axe, a throwing axe, …" (throwing weapons come as 6 to 12 separate objects). | Identical items are listed once with their count: "throwing axes (7x), a wooden shield, a leather helm, a chest and 35 gold". The objects still fall onto the tile one by one, as before. |
| `look-tile` | Look describes only the top object of a tile. | After the description, a line lists everything on the tile, top first, repeats grouped: "Here: 35 gold coins, a chest, a leather helm, a wooden shield, throwing axes (7x) and a dead body." |
| `choose-get` | Get takes the top object of the tile. | If the tile holds more than one object, Get shows the top one and the arrow keys step through the others (each on a line of its own, since the message window is narrow). Enter or Space takes the one shown, Esc gives up. |
| `get-list` | As `choose-get`, which leaves the last line of the name shown undrawn until a key is pressed, and offers a table like the things on it. | `choose-get` (which need not be on) with the whole name on screen, and without the objects nobody can take while there is anything else on the tile. Alone, a table is still "Not possible". Fire stays in the list. |
| `click-keys` | Clicking a key in the inventory says "Can't be readied!" | It is the Use command on that key: "Use-key", "On", then point at the door or chest. |
| `bump-doors` | Walking into a closed door only bumps. | A straight step opens it ("Open-oaken door", "opened!") and the next goes through. A locked one is unlocked first if anyone in the party carries its key, bags included; lockpicks are never tried. A magic lock stays shut, and a trap goes off as with Use. |
| `get-to-bag` | Get puts the item in the character's own inventory, whatever is shown. | With the taker's inventory shown and a bag open in it, the item goes into the bag, if it may (Move's rules: no chests, only moonstones in the vortex cube). The weight limit still counts all that is carried. |
| `click-use` | Clicking an item that has no place to be worn or held says "Can't be readied!" | If it has a use, it is the Use command on it: food is eaten, a potion asks who drinks it, a moonstone is buried (or asks first, with `moonstone-guard`). It does all `click-keys` does. What can be readied still is, a torch or a shovel for example. |

A recording holds the names of what it was played with, so a new enhancement is off when an older
recording replays. Changing what an existing one does would break the recordings made with it:
that is why `get-list` is not a change to `choose-get`. Names, not positions, are kept, so adding
to the table (at most 32 in all, RT_FLAG_MAX) does not affect them.

The table is now full. Another flag needs a wider `enhance_on` in the shared runtime.

The last five are in objcmd.c (CmdGet, EnhCanTake, EnhOpenBag, EnhBumpDoor), console.c
(CON_getch's CMD_READY) and npctrack.c (PartyAdvance). Each has a session: `enh-get` (get-list),
`enh-keys` (click-keys), `enh-doors` (bump-doors), `enh-bag` (get-to-bag) and `enh-click`
(click-use). DOS recorded them, and with the enhancement off the port is identical. The same keys
were recorded in the port with it on, the screens looked at, and that run kept as a golden of its
own (`rp.py enhanced`, tests/replay/README.md); `rp.py verify` checks both.

Not here: Martian Dreams' and Savage Empire's `shop-wrap`. Their shops can be made to wrap a price or an amount
by typing a large number. Ultima VI's cannot (all 43 places where a conversation asks for a
number were read, 2026-12-28):
- **The amount:** shops refuse or cut it above 50 to 500, or sell one at a time until the gold
  or the strength runs out; gifts and bets are compared with the gold carried. The scripts read
  a number unsigned, so one typed as negative is a large one.
- **The price:** where a shop multiplies it by the amount, one costs 40 gold at most and it sells
  at most 100 (food: 4 gold, 200), so at most 4,000.
- **What is left:** the number itself wraps at 65,536 as it is typed (65,541 is 5), which gives
  nothing away.

`grouped-finds`, `look-tile` and `choose-get` are in objcmd.c (EnhTileObjs and EnhPrintGrouped; SearchObj, CmdLook, CmdGet).
A name without the game's plural endings gets English's ("axe" to "axes"). Two sessions test them.
Each was recorded in DOS without the enhancements, and the port matches it in all four builds.
Typed through the port's key feeder with the enhancements on (`rp.py port-record OUT NAME
--enhance grouped-finds,look-tile,choose-get`), the run is DOS's up to the first enhanced
message:
- `headless` (dungeon level 2, Mass Kill on a headless, a troll and two cyclopses; the troll's
  body searched, the tile looked at, then Get with two downs takes the leather helm, where DOS
  takes the gold);
- `chestbag` (the chest at (298, 367): Use spills 18 items, Look lists them, Get with four
  downs takes the bag).

The moonstone guard is a few lines in objcmd.c's UseMoonstone, under the same `U6_FIX` guard
(`ENH_MOONSTONE_GUARD`). The `moonstone` session tests it:
- **Off:** DOS buries the stone, `MoonstonePos[3]` becomes (309,379), and the port is identical
  in all four builds.
- **On** (`rp.py port-record OUT moonstone --enhance moonstone-guard`): N leaves
  `MoonstonePos[3]` at its moongate (295,38); Y sets it.
  - The recording carries the name (format 5), and its `--replay` is identical.

## How a fix is built

- **In the shared sources:** each fix is a few lines in SRC under `#ifndef __TURBOC__`, guarded by
  `U6_FIX(FIX_...)` (SRC/u6port.h). Neither DOS build sees them, so:
  - GAME.EXE stays byte-identical to the original (`tools/gate.py check`: 3 of 3);
  - the replay DOS build keeps its size (the same sha1), so every recording stays valid.
- **The registry:** port/sys/fixes.c holds the names (`rt_flags`, in the order of fixes.h's
  bits); the parsing and the list are the shared runtime's (runtime/sys/rtfixes.c).
- **The flags are fixed for the session:** they are set before the game starts and never change
  while it runs.
- **Recordings and replays:**
  - A session played with fixes is recorded with their names (replay.c's format 5).
  - `--replay` of such a recording turns the same fixes on, so it replays exactly.
  - The DOS build reads up to format 4, so DOS cannot replay a session with fixes; it was never
    the original's run.

The sites, as SRC has them (search for `fix (CR-`):

| Fix | Where |
|---|---|
| CR-001 | objcmd.c, UseVortexCube |
| CR-002 | status.c, STAT_DrawInventory's skip loop |
| CR-003 | spell.c, SPELL_CastFromBook and TakeReagents |
| CR-004 | gameloop.c, the fuse in PassTime |
| CR-005 | talkdr.c, OP_RESURRECT |
| CR-006 | object.c, ShowObjects (both lenses) |
| CR-007 | object.c: OBJ_LoadArea and OBJ_LoadDungeon keep the rest (FixKeepRest); OBJ_WriteBlockFile writes it back (FixPutRest); OBJ_DeleteTmpBlocks drops it when a game is restored |
| CR-008 | objcmd.c, UseFountain |
| CR-010 | object.c, OBJ_FindListPos |
| CR-011 | npctrack.c, the AI_CONVERSE/AI_THIEF case |
| CR-012 | objcmd.c, DestroyGargoyleEggs |
| CR-013 | combat.c, __PickWeapon |
| CR-014 | status.c, GetWeight |
| CR-015 | spell.c, FixReagentsCarried and the reagent check of the cast |
| CR-016 | spell.c, Pickpocket |
| CR-017 | talkdr.c, LeaveParty |
| CR-018 | talkdr.c, the start of a conversation (the Seance case) |
| CR-019 | object.c, LoadNewRegions sets FixRegionsLoaded; map.c, MAP_BuildArea (FixRebuildCache) |
| CR-022 | object.c, FixTakeFrom; objcmd.c, CmdDrop (three) and CmdMove (FIX_TAKE) |
| CR-057 | objcmd.c, UseFishingPole |
| explosion-area | objcmd.c, AfterExplosion |
| CR-047 | egg.c, EGG_hatches (the embryo loop) |
| submission-amulet | egg.c, EGG_hatches (the party loop) |

## How they are tested

Each critical and high finding has a test session whose recording was made in DOS (or, for
CR-003's and CR-015's mouse clicks, in the port and replayed in DOS). tests/replay/sessions.toml
lists them.

- **Off (`rp.py port-check`):**
  - every session, the bug sessions included, is identical to DOS: every checkpoint and the
    saved games. With the nine critical fixes, in all four builds (Linux and Windows, gcc and
    clang).
  - With the ten high fixes added (2026-11-28): all 50 sessions in all four builds.
  - With the four Nuvie fixes added (2026-12-01): the four new sessions (fishing, explosion,
    eggmodes, amulet) identical to DOS in win-gcc with the fixes off, each going its own way
    with its fix on (below); all goldens made again (`golden/segslots.json` gained the fishing
    pole tile's 10 driver slots), all 55 sessions verified in win-gcc and win-clang.
- **On (`rp.py port-check --rec R --session S --fixes all`):** the port replays the DOS
  recording with every fix on.
  - The 25 sessions that reach none of the faults (the five Phase 3 sessions among them) are
    still identical to DOS in all four builds, every checkpoint and save: the fixes change
    nothing else.
  - Each bug session goes its own way exactly where its fault is:

| Session | Off (as DOS) | On |
|---|---|---|
| potions | the Codex vanishes for eight potions | the Codex stays |
| invhang | the game hangs | the session ends (it is not a test session: run with port-record) |
| cr003 | `FormationObjs[3]` (DS:EBD8) goes from 00 to FF | Heal's count goes from 99 to 98; DS:EBD8 untouched |
| keg | the stalagmite in the keg's old slot is blown up | the stalagmite stays |
| cr005 | slot E5h (a creature) is raised; NPC 6 stays dead | NPC 6 is raised |
| cr006, cr006b | the beam's node is put on the view's free list (`CellObjNext`) | the free list stays whole |
| cr007 | the saved area files: CC 2771 of 2864, CD 0 of 944, BD 0 of 74 | all 2864, 944 and 74 kept |
| fountain | the empty wish is compared past the table and can grant food | it is not |
| cr010 | the object list is out of order at checkpoint 17; from checkpoint 4 to 9, 3 cells of the object cache miss ship A (CR-019) | it stays in order; the cache equals a fresh rebuild throughout |
| cr011, cr011b | the thief talks; the party keeps its gold (1,236) | no conversation; with gold on each member, 21 coins taken |
| cr012 | the added gargoyle egg stays | both gargoyle eggs go |
| cr013, cr013c | Shamino stands with his empty crossbow; the gargoyle dies at checkpoint 7 | with a boomerang readied too, he throws it; the gargoyle dies at checkpoint 5 |
| cr014, cr014g, cr014h | 51 torches: "Not possible"; with 2,550 gold, `WeightInven` 10,002 and 10 torches "too heavy" | taken; 257, and the 10 torches taken |
| cr015 | Heal cast with no reagents after paging | "No Reagents." (with reagents, cr015b, the cast succeeds as in DOS) |
| cr016 | karma 2 to 253 | karma 0 |
| cr017 | Active stays 3 past the party | Active 3 to 2 |
| cr018 | "You see us" (Dupre's script) | "You see a rotund man in monk's robes." |
| cr022 | the lit torch goes out; the stack 4 to 3 | the stack 4 to 2; the lit torch stays |
| fishing | "You need to stand next to water." three times | "Didn't get a fish.", "Got it!" (a fish in the pack), then "Didn't get a fish." (one fish an hour) |
| explosion | keg A blows up; keg B, 2 rows south of it, stays | keg B blows up with it |
| eggmodes | `NPCMode` of the rat and both wolves (E0h to E2h) 0Eh, all stay put | the wolves 08h (assault) |
| amulet | the two gargoyles (E0h, E1h) 08h, they attack | 0Ch (graze) |

The scratch checks that read those values from the dumps are described in the session comments.
