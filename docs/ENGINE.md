# Engine breakdown: Ultima VI: The False Prophet (MS-DOS, version 4.5)

How the program works as a piece of software: the build, boot, the loops and their timing,
memory, the world, drawing, input, sound, files, conversations, the actors' AI, the random
numbers and the platform. The subject is `GAME.EXE`, the game proper, whose readable C is in
`SRC/` and rebuilds byte for byte with Turbo C 2.0, MASM 3.0 and TLINK
([../README.md](../README.md), "Verified with the real compiler"). The two other decompiled
programs, `U.EXE` (menu, introduction, character creation) and `END.EXE` (the ending), appear
where they hand over to or from the game; their own notes are
[../SRC_U/DECOMP.md](../SRC_U/DECOMP.md) and [../SRC_END/DECOMP.md](../SRC_END/DECOMP.md).

The rules of the game (formulas, odds, the quest) are in [MECHANICS.md](MECHANICS.md) and are
linked, not repeated. The bugs are in [../FINDINGS.md](../FINDINGS.md). The OSI support
library, the MCGA graphics driver and `U.EXE`'s library and driver are documented in detail,
from the port's side, in [port/OSILIB.md](port/OSILIB.md),
[port/MCGA_DRIVER.md](port/MCGA_DRIVER.md), [port/U_OSILIB.md](port/U_OSILIB.md) and
[port/U_DRIVER.md](port/U_DRIVER.md). What is not decompiled yet is in
[REMAINING.md](REMAINING.md). The lessons are in
[LESSONS-DECOMPILATION.md](LESSONS-DECOMPILATION.md) and [LESSONS-PORT.md](LESSONS-PORT.md).

**Nothing in this document was checked in the running DOS game.** Everything is read from the
source and its comments. What the repository's own docs report as run: the three programs
rebuild identical to the originals ([../README.md](../README.md)); the native port runs the
same C, and its C drivers and C OSI library were compared with the original machine code run
in an emulator (unicorn), the AdLib driver also against a DOSBox capture of the original
([LESSONS-PORT.md](LESSONS-PORT.md) sections 3 and 7, [port/PORT.md](port/PORT.md) "Tests").

Conventions:
- A citation is `file.c` `Function`, with the original address from the comment in front of
  the definition where it helps (`gameloop.c` `GameLoop` C_0A33_1CB4: segment 0A33, offset
  1CB4 of the original image). A global's comment gives its DS offset (`gamestat.c`
  `KARMA` /*2C52*/). `tools/rename_map.json` maps the readable names back to the old
  placeholders. `music.c` and `disk.c` tag their functions `MUS_xxxx` and `DISK_xxxx`, which
  look like offsets inside the module **(inferred)**.
- **(inferred)** marks a conclusion drawn from the code but not stated in it or in the
  repository's docs. **(outside knowledge)** marks a claim that rests on facts outside this
  repository; it is rare.
- Hex numbers are written as in the source (`0x100`, or `100h` in assembly).
- An "actor" is an object 0x00..0xFF (people, monsters, vehicles; object 1 is the Avatar), as
  in [MECHANICS.md](MECHANICS.md).

---

## 1. Program structure & build

### The programs and how they chain

| program | source | role | hands over to |
|---|---|---|---|
| `ULTIMA6.EXE` | none (a small Microsoft C program, [REMAINING.md](REMAINING.md)) | launcher | `U.EXE` ([LESSONS-PORT.md](LESSONS-PORT.md) section 4) |
| `U.EXE` | `SRC_U/` | main menu, introduction, the gypsy's character creation, transfer from Ultima IV/V, credits | `GAME.EXE`: `SRC_U/credits.c` `StartGame` C_0676_0699 ends in `execl("game.exe", "", gameArgs, 0)` |
| `GAME.EXE` | `SRC/` | the game | `END.EXE` (`main.c` `LaunchEndGame`), or `ULTIMA6.EXE` when the save holds no character (`main.c` `main`), or DOS |
| `END.EXE` | `SRC_END/` | the ending, with the time taken | (exits) |

Every hand-over is an `execl` that replaces the running program. The configuration travels
on the command line: `main.c` `BuildConfigString` C_0903_09BB writes the same letters as
CONFIG.U6 (adapter, `M`/`K` for mouse or keyboard, music card, and the port for AdLib and
CMS). `END.EXE` also gets the years, months and days since 4-7-161 as three more arguments
(`LaunchEndGame` C_0903_0A1E). `U.EXE` appends a `$` to the arguments for Tandy
(`StartGame`), which `GAME.EXE` reads as `GrDriverOption` (section 15). The save file is the
other channel: `U.EXE` writes the new Avatar straight into `savegame\objlist`
(`SRC_U/chargen.c` `WriteNewCharacter` C_0406_0006, section 9).

The progress card counts 525 functions in `GAME.EXE`, 151 in `U.EXE` and 27 in `END.EXE`,
all matched ([progress.json](progress.json)).

### Build chain (GAME.EXE)

| step | tool | what | evidence |
|---|---|---|---|
| OSI library | MASM 3.0 (TASM 2.0 named for OSI_FILE and MOUSE), TLIB | 13 objects, the five SOUND modules into `OSISND.LIB` | `SRC/OSILIB/doit.bat`, `tools/dosbuild.py` `OSILIB_STEPS` |
| compile | Turbo C 2.0 `tcc -d -mm -p -c -Z -O` | medium model (far code, near data), pascal calling convention | `SRC/MAKEFILE` `.c.obj` rule |
| compile, 3 files | `tcc -d -mh -p -c -Z -O` | `padding.c`, `monsdata.c`, `msgs.c` in the huge model: each gets its own far data segment | `SRC/MAKEFILE` |
| link | TLINK | `tlink padding monsdata msgs c0m @u6.lnk,game.exe,,CM` | `SRC/MAKEFILE`, `SRC/u6.lnk` |
| compare | `tools/dosbuild.py` | the linked EXE (before EXEPACK) against the original, unpacked by `tools/exepack.py`: load image, relocations, CS:IP, SS:SP | `tools/dosbuild.py` docstring |

The DOS tools run in a headless DOSBox. MASM 3.0 stands in for TASM: the six instructions TASM
encodes in the short sign-extended form are written as `db` in `OSI_FILE.ASM` and `MOUSE.ASM`
([../README.md](../README.md), [LESSONS-DECOMPILATION.md](LESSONS-DECOMPILATION.md) section 4).
The original `GAME.EXE` is EXEPACKed; the MAKEFILE's `all` target runs `exepack` and `unp` on
the result.

`U.EXE` and `END.EXE` are cdecl (`tcc -mm -c -O -G`), Origin's OSI library C without `-O`
([../SRC_U/DECOMP.md](../SRC_U/DECOMP.md)).

### Segments and modules

The link order is `SRC/u6.lnk`. Each C file is one code segment; the segment in the table is
the one in its functions' addresses. The README has the old `seg_XXXX.c` name of each file.

| # | module | segment | role |
|---|---|---|---|
| 1 | `main.c` | 0903 | `main`, configuration, the bump allocator, `LoadFile`, the file error handler, palette, launching END.EXE / ULTIMA6.EXE |
| 2 | `OSILIB/OSI_FILE.ASM` | (`_TEXT`) | OSI file layer: open, read, write, rename, error protocol |
| 3 | `gameloop.c` | 0A33 | `GameLoop`, `PassTime` (the world clock), the display tick, terrain damage, solo/party mode |
| 4 | `console.c` | 0C9C | text windows, `CON_printf`, key and mouse input, load / save / restore |
| 5 | `map.c` | 101C | map chunks, the 40x40 area, party relocation (teleport, ladders, moongates, resurrection) |
| 6 | `visible.c` | 1100 | line of sight and light (`VIS_UpdateView`) |
| 7 | `object.c` | 1184 | the object list, area files, display stacks of the 11x11 view |
| 8 | `SEG_155X.ASM` | - | one data byte (`PartyListTop`) and an empty code segment |
| 9 | `status.c` | 155D | status panel, equipment, weights, Ready/Unready |
| 10 | `talk.c`, `talkdr.c` | 16E1, 1703 | conversation entry and the script interpreter |
| 11 | `spell.c` | 1944 | spell tables, the spellbook, `SPELL_Execute` |
| 12 | `npctrack.c` | 1E0F | movement, the turn scheduler, schedules, path finding, AI dispatch |
| 13 | `combat.c`, `objcmd.c` | 2337, 27A1 | combat and combat AI; look, drop, get, move, use |
| 14 | `egg.c`, `music.c` | 2E2D, 2F1A | creature generation; speaker effects, ambient sounds, music driver |
| 15 | `gfx.c` | 2FC1 | graphics driver loading, missiles, explosions, sky bar, portraits, peer map |
| 16 | `gamestat.c` | (data, DS 2C4A) | the saved state block |
| 17 | `OSILIB/KBD.ASM` | 31FA | `KBD_GetKey` |
| 18 | `rest.c`, `disk.c` | 3200, 32C3 | rest and hull repair; floppy disks |
| 19 | `OSILIB` INFLATE, MOUSE, LOW, DELAY, DELAY2, RAND | 32FD, 332B, 3360-3368, 33BB, 33C2, 33C5-33CA | LZW, mouse, drives and init, timer, busy delays, random numbers |
| 20 | `OSILIB/OSISND.LIB` | 33CD-33E3 | PC speaker primitives (SOUND1-5) |
| 21 | `BSS.ASM` | (DS) | every module's uninitialised data, laid out by hand |
| - | `padding.c`, `monsdata.c`, `msgs.c` | far data 351E, 3522, 356A | 12 padding bytes, monster tables, far message strings |

`padding.c` is "only there to reproduce the layout of the original executable" (its comment).
`OSILIB/seg_33E3.c` holds a C `OSI_playNote` that the build does not use: the assembly version
in `SOUND5.ASM` is the one in `OSISND.LIB` (its comment; [../FINDINGS.md](../FINDINGS.md)
"Data layout quirks").

### The readable source

The C on `main` is the readable version: functions, globals, locals and constants are named,
and every renamed definition keeps its old address in a comment. `tools/verify.py` proves a
rename pass by comparing the preprocessed token streams before and after, and the real rebuild
is the final check ([../README.md](../README.md) "Readable version",
[LESSONS-DECOMPILATION.md](LESSONS-DECOMPILATION.md) section 8). `SRC/portable.h` holds the
macros that expand to the original tokens under Turbo C and to fixed-width types on the
port's compilers ([LESSONS-PORT.md](LESSONS-PORT.md) section 1).

---

## 2. Boot & initialization

### `main.c` `main` (C_0903_0C5E)

| step | code | what it does |
|---|---|---|
| 1 | `OSI_randomize(OSI_timeSeed())` | seed the random generator from the DOS time (section 14) |
| 2 | `cfg_parse` on CONFIG.U6, then on each `argv[i]` | 6 bytes of CONFIG.U6, then the command line, so arguments win |
| 3 | `farcoreleft()`, `farmalloc` | take the whole far heap as one block; `Mem_BP`/`Mem_Remain` start the bump allocator (section 13). No memory: straight to the video reset and `exit(0)` |
| 4 | `DISK_init` | DOS version, drive types, the Game disk assumed in the current drive (section 15) |
| 5 | `OSI_lowInit`, `OSI_delay_init` | new int 24h and int 23h handlers, `CpuSpeed` measured; int 1Ch hooked for the tick counter (section 3) |
| 6 | `OSI_ErrorHandler.f = FileErrorHandler` | the game's file error handler (section 9) |
| 7 | if `MouseOn`: scanline tables, pointer shapes, `MOUSE_INIT` | `Screen` and `MapSurface` describe the screen and the map back buffer for the mouse code, per adapter |
| 8 | `InitGraphicsDriver(GrAdapter)` | load and start `U6xxx.DRV` (section 6) |
| 9 | `MUS_InitDriver(MusicAdapter, MusicPort)` | load and start the music driver, if any (section 8) |
| 10 | `LoadPalette`, font `U6.CH` | VGA: `u6pal` sent to the DAC; others: the driver's palette |
| 11 | text windows, `ShowMainScreen` | `TextWindows[0]` whole screen, `paper.bmp` drawn, then `[1]` status panel and `[3]` message area |
| 12 | `__MemAlloc` of the tables | tile and type tables, `ScratchBuf`, schedules, the far actor arrays, `ChunkIndexBuf`, `TalkBuf` |
| 13 | `OBJ_InitLists`, `InitGraphicsData` | free lists of objects; the rest of the far heap to the graphics driver, then `animdata` and `tileflag` |
| 14 | command icons | the nine command buttons and the combat button drawn at y = 176 |
| 15 | `MAP_InitChunkCache`, `GAME_Load` | load the saved game and the map around the party (section 9) |
| 16 | `AvatarPortrait == 0` | no character yet: "You must first create or transfer a character.", a key, then `execl("ultima6.exe", ...)` |
| 17 | `InitNPCTracker`, `PassTime(0)` | no actor with DEX 0, actor 0 out of schedule modes; light, sky and moongates refreshed |
| 18 | `COMBAT_begin` or `MUS_PlayAreaSong` | as the save left it |
| 19 | `GameLoop()` | until the player confirms exit to DOS |
| 20 | exit | music stopped, `.tmp` area files deleted (`OBJ_DeleteTmpBlocks`), int 1Ch restored, video reset, `exit(0)` |

Exiting deletes the `.tmp` files, so leaving without saving drops everything since the last
save (section 9).

### Configuration letters (`main.c` `cfg_parse` C_0903_0B46)

| letter | meaning |
|---|---|
| `V` `E` `T` `C` `H` | `GrAdapter` 0..4: VGA/MCGA, EGA, Tandy, CGA, Hercules |
| `M` `K` | mouse on / keyboard only |
| `N` `A` `X` `Y` `R` `Z` `I` | `MusicAdapter` 0..6: none, AdLib, CMS, Tandy, Roland, Covox, Innovation |
| a hex port after `A`, `X`, `Z`, `I` | `MusicPort` (`ParseHexPort`); defaults 388h, 220h, 220h, 280h |
| `$` | `GrDriverOption = 1`, added to the graphics driver's init parameter (section 15) |

There is no hardware detection in `GAME.EXE`: the adapters are what CONFIG.U6 and the
arguments say.

---

## 3. Main loop & timing

### Loop structure

```
main
 `-- GameLoop                        gameloop.c, C_0A33_1CB4
      repeat
        RefreshStatus
        ch = CON_getch()            waits for a key or click; animates while waiting
        translate letters (A C T L G D M U R B, Ctrl-S) into CMD_xxx
        '0'..'9'                    party mode / solo mode
        switch(ch)                  run the command (below)
        end of turn:
          DiskFullChoice 'R' -> GAME_Restore, 'G' -> GAME_Save
          RunNPCTurns()             every other actor acts; game time passes here
          ProcessEruption()
          prompt "Name:"
      until ch == 0x12D             exit confirmed
```

### Command dispatch

`GameLoop` handles a few commands itself and dispatches the rest:

| input | handler |
|---|---|
| direction (`CMD_DIRECTION`) | `npctrack.c` `PartyAdvance(AdvanceDir)` |
| Attack | `combat.c` `COMBAT_attack` |
| Begin/Break combat | `COMBAT_begin` / `COMBAT_breakOff` |
| Cast | `spell.c` `CMD_CastSpell` |
| Talk, Look, Get, Drop, Move, Use | set `PendingCommand`, wait for `CMD_TARGET`, then `TALK_talkTo`, `CmdLook`, `CmdGet`, `CmdDrop`, `CmdMove`, `CmdUse` (`objcmd.c`) |
| Rest | `rest.c` `REST_Command` |
| Ctrl-S / Ctrl-R | `GAME_Save` / `GAME_Restore` after a Y/N question |
| Space, Esc, pass | `MovePts` of the active member set to 0; a raft or balloon drifts with the wind |
| Ctrl-Z, Ctrl-H, Ctrl-V, Alt-P | sound on/off, help on/off, version string, resend the VGA palette |
| Ctrl-E, Ctrl-Q, Alt-X | "exit to DOS?" |
| Alt + keypad 213, 214, 215 | debug: karma/time/position line and the peer map; go to a hex x, y, z; one hour passes (section 15) |

Commands that need a target set `SelectMode`, `AimX`/`AimY` (the cursor starts at the centre
of the 11x11 window) and `SelectRange` (7, or -1 for "direction only").

### What drives time

Game time advances only inside `RunNPCTurns` (`npctrack.c` C_1E0F_4E0A) and in fixed jumps
(rest, repair, inns, the debug key). The scheduler picks the eligible actor with the highest
`MovePts/DEXTE` and lets it act through `NPC_TakeTurn`; when nobody has points left, every
actor gets its DEX in points and `PassTime(1)` runs one game minute. It returns when the
actor whose turn it is has `AI_COMMAND`, the mode of the player-controlled member, and makes
that member active. The rules (who is eligible, the costs, the minute) are in
[MECHANICS.md](MECHANICS.md) "Game time vs. real time" and "Turn order". Before the loop,
`RunNPCTurns` runs `CheckActiveMember`, `ComputeCombatGeometry` and `PTH_SearchPaths`
(section 11).

`PassTime(minutes)` (`gameloop.c` C_0A33_1355) is the only clock: spell timers, burning
torches, status wear-off, poison, the calendar rollover, hourly schedules, magic
regeneration, bells, the moons and moongates, wind and light, then the date line
([MECHANICS.md](MECHANICS.md) "Time").

### Real time: the display tick

The world does not move in real time, but the screen does. Every waiting loop calls
`gameloop.c` `DisplayTick` C_0A33_0CBC: recompute the view if `VisibilityDirty`, then (when
`MapAnimEnabled`) animate tiles and actors (`AnimateTilesAndActors`), redraw the map window
(`DrawMapWindow(1)`) and play the ambient sounds (`music.c` `MUS_PlayAmbient`), and shake the
screen for a cyclops. `DisplayTick` is called from about fifty places: the prompt, missile and
spell animations, rest, conversations, party movement between places.

The key wait is `console.c` `CON_prompt` C_0C9C_0E6E: one poll of `KBD_GetKey`; with no key it
draws one frame of the animated cursor, sets `IdleAnimTick`, and runs `DisplayTick` and
`PaletteAnimation` (or only `OSI_delay(1)` when `AnimateAtPrompt` is off).

### The frame limiter

`OSILIB/DELAY.ASM` hooks int 1Ch (18.2 times a second) with a handler that increments the
word `D_305A`. `OSI_delay(n)` spins until the counter reaches n and then clears it, so it waits
for n ticks counted from the end of the previous call and returns at once when the game was
slower than that ([port/OSILIB.md](port/OSILIB.md) "OSI_delay(n)"). `MUS_PlayAmbient` ends with
`OSI_delay(1)`, so each display tick lasts at least one timer tick **(inferred:** the map
animation runs at most at 18.2 frames a second, and slower when a frame takes longer**)**. The
only other `OSI_delay` with an argument above 1 is `OSI_delay(30)` in `npctrack.c` (after the
party's death).

Animation rates are fractions of that tick: `AnimFrameCounter` steps once per
`AnimateTilesAndActors`; animated tiles show `AnimFirstFrame + ((counter & mask) >> shift)`
from `animdata`, the driver's own tile animation (`GR_ANIMATE_TILES`) runs every second tick,
clocks tick down every 4th and bells every 16th (`music.c` `MUS_PlayAmbient`). Time Stop
(`SpellFx[14]`) freezes `AnimateTilesAndActors` and `PaletteAnimation`.

### CPU-speed dependence

- The map animation and the cursor are tied to the timer tick, not to the CPU (above).
- The PC speaker effects use busy loops calibrated by `CpuSpeed`, which `LOW.ASM`
  `measureCpuSpeed` sets at start-up by counting loop iterations during one tick
  (`CpuSpeed = count * 18 / 750`). `OSI_sDelay` and the noise and waved-note routines are
  written in those units ([port/OSILIB.md](port/OSILIB.md) "Busy delay loops"). That
  port doc notes that the MUL/DIV overflows (a divide error) on machines doing more than
  about 2.7 million iterations a tick.
- Nothing else waits on the CPU: the turn structure needs no delays.

---

## 4. Core data structures & memory layout

### The object table

All objects, actors included, live in parallel arrays indexed by an object number
(`object.c` header, `u6.h`). The arrays are in the near data segment, 0xC00 entries each
(`BSS.ASM`).

| array | DS | size | contents |
|---|---|---|---|
| `ObjStatus[]` | A0AB | 0xC00 bytes | bits: 0x01 OWNED ("ok to take"), 0x02 INVISIBLE, 0x04 CHARMED, 0x18 coordinate use, 0x20 LOCAL, 0x40 CURSED / MUTANT / HATCHED by context, 0x80 LIT |
| `ObjPos[]` | 6828 | 3 x 0xC00 | `struct coord`: x in bits 0-9, y in bits 10-19, z in bits 20-23; or the owner's object number when not on the map |
| `ObjShapeType[]` | 3548 | 2 x 0xC00 | type in bits 0-9, frame in bits 10-15 (`GetType`, `GetFrame`) |
| `Amount[]` | 4EE4 | 2 x 0xC00 | quantity (low byte) and quality (high byte) |
| `Link[]` | BDDA | 2 x 0xC00 | next object in the single chain of loaded objects |

The coordinate-use field of `ObjStatus` says how to read `ObjPos`: `LOCXYZ` 0 (on the map),
`CONTAINED` 8 (in a container), `INVEN` 0x10 (carried by an actor), `EQUIP` 0x18 (equipped)
(`u6.h`). An object with `ObjShapeType` 0 is a free slot.

Object numbers are partitioned (`object.c` header):

| range | use |
|---|---|
| 0x000-0x0DF | fixed NPCs (0 is the vehicle slot when the party is aboard, 1 the Avatar) |
| 0x0E0-0x0FF | temporary monsters, with their own free list (`FreeMonsterHead`) |
| 0x100 | head of the chain, never a real object |
| 0x101-0xBFF | ordinary objects (free list `FreeObjHead`) |

`Link[]` chains every loaded object into **one** singly linked list starting at
`Link[0x100]`. Map objects are sorted by (y, x); the contents of an actor or container follow
their owner immediately in the chain (its "subtree"). `MapObjPtr[40][40]` caches, for each
square of the loaded area, the first chain entry at that square, so that `FindLoc` and
`OBJ_FindListPos` (C_1184_02FA) need not walk the whole list. The iterators
`FindLoc/NextLoc`, `FindInv/NextInv`, `FindInvType/NextInvType` and `SearchArea/NextArea`
keep their state in globals (`LocCursor`, `InvCursor`, `AreaCursor`), so they cannot be nested
**(inferred** from the single set of state variables**)**.

Multi-tile creatures (silver serpent, dragon, hydra, two-tile monsters, the ship) are several
objects moved together (`OBJ_MoveCreatureParts`, `OBJ_MoveSerpentBody`). Tiles flagged
`TILE_DOUBLE_WIDTH` or `TILE_DOUBLE_HEIGHT` also cover the square to the left or above
(`u6.h`).

### Actor arrays

Actors have more state, 0x100 entries each. Some arrays are near, some are far pointers into
the far heap (`u6.h`, `main.c`):

| near (DGROUP) | far (allocated in `main`) |
|---|---|
| `NPCStatus` (PROTECTED, PARALYZED, ASLEEP, POISONED, DEAD, alignment 0x60, PLRCONTROL 0x80), `STREN`, `DEXTE`, `INTEL`, `HitPoints`, `MAGIC`, `MovePts` (signed), `ExpPoints` (words), `TalkFlags` | `NPCMode`, `NPCComMode`, `SchedIndex`, `Leader`, `NPCFlag` (direction, hurt, dragged under, walking), `OrigShapeType` (words), `Level`, `PathData` (8 path slots of 32 bytes) |

`Party[]` (16 bytes), `PartySize`, `Names[16][14]` and `Active` describe the party. When
`Active == PartySize` the party is in a vehicle (`IN_VEHICLE`, `u6.h`) and the members are
taken off the map into actor 0's inventory (`GAME_Load`, `GAME_Save`).

`NPCMode` is the AI state (section 11). `Leader[]` changes meaning with the mode: leader or
target in combat modes, path slot in path modes, furniture kind in `AI_SEEKOBJ`
([../FINDINGS.md](../FINDINGS.md) "How the game works").

### The saved state block

`gamestat.c` holds every scalar that is saved: from `IsOnQuest` (DS 2C4A) to `GameStateEnd`
(2CCC, excluded), read and written as one block (`GAME_Load`, `GAME_Save`). It holds the clock
and calendar, karma, wind, the active member, ambient light, the party position
(`MapX`/`MapY`/`MapZ`), the 16 spell timers `SpellFx[]`, the moonstone positions, the powder
keg fuse, the path slots' owners, combat and solo mode, the default command, the moons, and the
Avatar's sex and portrait. Its comment warns that "the order and the sizes of these variables
must not change". The port keeps it as a packed block for the same reason
([port/PORT.md](port/PORT.md) "How it is put together").

### The 40x40 area and the 11x11 view

Most per-square data covers only the 40x40 squares around the party, aligned on 8: origin
`AreaX = (MapX - 0x10) & 0x3F8` (and the same for y; `map.c` `MAP_BuildArea` C_101C_0306).

| array | size | contents |
|---|---|---|
| `AreaTiles[40][40]` | bytes | ground tiles of the area, from the chunks (section 5) |
| `AreaFlags[40][40]` | bytes | what objects do to sight on each square (`visible.c` header) |
| `AreaLight[40][40]` | bytes | light 0..4 |
| `MapObjPtr[40][40]` | words | first object of the chain on each square |
| `Tile_11x11[11][11]` | words | ground tile shown in each view cell, after visibility |
| `Obj_11x11[11][11]`, `CellObjNext[]`, `CellObjTile[]` | | display stacks of the view cells (section 6) |

The view's top left inside the area is `ViewX = (MapX - AreaX - 5) & 0x1F`.

### Memory map

| region | what |
|---|---|
| DGROUP (near data) | C0M's and the libraries' data, each module's `_DATA` in link order, then `BSS.ASM`. The object table alone takes 0x7800 bytes (30 KB). The last BSS variable, `DosVerMinor`, sits at DS:ECC9 |
| far data segments 351E, 3522, 356A | `padding.c`, `monsdata.c` (monster class tables), `msgs.c` (message strings) |
| far heap | everything else, handed out by `__MemAlloc` (section 13) |

Moving the monster tables and the messages into far segments keeps them out of DGROUP
**(inferred:** the near data already reaches 0xECCA of the 64 KB segment**)**.

---

## 5. World representation

### Levels

| `MapZ` | size | chunk indexes | coordinate mask |
|---|---|---|---|
| 0, the surface | 1024 x 1024 tiles | 8 x 8 superchunks of 16 x 16 chunks; a 2x2 window of superchunks is loaded | 0x3FF |
| 1..4, the underworld levels | 256 x 256 | 32 x 32 chunks, loaded whole | 0xFF |
| 5, the gargoyle land | 256 x 256 | as above | 0xFF |

(`map.c` header and `MapCoordMask`; z 5 is the gargoyle land, [../FINDINGS.md](../FINDINGS.md).)
Coordinates wrap at the mask (`RunNPCTurns`, `MAP_BuildArea`): the world is a torus
**(inferred** from the masked differences**)**.

### Ground tiles: `map` and `chunks`

- **chunks**: blocks of 8 x 8 tiles, 64 bytes each, one byte a tile, addressed by a 12-bit
  index (`map.c` `cacheChunk` reads 0x40 bytes at `index << 6`).
- **map**: the chunk indexes, packed two per three bytes. The surface is 64 superchunks of
  0x180 bytes at file offsets 0x0000-0x5FFF; levels 1..5 are 0x600 bytes each at
  `0x6000 + (z - 1) * 0x600` (the diagram in `map.c` above `MAP_LoadChunkIndexes`).

`MAP_LoadChunkIndexes` C_101C_00D7 keeps `ChunkIndexBuf` (0x600 bytes) filled: a whole level
underground, or on the surface a 2x2 window of superchunks that moves only when the party
leaves it. `MAP_BuildArea` rebuilds `AreaTiles` from 5 x 5 chunks whenever the area origin
changes, through `cacheChunk`: a 16-entry LRU cache of chunks (`ChunkCache`,
`ChunkCacheIdx`, `ChunkCacheAge`). Rebuilding also re-places actors missing from
`MapObjPtr`, purges far temporary objects (`OBJ_PurgeFarLocals`) and hatches eggs
(`EGG_hatchArea`, [MECHANICS.md](MECHANICS.md) "Eggs").

### Objects: the area files

Only part of the world's objects is in memory (`object.c` header, `LoadNewRegions`
C_1184_3176):

- on the surface, the 2x2 window of 128 x 128 "areas" around the party (8 x 8 areas in all,
  ids `row * 8 + column`), held in `LoadedAreas[4]`;
- underground, the current level.

Each area is a file `savegame\objblkXY` (X = `'A'` + column, Y = `'A'` + row); level z is
`objblk` + (`'A'` + z - 1) + `i` (`object.c` header, `OBJ_DeleteTmpBlocks`). When the window
moves, the areas left behind are serialised and written to `.tmp` copies
(`OBJ_UnloadArea`, `OBJ_UnloadDungeon`), and the new ones are read from the `.tmp` copy if one
exists, else from the saved file (`OBJ_LoadArea`). NPC inventories are saved with the area
where the NPC stands and re-attached after loading (`OBJ_RelinkHeldItems`). The format and
the save scheme are in section 9.

The actors themselves (0x00..0xFF) are never unloaded: their arrays are saved whole in
`objlist`. Actors outside the 40x40 area simply lose their turns (`RunNPCTurns`), and path
followers out there are teleported to their schedule spot (`TeleportToSchedule`).

### Terrain and tile properties

`tileflag` gives four tables, loaded in `main.c` `InitGraphicsData`: `TerrainType[0x800]`
(wet, impassable, wall, damaging, wall-side bits; the upper nibble is a movement cost on ground
tiles), `TileFlag[0x800]` (light level, opaque, window, foreground, blocks missiles, double
height, double width), `TypeWeight[0x400]` and `TileFlag2[0x800]` (warm, supporting,
breakthrough, "generic", ignore, background, article). `basetile` maps each object type to its
first tile (`BaseTile[0x400]`, `GAME_Load`). An object's tile is
`BaseTile[type] + frame` (`TILE_FRAME`). The flag names are in `u6.h`; ground tiles are 0x00
to 0xFF (one byte in a chunk), object tiles go up to 0x7FF.

---

## 6. Rendering

### Graphics drivers

The game draws only through a loadable driver (`gfx.c` `InitGraphicsDriver` C_2FC1_000A):

| `GrAdapter` | file | init parameter (`GrDriverParam`) |
|---|---|---|
| 0 VGA/MCGA | `U6MCGA.DRV` | 13h (BIOS mode) |
| 1 EGA | `U6EGA.DRV` | 0Dh |
| 2 Tandy | `U6TANDY.DRV` | 09h |
| 3 CGA | `U6CGA.DRV` | B800h (video segment) |
| 4 Hercules | `U6CGA.DRV` | B000h |

The driver is LZW-compressed, loaded into the far heap with `LoadFile`, and called through a
far pointer `GrDriver` whose offset word is patched with the entry number before each call
(`gr.h`, the `GR_xxx` macros). `GR_INIT` returns a `struct tGr` that holds the font, the text
colours, flags (`xorMode`, `animOn`, `toBackBuffer`) and callbacks the game fills in:
`DISK_confirm`, `LoadFileGr`, `OSI_open`, `OSI_read`, `OSI_close`. The driver therefore loads
its own tile files through the game's file layer. `InitGraphicsData` then gives it all the
remaining far memory (`GR_INIT_MEMORY`); `pDriverMem == 0` means it did not fit, and the game
exits.

| entry | macro | use |
|---|---|---|
| 00h, 03h | `GR_INIT`, `GR_SHUTDOWN` | start; restore the video mode before exit or exec |
| 06h, 09h, 12h, 15h | colour, pixel, fill, vertical scroll | text console, clock hands, static |
| 18h, 1Eh | pixmap, 8x8 character | full-screen bitmaps and portraits; text |
| 24h, 27h | palette set-up and cycling | non-VGA adapters |
| 2Ah | `GR_INIT_MEMORY` | hand over memory; the driver loads the tiles |
| 2Dh, 42h | tile to screen, tile to back buffer | |
| 33h, 36h, 39h | define a rotated sprite, draw it, save the background under it | missiles |
| 3Fh, 4Bh | `GR_ANIMATE_TILES`, `GR_SET_ANIM_FRAME` | tile animation |
| 45h, 48h | back buffer to screen, the same with a dissolve | the map window |
| 4Eh | `GR_CODEX_EFFECT` | when the Codex vanishes |
| 0Ch, 0Fh, 30h | pointer background save/restore, pointer draw | called by the OSI mouse code |

Only the MCGA driver is reverse-engineered in full: entries, formats (MAPTILES.VGA,
OBJTILES.VGA, MASKTYPE.VGA, TILEINDX.VGA, ANIMMASK.VGA, U6.CH, pixmaps, pointer shapes) and
its C version in [port/MCGA_DRIVER.md](port/MCGA_DRIVER.md). The others are known only
through this interface ([REMAINING.md](REMAINING.md)).

### Screen layout (320 x 200)

| area | where | code |
|---|---|---|
| map window | screen 8..167 x 8..167 (11 x 11 cells of 16 x 16 pixels, framed) | `DrawMapWindow` |
| sky bar | a 136 x 16 strip copied to screen (176, 6) | `gfx.c` `DrawSkyBar` C_2FC1_19C5 |
| status panel | text window columns 22..38, rows 1..12 (`TextWindows[1]`) | `status.c` |
| message area | columns 22..38, rows 14..23 (`TextWindows[3]`), word wrap, scroll | `console.c` |
| command icons | nine buttons from x 8, plus the combat button at (152, 176), y 176 | `main.c` `main` |
| background | `paper.bmp` | `ShowMainScreen` |

Text is a 40 x 25 grid of 8x8 characters (`TextWindows[0]` is 0..39 x 0..24).

### The map window pipeline

1. **Visibility**, `visible.c` `VIS_UpdateView` C_1100_0306, when `VisibilityDirty` is set.
   It clears the flags and light of the central 24 x 24 squares of the area, marks what each
   object there does to sight (window, opaque, background, wall) and its light level, then
   runs a breadth-first flood fill (`VIS_FloodFill`, a 256-entry ring queue `VisQueueX/Y`)
   from the party's square and, when it is not full daylight, from every visible light source,
   accumulating `AreaLight`. Cells never reached become `TIL_HIDDEN`, reached but unlit ones
   `TIL_DARKNESS`, and a wall seen from one side only is replaced by a variant showing only its
   visible faces. X-ray mode skips all this. The light rules are in
   [MECHANICS.md](MECHANICS.md) "Day, night and light".
2. **Display stacks**, `object.c` `ShowObjects` C_1184_36C2: for each object within 5 squares
   of the party (`SearchArea`), `ShowObject` adds its tile to the stack of its view cell
   (`Obj_11x11[y][x]` -> `CellObjNext[]` nodes holding `CellObjTile[]`). Background tiles
   replace the ground tile; non-foreground tiles go to the bottom; foreground tiles go above;
   darkness goes last (with infravision, warm tiles stay visible). Hidden cells show nothing,
   and eggs are never shown (`ShowObject` comment). The same pass registers the ambient sound
   sources, starts musicians' tunes and volcano eruptions.
3. **Compose**, `gameloop.c` `DrawMapWindow` C_0A33_09CE: each cell's ground tile, then its
   stack, into the back buffer (`GR_PUT_TILE`), clock hands on clock tiles, 100 random XOR
   pixels for `SpellFx[13]` (the Negate Magic / storm cloak static). With `showOnScreen`: the
   target cursor, the frame tiles, the mouse pointer drawn into the back buffer, then
   `GR_COPY_TO_SCREEN(8, 8, 167, 167, 8, 8)` (or the dissolve `GR_FADE_TO_SCREEN` once, when
   `ScreenFade` is set).

The back buffer is `ScratchBuf`: 0x7900 bytes, 176 x 176 pixels, whose inner 160 x 160 is
what `MapSurface` describes (`main.c`: the VGA scanlines start at offset 0x588 = 8 x 176 + 8).
The cells are drawn at 0..175, so the outer ring of cells is half hidden under the frame
**(inferred** from the copy rectangle**)**.

### Other drawing

- **Missiles and explosions** (`gfx.c` `Missiles` C_2FC1_042D): up to 16 sprites moving along
  Bresenham lines, rotated, with collision, sound and a list of actors hit
  (`MissileHitList`). Sprite slots 0-7 hold saved backgrounds and 8-15 missile images. A dirty
  rectangle `DirtyRect` limits the copies to the screen. Explosions, magic wind, webs and hail
  build on it.
- **Palette cycling** (`main.c` `PaletteAnimation` C_0903_0820): on VGA, colour 0xFF pulses in
  grey and the ranges 0xE0-0xE7, 0xE8-0xEF (every call) and 0xF0-0xFB (every second call)
  rotate, written straight to the DAC ports 3C8h/3C9h; other adapters call the driver's
  `GR_CYCLE_PALETTE`.
- **Portraits** (`gfx.c` `DrawPortrait`): 56 x 64 pixmaps unpacked into `ScratchBuf` from
  `portrait.a` (NPCs 1..0x62), `portrait.b` (the rest, and generic portraits 0xC0-0xC2) or
  `portrait.z` (the Avatar's).
- **Peer map** (`gfx.c` `PeerMap`): an overview of the loaded area in colours.
- **Sky bar**: sun, moons (as moonstone tiles) or cave edge, drawn into the back buffer and
  copied; only while the status panel shows the party or a conversation partner.

---

## 7. Input

### Keyboard

`OSILIB/KBD.ASM` `KBD_GetKey` (C_31FA_000C) polls the BIOS (int 16h): ASCII, or 0x100 plus
the scan code for extended keys and the keypad (keypad digits become directions). With its
flag set it drains the buffer and keeps the last key, so key repeat does not pile up
([port/OSILIB.md](port/OSILIB.md) "Keyboard"). There is no keyboard interrupt handler: the
game only polls.

`console.c` `CON_ReadCommand` C_0C9C_1D59 turns keys and clicks into command codes
(`SRC/cmd.h`): the arrows and keypad into `CMD_DIRECTION` with `AdvanceDir`, Alt + a command
letter into the default command (`setDefaultCommand`), and, according to `SelectMode` (0
none, 1 map cursor, 2 slot cursor in the equipment view, 3 typing an incantation), Enter or the
command letter again to validate, Space/Esc to cancel, Tab to switch cursors, digits for
party members and the status-view hotkeys. `CON_getch` C_0C9C_2A59 handles the status panel
commands itself (party view, portrait, equipment, scrolling, containers, spellbook pages,
Ready/Unready) and returns the rest. `CON_gets` reads a line (conversations).

### Mouse

The OSI mouse code (`OSILIB/MOUSE.ASM`) installs no int 33h event handler: `MOUSE_SERVE` reads
the driver's state when the game calls it, and calls `Mouse.onMove`
(`CON_UpdateMousePointer`, which picks the pointer shape) on a change
([port/OSILIB.md](port/OSILIB.md) "Mouse"). `CON_ReadCommand` calls it on every pass and
builds a command from the click (`mkMouseCommand`). While the button is held, the command of
the press is repeated (walking); a right click runs the default command on the selection
(`CMD_DEFAULT_ACTION`). The pointer is drawn by the graphics driver (entries 0Ch, 0Fh, 30h),
and over the map window it is drawn into the back buffer too, so that the map redraw does not
erase it (`DrawMapWindow`).

---

## 8. Sound & music

### PC speaker

`music.c` `MUS_PlaySfx` builds every effect on the OSI primitives `OSI_sound`,
`OSI_playNote`, `OSI_playNoise` and `OSI_playWavedNote` (`OSISND.LIB`), timed by the
`CpuSpeed` busy loops (section 3). Ambient sounds: each `ShowObjects` registers the 4 nearest
sound sources (clock, fountain, fire, water wheel, musician, ...) sorted by distance
(`MUS_AddAmbientSource`), and every display tick `MUS_PlayAmbient` plays up to
`MUS_MaxAmbient` of them; Time Stop silences them. The two musician melodies are note tables
(`MUS_Melody1`, `MUS_Melody2`) played through the speaker only when no music card is present
([../FINDINGS.md](../FINDINGS.md)).

### Music drivers

| `MusicAdapter` | file |
|---|---|
| 1 AdLib | `U6ADLIB.DRV` |
| 2 CMS | `U6CMS.DRV` |
| 3 Tandy | `U6TMUS.DRV` |
| 4 Roland | `U6ROLAND.DRV` |
| 5 Covox | `U6COVOX.DRV` |
| 6 Innovation | `U6INNOVA.DRV` |

(`music.c` `MUS_DriverFiles`.) Like the graphics driver, a music driver is LZW-compressed,
loaded into the far heap (`MUS_InitDriver`) and called through a far pointer whose offset is
the entry: 0 init(port), 6 play(song), 9 stop, 0Ch set channel (Roland, from `MIDI.DAT`)
(`music.c` header). The AdLib driver's own timing is described in `port/sys/adlib.c`'s
header: play sets the PIT to 60 Hz and hooks int 8, runs one song step per tick and calls the
BIOS handler 18.2 times a second; stop puts the PIT back. Its song format is in the same
header.

Songs are the twelve `.m` files of `MUS_SongFiles`. `MUS_PlaySong` MUS_091A loads the song
into **`TalkBuf`**, the conversation buffer (section 13), and `MUS_PlayAreaSong` picks one:
`gargoyle.m` on level 5, one of four at random on the surface, `dungeon.m` underground,
`hornpipe.m` aboard a ship or skiff, `engage.m` in combat. Because the song lives in
`TalkBuf`, everything else that loads into `TalkBuf` stops the music first: conversations
(`TALK_initTalk`, `LoadConversation`), book texts (`objcmd.c` `PrintBookText`) and the
Roland channel set-up, which parses `MIDI.DAT` in `TalkBuf` just before the song is loaded
over it (`MUS_SetupMidiChannels`) **(inferred** as the reason for the stops**)**.

---

## 9. File I/O, data formats & saving

### The file layer

All file access goes through the OSI library (`OSILIB/OSI_FILE.ASM`, pascal): `OSI_open`,
`OSI_create`, `OSI_read(handle, offset, length, buf)` and `OSI_write` with a 32-bit offset
(-1: no seek), `OSI_rename`, `OSI_delete`, `OSI_fileSize`. Transfers go in blocks of FFF0h
bytes, so a single call can move more than 64 KB. On a DOS error the routine calls
`OSI_ErrorHandler.f`; if the handler clears `OSI_ErrorCode` the call is retried
([port/OSILIB.md](port/OSILIB.md) "OSI_FILE.ASM").

The game's handler is `main.c` `FileErrorHandler` C_0903_0430: a short read is not an error
(`IgnoreShortRead`), nor is deleting a missing file; a short write means "disk full" and calls
`DISK_full`; anything else prints "DISK ERROR!!!!" with the function, error and file name and
waits for a key: Ctrl-C or Esc give up, any other key retries.

### Loading and LZW

`main.c` `LoadFile` C_0903_00DE loads a whole file, either into a buffer or into freshly
paragraph-aligned far heap. With `IsZFile` set the file is LZW-compressed: the first 4 bytes
give the unpacked size and `decompress` needs a work area (table and input buffer) placed
after the destination (`fsize + 0x3410` bytes are required). The decompressor is
`OSILIB/INFLATE.ASM` + `LZ.INC`: 9 to 12-bit codes, 256 clears, 257 ends
([port/OSILIB.md](port/OSILIB.md) "LZW"). `tools/lzwpack.py` is the matching compressor
([REMAINING.md](REMAINING.md)). `LoadFileGr` is the same loader with a far file name, given to
the graphics driver as a callback.

### The files GAME.EXE reads

| file | format | read by |
|---|---|---|
| `config.u6` | 6 configuration letters | `main` |
| `U6xxx.DRV`, music `U6xxx.DRV` | LZW driver images | `InitGraphicsDriver`, `MUS_InitDriver` |
| `u6mcga.ptr`, `u6curs.ega/.tga/.cga` | pointer shapes (LZW) | `main` |
| `U6.CH` | font, 8 bytes a character | `main` |
| `u6pal` | 256 x 3 VGA palette | `LoadPalette` |
| `paper.bmp`, `newmagic.bmp` (also `u6face0.bmp`, `stats.bmp`, `worldmap.bmp` in `BitmapFiles`) | LZW pixmaps | `ShowMainScreen`, `spell.c` |
| `animdata` | count, then tile, first frame, mask, shift tables (32 entries) | `InitGraphicsData` |
| `tileflag` | the four tile and type tables | `InitGraphicsData` |
| `schedule` | `SchedPointer[0x101]`, then 5-byte entries (time, action, position) | `GAME_Load` |
| `basetile` | `BaseTile[0x400]` | `GAME_Load` |
| `map`, `chunks` | section 5 | `map.c` |
| `savegame\objlist`, `savegame\objblkXY` | below | `console.c`, `object.c` |
| `converse.a`, `converse.b` | offset table, then per NPC a 4-byte size and LZW data (size 0 or >= 0x2800: stored) | `gfx.c` `LoadConversation` C_2FC1_1D40 |
| `portrait.a/.b/.z` | offset table, LZW pixmaps | `DrawPortrait` |
| `look.lzd` | LZW: (first tile, zero-terminated name) entries sorted by tile | `object.c` `GetTileString` |
| `BOOK.DAT` | 16-bit offset table, then the texts | `objcmd.c` `PrintBookText` |
| `*.m`, `midi.dat` | LZW songs; Roland channel groups | `music.c` |
| `u6.1` .. `u6.8` | presence marks of the eight disks | `disk.c` |

The graphics driver opens its own tile files through the callbacks; for MCGA they are
MAPTILES.VGA, OBJTILES.VGA, TILEINDX.VGA, MASKTYPE.VGA and ANIMMASK.VGA
([port/MCGA_DRIVER.md](port/MCGA_DRIVER.md) "File formats").

### The saved game

A saved game is the folder `savegame\`: `objlist` plus the 69 area files. `console.c`
`GAME_Load` C_0C9C_042A and `GAME_Save` C_0C9C_089F read and write `objlist` as consecutive
arrays, every array of the actors in full:

| offset | size | array |
|---|---|---|
| 0x0000 | 0x100 | `ObjStatus[0..0xFF]` |
| 0x0100 | 0x300 | `ObjPos[0..0xFF]` |
| 0x0400 | 0x200 | `ObjShapeType[0..0xFF]` |
| 0x0600 | 0x200 | `Amount[0..0xFF]` |
| 0x0800 | 0x100 each | `NPCStatus`, `STREN`, `DEXTE`, `INTEL` |
| 0x0C00 | 0x200 | `ExpPoints` |
| 0x0E00 | 0x100 | `HitPoints` |
| 0x0F00 | 0xE0 | `Names[16][14]` |
| 0x0FE0 | 0x10 + 1 | `Party`, `PartySize` |
| 0x0FF1 | 0x100 each | `Level`, `SchedIndex`, `NPCMode`, `NPCComMode`, `MAGIC`, `MovePts` |
| 0x15F1 | 0x200 | `OrigShapeType` |
| 0x17F1 | 0x100 each | `TalkFlags`, `Leader`, `NPCFlag`, `PathData` |
| 0x1BF1 | 0x82 | the state block of `gamestat.c` (section 4) |

The offsets are summed from the read sizes **(inferred)**. `U.EXE`'s `WriteNewCharacter`
confirms them from the other side: it writes `STREN[1]` at 0x901, `KARMA` at 0x1BF9, the sex at
0x1C71 and the portrait at 0x1C72, and writes the file back as 0x1C73 bytes, which is where
the state block ends.

An area file (`object.c` `OBJ_WriteBlockFile` C_1184_2722) is a word count followed by 8-byte
records: status, 3-byte position, shape/type word, amount word (`struct tScratchBuf` in
`u6.h`). Contained objects store the index of their container inside the same file instead of
an object number (`__ObjSerialize`), so a file is self-contained; a region of more than 0xC00
objects prints "Error-too many objects in region!".

### How saving works

The live game never writes the saved area files. Leaving an area writes it to
`objblkXY.tmp` and flags it in `ObjBlkTmpPending[69]`; entering an area reads the `.tmp`
copy when there is one. Saving (`GAME_Save` -> `OBJ_CommitBlocks` C_1184_33CA) writes the
loaded areas out, renames every pending `.tmp` over its saved file, reloads, and then writes
`objlist`. Restoring (`GAME_Restore` C_0C9C_0397) deletes the `.tmp` files and reloads, and
exiting deletes them too. So the saved files plus the `.tmp` files are the current world, and
the saved files alone are the last save **(inferred** from these three paths**)**. A `.bak`
name is built but never used (`OBJ_CommitBlocks` comment).

When a write comes up short, `DISK_full` asks the player to save or restore
(`DiskFullChoice`). On "save", `OBJ_WriteBlockFile` renames the pending files at once, writes
the current block straight to its saved name and asks the main loop for a save (`'G'`); on
"restore" nothing more is written and the main loop restores at the end of the turn.

### Floppy disks

The game shipped on eight disks named in `disk.c` `DiskNames` (Program, Introduction,
Endgame, Game, Map, Populace A, Populace B, Player). Code calls `DISK_confirm(n)` before
touching disk n's files; it selects the drive where `u6.<n>` was found, or prompts for the
disk and scans the removable drives (`DISK_confirm` DISK_0097). On a hard disk every disk
resolves to the same drive and no prompt appears (`disk.c` header). Which files the code
expects on which disk is visible at each call: tiles and tables on Game, `chunks` and
`look.lzd` on Map, portraits, conversations and `BOOK.DAT` on Populace A/B, songs on
Introduction, `savegame\` and `map` on Player.

---

## 10. Conversation engine

The conversations are bytecode, one script per NPC, interpreted by `talkdr.c`. The language
(statements, expressions, keywords, flags, opcodes) and what the scripts do are in
[MECHANICS.md](MECHANICS.md) "Conversation". The engine side:

- **Entry**: `talk.c` `TALK_talkTo` C_16E1_015C checks the target (an NPC, a shrine, a statue;
  a horse's rider), `TALK_initTalk` C_16E1_0007 sets the script variables (`$G $N $P $T`,
  `#A..#Y`, clears `$0-$9` and `#0-#9`), stops the music, runs `TalkDriver` and restarts the
  area song.
- **Loading**: `LoadConversation` unpacks the script into `TalkBuf` (0x2800 bytes). The name
  lookup `TALK_GetCharName` loads a script into `ScratchBuf` instead, to read the name only
  (`talkdr.c`, `LoadConversation(objNum, ScratchBuf)`).
- **Interpreter**: `TalkDriver` C_1703_1E23 walks the byte stream: bytes below 0x80 are text,
  bytes from 0x80 are opcodes (the `OP_xxx` table in `talkdr.c`). Expressions are postfix,
  evaluated by `parse_factor` C_1703_050E on a 10-entry local stack of longs; statements by
  `execute_op` C_1703_153B. Variables are `VarInt[36]` and `VarStr[36]` (digits, then letters
  at `'X' - 0x37`), the string values in `TalkStrBuf[10][100]`. `TalkFlags[npc]` holds 8 flags
  per NPC and is saved.
- **Text**: the script's text goes through `CON_putch`, which interprets in-text escapes
  (`#n $n / \ ^ @ * & < > ``) and the window's word-wrap, paging and "more" handling
  (`console.c` header).
- **Self-modification**: `OP_OWNER` patches the script in memory as it runs
  ([../FINDINGS.md](../FINDINGS.md)).
- **Variables kept after the talk**: `#Q` becomes `IsOnQuest` at save time and is restored at
  load (`GAME_Save`, `GAME_Load`); `#L` becomes `SpeakGargish` (`TALK_initTalk`).

---

## 11. AI, schedules & pathfinding

### AI modes

`NPCMode[actor]` (`SRC/ai.h`) selects the behaviour. Values below `AI_SCHEDULE` (0x80) are
party and combat modes (motionless, follow, command, front, rear, flank, berserk, retreat,
assault, shy, like, unfriendly, graze, tangle, immobile, patrols, arrest, fear); values from
0x80 are schedule and path modes (find path, seek object, on path and its blocked states,
stand, guard, wander, loiter, sleep, sit, eat, farm, play, converse, thief, ring bell, brawl,
and the vigilante). `NPCComMode` keeps the actor's combat mode (saved).

### The scheduler and the dispatcher

`RunNPCTurns` (section 3) chooses who acts; `npctrack.c` `NPC_TakeTurn` C_1E0F_3E6A is a
`switch` on `NPCMode`: the combat modes call `COMBAT_AI_Front`, `_Rear`, `_Flank`,
`_Berserk`, `_Assault`, `_Immobile`, `_Tangle`, `_Retreat`, `_Like`, `_Unfriendly`
(`combat.c`); the schedule modes call path following (`__DoOnPath`), loitering, wandering,
patrols, bell ringing, brawling or talking to the party. An actor whose turn spent nothing is
charged 10 points, and nobody acts under Time Stop or on another level. Members in
`AI_FOLLOW` never act on their own: `MoveFollowers` moves them with the leader. What each AI
mode does is in [MECHANICS.md](MECHANICS.md) "Combat AI modes".

The combat AIs share a geometry computed once per turn by `ComputeCombatGeometry`
C_1E0F_4746: the centres of the party and of the hostiles within 24 squares, the axis between
them, and the front and flank members of each side (`combat.c` header).

### Schedules

`schedule` gives each NPC a list of entries: hour (bits 0-4) and weekday (bits 5-7, 0 = every
day), an action (an `AI_xxx` mode) and a position. Every hour `UpdateSchedules` C_1E0F_5165
finds the entry for each NPC 2..0xDF not in the party or in combat, searching backwards so the
last match wins, and sets `AI_FINDPATH`. On arrival `StartScheduleAction` switches to the
entry's action. An NPC that is far from the player can be teleported straight to its spot
(`TeleportToSchedule`, at most 3 per turn).

### Path finding

`PTH_SearchPaths` C_1E0F_464A runs each turn and finds at most 3 paths (for NPCs in
`AI_FINDPATH`) into free slots of the 8 path slots. `PTH_FindPath` C_1E0F_2D37 is a uniform-cost
(Dijkstra) search with a bucket queue over the 40x40 area, run from both ends at once when the
goal is a square; it stops when the fronts meet, when a sought object type is reached, or at
the area edge toward a goal outside the area. Its working tables (`PTH_map`, `PTH_rank`,
`PTH_link`, `PTH_x/y`, `PTH_resist`) are laid over `ScratchBuf`. Cell costs come from the
terrain and the objects on it (`PTH_AddObjResist`: an object on water can make a bridge).
A found path is stored run-length encoded in `PathData`: each byte is a direction (N, E, S, W)
plus 4 x the number of steps, 0 ends it, at most 31 entries (the comment block above
`PTH_BuildPath`). Paths are saved with the game. When no search is pending, NPCs in
`AI_PATH_FAILED` go back to `AI_FINDPATH`.

### Passability

`CanMoveTo` C_1E0F_000F is the single passability test for the party, NPCs and monsters;
`SubTerrainMov` charges the terrain's movement cost.

---

## 12. Rules-engine implementation

The rules are plain C functions called from the commands and the AI; there are no data-driven
rule tables beyond the item and monster tables. Where each part lives (the rules themselves are
in [MECHANICS.md](MECHANICS.md)):

| rule | functions |
|---|---|
| time, light, timers, hourly events | `gameloop.c` `PassTime` |
| movement cost, passability | `npctrack.c` `SubMov`, `SubTerrainMov`, `CanMoveTo`, `PartyAdvance` |
| terrain effects | `gameloop.c` `TerrainDamage` C_0A33_0D1D, `ApplyTerrainEffects` |
| derived stats | `combat.c` `GetStr`, `GetDex`, `GetInt`, `MaxHP`, `MaxMagic` |
| an attack | `COMBAT_attack` C_2337_2AA9 -> `__TryHit` C_2337_214D -> `__AttackTest` C_2337_18CF -> `__DoHit` C_2337_1D20 -> `LoseHP` C_2337_12F5 |
| armour, weapons | `combat.c` tables, `__GetProtection` |
| death, corpses | `SetTypeUnconscious` C_2337_05B4, `OBJ_MakeDeadBody` |
| spells | `spell.c` `CMD_CastSpell` -> `SPELL_CastFromBook` (level, magic, reagents) -> `SPELL_Execute` C_1944_43D5, also used by monsters, wands and staves |
| using objects | `objcmd.c` `CmdUse` C_27A1_6179, one handler per usable type |
| taking, stealing, weight | `objcmd.c` `CmdGet`, `IsOkToGet`; `status.c` `STAT_ComputeWeights` |
| karma | `gameloop.c` `SubKarma`, `AddKarma` (never called: karma rises through the conversation opcode, [MECHANICS.md](MECHANICS.md) "Karma") |
| levels | conversation opcode `OP_ADDLVL`; `ComputeLevel` is never called ([../FINDINGS.md](../FINDINGS.md)) |
| creature generation | `egg.c` `EGG_hatchArea`, `EGG_hatches`, `EGG_generate`, tables in `monsdata.c` |
| rest, healing | `rest.c` `REST_Command`, `HealPartyMember` |
| quest gates, endgame | object positions, NPC flags and `#Q` checked in place ([MECHANICS.md](MECHANICS.md) "Quest progression"), `LaunchEndGame` |

Monster classes are the index of a creature's type in `MonsterTypes`; all the monster tables
in `monsdata.c` are indexed by class (`egg.c` `GetMonsterClass`, `monsdata.c` header). Spell
outcomes are reported in `SpellResult` (0 success, 1 failed, 2 no effect, -1/-2 done with or
without message, `spell.c` header).

---

## 13. Memory management & overlays

- **No overlays, no EMS or XMS.** The whole program is one medium-model EXE. Code is far, the
  default data is near.
- **One far block, a bump allocator.** `main` takes the whole far heap with `farmalloc`;
  `main.c` `__MemAlloc` C_0903_0001 hands out zeroed pieces and **never frees** ("memory is
  handed out once at startup", its comment). Out of memory ends the program (`exit(1)`).
  `LoadFile` with no buffer also allocates from the same block, paragraph-aligned.
- **The graphics driver gets the rest.** After the game's own allocations, `InitGraphicsData`
  gives every remaining paragraph to the driver for its tiles (`GR_INIT_MEMORY`). So the amount
  of free conventional memory decides whether the driver's data fits, and nothing is left for
  later allocations **(inferred)**.
- **Free memory used without reserving it.** `ShowMainScreen` unpacks `paper.bmp` at `Mem_BP`
  without allocating it; later allocations overwrite it.

The far allocations, in the order of `main`:

| piece | size |
|---|---|
| mouse background, pointer shapes (if mouse) | 0x400, 0x800 |
| graphics driver, music driver | file size (LZW-unpacked) |
| `VGAPalette` (VGA) | 0x300 |
| font `U6.CH` | file size |
| `TerrainType`, `TileFlag`, `BaseTile`, `TypeWeight`, `TileFlag2` | 0x800, 0x800, 0x800, 0x400, 0x800 |
| `ScratchBuf` | 0x7900 |
| `Schedule` | 600 entries of 5 bytes |
| `NPCMode`, `NPCComMode`, `SchedIndex`, `Leader`, `NPCFlag`, `OrigShapeType`, `Level`, `PathData` | 0x100 each (0x200 for `OrigShapeType`) |
| `ChunkIndexBuf` | 0x600 |
| `TalkBuf` | 0x2800 |
| the graphics driver's data | everything left |

### Shared buffers

Two buffers serve many purposes in turn, which works only because their uses never overlap
in time **(inferred)**:

| buffer | uses |
|---|---|
| `ScratchBuf` (0x7900) | the 176 x 176 map back buffer; the area file record buffer (`struct tScratchBuf`: 0xC00 records + 0xC00 object numbers + 0x100 spare = 0x7900); the path finder's tables; LZW work areas; portraits; `look.lzd`; `newmagic.bmp`; scripts read for a name |
| `TalkBuf` (0x2800) | the current conversation script; the current song; `MIDI.DAT`; book texts |

That `ScratchBuf` is both the back buffer and a work area explains why the map is redrawn
after operations that use it **(inferred)**.

---

## 14. Random number generator

`OSILIB/RAND.ASM`: a 32-bit state in two words, initially 0:1. Each draw multiplies it by
65539 (`randStep` C_33C5_000C, with add/rcl/adc); `OSI_rand(a, b)` returns
`min + high_word % (max - min + 1)` for the smaller and larger of a and b (unsigned). The
multiplier is the one known as RANDU ([port/OSILIB.md](port/OSILIB.md) "Random numbers";
the name is **(outside knowledge)**).

Seeding: `main` calls `OSI_randomize(OSI_timeSeed())` once. `OSI_timeSeed` mixes the DOS time
(hour, minutes, seconds, hundredths, int 21h 2Ch) and keeps 12 bits (`AND AX,0FFFh`), and
`OSI_randomize` sets the low word to `seed | 1`; the high word stays 0. So a session starts
from one of at most 4096 states, and only 2048 distinct low words since bit 0 is forced
**(inferred)**. Loading or restoring a game does not reseed (`GAME_Load`, `GAME_Restore`).

Every random decision of the game, combat rolls, eggs, monster stats, wandering, rest
encounters, the static of Negate Magic, goes through `OSI_rand` (`1dN` is `OSI_rand(1, N)` in
[MECHANICS.md](MECHANICS.md)). The port records the seed so that a session replays exactly
([port/OSILIB.md](port/OSILIB.md) "Conventions", [LESSONS-PORT.md](LESSONS-PORT.md) section 6).

---

## 15. Copy protection & platform specifics

**Copy protection:** none found. No routine in `SRC/`, `SRC_U/` or `SRC_END/` is named or
commented as one (searched for protection, manual, quiz). The disk system only checks that a
disk's `u6.<n>` file is present.

Platform specifics:
- **DOS services.** `DISK_init` (DISK_0266) reads the DOS version and uses IOCTL 4408h
  (removable?) and, from DOS 3.20, 440Eh (logical drive map, to skip B: on single-floppy
  machines); below 3.20 it falls back on the BIOS equipment list (int 11h).
- **Interrupts taken over.** `OSI_lowInit` installs an int 24h handler that records the error
  and answers "ignore" and an int 23h handler that swallows Ctrl-C (`LOW.ASM`); `OSI_delay_init`
  hooks int 1Ch. The AdLib driver reprograms the PIT and hooks int 8 while a song plays
  (section 8).
- **Video.** Five adapters through four driver files (section 6). The mouse code needs the
  adapter's memory layout: `main` builds the scanline tables for VGA (A000h, 320 bytes a
  line), EGA (40 bytes a line, the map at A200h), Tandy (B800h, four interleaved banks), CGA
  (two banks) and Hercules (B000h, 200 lines stretched to 300, four banks of 90 bytes). VGA
  palette work is direct (BIOS int 10h 1010h/1012h and the DAC ports).
- **Hercules shares the CGA driver**, with B000h as its init parameter (`GrDriverParam`).
- **The `$` option.** `GrDriverOption` is added to the driver's init parameter (`gfx.c`, "meaning
  unknown" in `main.c`). `U.EXE` adds `$` to `GAME.EXE`'s arguments only in Tandy mode
  (`SRC_U/credits.c` `StartGame`), which would make the Tandy driver's parameter 0Ah instead
  of 09h **(inferred)**. See the open questions.
- **Debug keys.** Alt + keypad 213 prints karma, time and position in hex and shows the peer
  map; 214 teleports to a typed hex position ("<gotu eks>", "<uai>", "<zi>"); 215 passes an
  hour and runs the path searches with teleporting allowed (`GameLoop`). They are reached by
  typing the code on the keypad with Alt held, which the BIOS delivers as that character code
  **(outside knowledge** for the BIOS behaviour**)**.
- **EXEPACK.** The shipped `GAME.EXE` is EXEPACKed (section 1).
- **The native port** runs the same C on Windows and Linux with SDL2, with the OSI library and
  the MCGA and AdLib drivers in C ([port/PORT.md](port/PORT.md),
  [LESSONS-PORT.md](LESSONS-PORT.md)).

---

## 16. Lineage

What the repository shows:

- **The decompilation's own lineage.** `GAME.EXE` was first decompiled by ergonomy_joe with
  the technique used for Ultima IV, and the "Ultima 6 Technical Documents" helped name things,
  though they "refer to an earlier version of the game" ([../README.md](../README.md)). This
  repository added the readable names, the byte-exact rebuild, `U.EXE`, `END.EXE` and the port
  ([LESSONS-DECOMPILATION.md](LESSONS-DECOMPILATION.md)).
- **Origin's OSI library, two generations.** `GAME.EXE` links a small assembly OSI library
  (files, keyboard, LZW, mouse, drives, timer, random numbers, speaker; `SRC/OSILIB/`).
  `U.EXE` and `END.EXE` link a larger one with surfaces, text windows, fades, dissolves and a
  timer with a callback, part of it in C (`SRC_U/OSILIB/`,
  [port/U_OSILIB.md](port/U_OSILIB.md)). Whether the second is a later version of the first is
  not stated **(inferred** from the shared names `OSI_open`, LZW, the mouse structure**)**.
- **Shared code between the programs.** `END.EXE` copies much of `U.EXE`'s `main.c` and links
  the same library objects ([../SRC_END/DECOMP.md](../SRC_END/DECOMP.md)). The three programs
  share the configuration letters and the LZW format.
- **Earlier games.** `U.EXE` reads an Ultima IV `party.sav` or an Ultima V `saved.gam` to
  transfer a character (`SRC_U/transfer.c`, [../SRC_U/DECOMP.md](../SRC_U/DECOMP.md)). Nothing
  in `GAME.EXE`'s code refers to the earlier engines. Ultima VI's single object list with
  sorted map objects, the 11x11 view and the conversation bytecode have no counterpart in this
  repository to compare with; section 17 compares them with the Ultima V decompilation.

---

## 17. Changes since Ultima V

How `GAME.EXE` and its two companion programs differ, as software, from Ultima V, checked
against the Ultima V decompilation (the u5d repository). Each line cites the Ultima V side
first and this repository second: `u5d ENGINE "Section"` and `u5d MECHANICS "Section"` are
that repository's `docs/ENGINE.md` and `docs/MECHANICS.md`, `u5d src/file` its code; sections
given by number are in this document.
**New** is added, **Kept** is unchanged, **Changed** is kept in another form, **Gone** is
removed. Nothing here was checked in either running program. What the player sees change is
in [MECHANICS.md](MECHANICS.md) "Changes since Ultima V".

In short: Ultima VI was written anew **(inferred)** with another compiler, another memory model and its own support
library, and its world became one map of shared objects; the formulas and tables it shares
with Ultima V are listed at the end.

### Platform and toolchain

- **Changed** the compilers: Ultima V is MSC 5.1 and 5.0 plus MASM, linked by Phoenix
  PLINK86plus (u5d ENGINE "Compilers and linker"); `GAME.EXE` is Turbo C 2.0 plus MASM/TASM,
  linked by TLINK and EXEPACKed (section 1 "Build chain").
- **Changed** the memory model: Ultima V is in effect small, one code and one data segment,
  near calls (u5d ENGINE "At a glance"); `GAME.EXE` is medium, far code and near data
  (`SRC/MAKEFILE`, section 1).
- **Kept** the Pascal calling convention for the game proper: `/Gc` in Ultima V (u5d ENGINE
  "At a glance"), `tcc -p` for `GAME.EXE`; `U.EXE` and `END.EXE` are cdecl (section 1).
- **Changed** the support code: Ultima V's low-level routines are its own assembly modules in
  the resident segment next to the Microsoft C runtime (u5d ENGINE "The resident code, in
  address order"); Ultima VI links Origin's OSI library for files, keyboard, LZW, mouse,
  timer, random numbers and speaker (`SRC/OSILIB/`, section 16).

### Program structure and size

- **Changed** one program into four: Ultima V is `ULTIMA.EXE` with the introduction,
  character creation and ending as overlays (INTRO, FONT, ENDGAME; u5d ENGINE "Overlays");
  Ultima VI chains `ULTIMA6.EXE`, `U.EXE`, `GAME.EXE` and `END.EXE` with `execl`, passing the
  configuration on the command line (section 1 "The programs and how they chain").
- **Changed** the size: 690 matched functions in Ultima V (u5d `docs/progress.json`); 525 in
  `GAME.EXE`, 151 in `U.EXE` and 27 in `END.EXE`, 703 in all ([progress.json](progress.json)).
  Each repository counts its own way, so the numbers are only a rough guide.
- **Changed** the main loop: Ultima V's `main` dispatches on `mapId` to separate overworld,
  town and dungeon loops, each calling combat inside (u5d ENGINE "The outer loop"); Ultima VI
  has one `GameLoop` for every place and for combat (section 3 "Loop structure").
- **Kept** no fixed frame rate: both wait for a key and animate tiles while waiting (u5d ENGINE
  "Inside a mode loop"; section 3 "Real time: the display tick").
- **Kept** int 1Ch hooked to count timer ticks, and the CPU speed measured against one tick at
  start-up for the busy loops: `WaitTicks` and `timerCalibration` (u5d ENGINE "Timer
  calibration"), `OSI_delay` and `CpuSpeed` (section 3 "The frame limiter", "CPU-speed
  dependence").

### Memory and overlays

- **Gone** the overlays: Ultima V loads 23 code overlays into four areas of its one code segment
  through PLINK86's overlay manager (u5d ENGINE "Overlays"); `GAME.EXE` has no overlays and no
  EMS or XMS (section 13).
- **Changed** allocation: Ultima V's buffers are fixed places in DGROUP, plus a page buffer and
  an LZW segment (u5d ENGINE "The data segment", "Memory management"); `GAME.EXE` takes the
  whole far heap and hands it out with a bump allocator that never frees, the graphics driver
  getting the rest (section 13).
- **Kept** one scratch buffer shared by uses that never overlap: Ultima V's `scratch` (talk
  script, path search grid, shop text, actor files while saving; u5d ENGINE "Memory
  management"); Ultima VI's `ScratchBuf` (map back buffer, area records, path tables,
  portraits) and `TalkBuf` (script, song, book text) (section 13 "Shared buffers").

### Data files and formats

- **Kept** LZW compression: Ultima V expands its compressed picture files through
  `LZWSEGMENT` (u5d ENGINE "Resources", where LZW is inferred from the names); Ultima VI uses
  9 to 12-bit LZW for drivers, conversations, portraits, songs and `look.lzd` (section 9
  "Loading and LZW").
- **Changed** the conversation files: Ultima V has one `.TLK` file per group of eight maps, a
  count and (dialog number, offset) pairs (u5d ENGINE "Files"); Ultima VI has `converse.a` and
  `converse.b`, an offset table and one LZW script per NPC (section 9).
- **New** tile property tables: `tileflag` (terrain, sight, light, weight), `basetile` and
  `animdata` (section 5 "Terrain and tile properties"); Ultima V decides passability from a
  move-type table indexed by `tile >> 2` (u5d ENGINE "Tiles").
- **Changed** the floppy layout: Ultima V knows disks by number, 1, 2, 3 and 5 (u5d ENGINE
  "Disks"); Ultima VI knows eight named disks, each found by its `u6.<n>` file (section 9
  "Floppy disks").

### World and map representation

- **Changed** the maps: Ultima V has a 256x256 surface and underworld in 16x16 chunks (index
  0xff for a chunk of water), 32x32 town levels and 8x8x8 dungeons, in separate files
  (u5d ENGINE "The overworld", "Towns", "Dungeons"); Ultima VI has a 1024x1024 surface and five
  256x256 levels in 8x8 chunks, 12-bit chunk indexes packed two in three bytes, read through a
  16-entry chunk cache (section 5 "Levels", "Ground tiles").
- **Changed** what is in memory: Ultima V keeps four chunks as a 32x32 window (u5d ENGINE "The
  overworld"); Ultima VI keeps a 40x40 area aligned on 8 squares, rebuilt as the party moves
  (section 4 "The 40x40 area and the 11x11 view").
- **Changed** objects: Ultima V has 32 actors of 8 bytes per map, the overworld's swapped in
  from `BRIT.OOL` and `UNDER.OOL`, and town NPCs loaded per map (u5d ENGINE "Actors",
  "Towns"); Ultima VI has one table of 0xC00 objects in parallel arrays chained in one list
  sorted by position, with all 256 actors always resident and the items paged in from 69 area
  files (section 4 "The object table", section 5 "Objects: the area files").
- **Changed** passability: Ultima V's `IsWalkableTile` checks the tile against the mover's move
  type (u5d ENGINE "Tiles"); Ultima VI's single `CanMoveTo` serves the party, NPCs and monsters,
  with a movement cost in the terrain byte (section 11 "Passability").

### Rendering and video

- **Changed** the drivers: Ultima V has `CGA.DRV`, `EGA.DRV`, `T1K.DRV` and `HER.DRV`
  (u5d ENGINE "Video drivers"); Ultima VI has `U6MCGA.DRV`, `U6EGA.DRV`, `U6TANDY.DRV` and
  `U6CGA.DRV`, which also serves Hercules (section 6 "Graphics drivers").
- **New** 256-colour VGA/MCGA, with palette cycling on the DAC ports (section 6 "Other drawing").
- **Gone** hardware detection: Ultima V probes the BIOS id, EGA and Hercules and takes a letter on
  the command line (u5d ENGINE "Video drivers", "Boot"); Ultima VI uses only `CONFIG.U6` and
  its arguments (section 2 "Configuration letters").
- **Kept** a loadable driver called through a far pointer with an entry number (u5d ENGINE
  "Video drivers", inferred there from the call sites; section 6).
- **Kept** sight as a breadth-first flood from the party's square with a 256-entry queue:
  Ultima V's `BuildVisibilityMap` (u5d `src/visible.c`, `queue_l[256]`), Ultima VI's
  `VIS_FloodFill` with its 256-entry ring queue (section 6 "The map window pipeline").
- **Changed** light: Ultima V builds a separate 32x32 light map (u5d ENGINE "The tile view");
  Ultima VI floods light from the party and every visible light source into `AreaLight` during
  the same pass (section 6).
- **Gone** the first-person dungeon renderer, `DrawView` (u5d ENGINE "The dungeon view"); all of
  Ultima VI is drawn by the one map window pipeline (section 6).
- **New** NPC portraits, rotated missile sprites and the dissolve between screens (section 6
  "Other drawing", "Graphics drivers").

### Input and sound

- **Changed** input: Ultima V reads only the BIOS keyboard (u5d ENGINE "Input"); Ultima VI polls
  the keyboard and a mouse, turning clicks into commands (section 7).
- **Changed** sound: Ultima V has only the PC speaker (u5d ENGINE "Sound"); Ultima VI keeps the
  speaker for effects and adds six music drivers (AdLib, CMS, Tandy, Roland, Covox, Innovation)
  and twelve songs (section 8).
- **Kept** ambient sounds and clock chimes on the speaker (u5d ENGINE "Sound"; section 8 "PC
  speaker", [MECHANICS.md](MECHANICS.md) "Hourly events").

### Save format

- **Changed** the save: Ultima V's `SAVED.GAM` is a raw copy of DGROUP from DS:55a6 to 6606
  (0x1060 bytes), plus `SAVED.OOL` for the overworld actors (u5d ENGINE "Saving"); Ultima VI
  writes `savegame\objlist`, the actor arrays one after another ending with the state block,
  0x1C73 bytes, plus 69 area files (section 9 "The saved game").
- **Kept** a block of saved variables whose layout must not move: Ultima V's region between
  `saveStart` and `saveEnd` (u5d ENGINE "The saved game block"); Ultima VI's `gamestat.c` block
  from `IsOnQuest` to `GameStateEnd`, "the order and the sizes of these variables must not
  change" (section 4 "The saved state block").
- **New** the world between saves lives in `.tmp` copies of the area files, so restoring or
  quitting without saving drops it (section 9 "How saving works").

### Scripting and conversation

- **Changed** the script format: in Ultima V bytes below 0x81 index a 128-word table and higher
  bytes are about twenty codes (u5d ENGINE "Talk scripts"); in Ultima VI bytes below 0x80 are
  literal text and bytes from 0x80 are opcodes of a language with postfix expressions on a
  10-entry stack and 36 integer and 36 string variables (section 10).
- **Kept** text and codes in one byte stream, and the script read into a buffer before it runs
  (u5d ENGINE "Talk scripts", `StartTalk` into `scratch`; section 10, `LoadConversation` into
  `TalkBuf`).
- **Changed** where merchants live: Ultima V gives merchants special dialog numbers handled by
  shop code (u5d ENGINE "Talk scripts", 0x81-0x88); Ultima VI has no shop code, so trading is in
  the scripts **(inferred** from the absence of a shop routine in `SRC/`**)**.

### AI

- **Changed** one dispatcher for everyone: Ultima V has separate AI for overworld monsters,
  town NPCs and combat (`MonstersTurn`, `MoveNpcs`, `MonsterTurn`; u5d ENGINE "AI"); Ultima VI
  has `NPC_TakeTurn`, a switch on `NPCMode` for every actor in every place (section 11 "The
  scheduler and the dispatcher").
- **Changed** path finding: Ultima V searches a grid laid in `scratch` (`BuildSearchGrid`,
  `SearchPath`; u5d ENGINE "NPC schedules"); Ultima VI runs a uniform-cost search with a bucket
  queue from both ends, and stores paths run-length encoded in the save (section 11 "Path
  finding").
- **Changed** schedules: three entries and four times per NPC in Ultima V (u5d ENGINE "NPC
  schedules"); a `schedule` file of hour-and-weekday entries in Ultima VI (section 11
  "Schedules").

### Random numbers

- **Changed** the generator: Ultima V steps a 16-bit seed by rotate and xor, and reseeds from the
  clock at start, on an ambush, in conversations and by the day for the blight (u5d ENGINE
  "Random numbers"); Ultima VI multiplies a 32-bit state by 65539 and seeds it once from 12
  bits of the DOS time (section 14).
- **Kept** inclusive bounds: `RandomRange(a, b)` and `OSI_rand(a, b)` both return a to b
  (u5d ENGINE "Random numbers"; section 14).

### Copy protection

- **Gone** the key disk: Ultima V's wrapper decrypts itself and checks track 6 of the key disk
  (u5d ENGINE "Copy protection and platform specifics", `PLSTART.ASM`); no protection was found
  in Ultima VI (section 15).

### What carried over

The two programs share no code that this repository can show: different compilers, runtime,
library and memory model **(inferred)**. What the code does show is shared data and design:

- `U.EXE` reads Ultima V's `SAVED.GAM` party record at offset 2 with the same field layout as
  Ultima V's own (name, sex, class, status, STR, DEX, INT, MP, HP, max HP, experience, level)
  (u5d `src/structs.h` `S_55a8`; `SRC_U/transfer.c` `struct tU5Char`, `ReadU5Character`).
- The Ultima IV stat conversion is the same formula (u5d `src/intro2.c` `ScaleU4Stat`;
  `SRC_U/transfer.c` `ConvertU4Stat`).
- The gypsy's virtue bonuses are the same table (u5d `src/font.c` `intBonus`, `dexBonus`,
  `strBonus`; `SRC_U/chargen.c` `intGain`, `dexGain`, `strGain`).
- The reagent bit masks are the same, 0x80 sulphurous ash down to 0x01 mandrake root
  (u5d MECHANICS "Mixing"; `spells.h` `REAGENT_xx`).
- The level thresholds are the same: Ultima V's apparition formula is Ultima VI's unused
  `ComputeLevel` (u5d MECHANICS "Levels and the apparition"; `combat.c` `ComputeLevel`).
- The 11x11 view (u5d ENGINE "The tile view"; section 4), the sight flood and the loadable
  video drivers carry over in design, rewritten (above).

---

## 18. Open questions / unverified

1. **Compiler flags of GAME.EXE.** The README's "Verified with the real compiler" gives
   `tcc -mm -c -O -G` for "every decompiled program", and
   [LESSONS-DECOMPILATION.md](LESSONS-DECOMPILATION.md) section 2 says "The game's C is
   `-mm -c -O -G` (cdecl for U.EXE/END.EXE; GAME.EXE is `-p`, pascal)". `SRC/MAKEFILE`, which
   `tools/dosbuild.py` runs, compiles `GAME.EXE` with `-d -mm -p -c -Z -O` (no `-G`, with `-d`
   and `-Z`) and three files with `-mh`. The MAKEFILE is what builds the identical file; the
   two docs should say so.
2. **Who starts GAME.EXE.** [../SRC_U/DECOMP.md](../SRC_U/DECOMP.md) says "`ULTIMA6.EXE` (a
   small Microsoft C launcher) then starts `GAME.EXE`", but `SRC_U/credits.c` `StartGame`
   execs `game.exe` from `U.EXE`, as [LESSONS-PORT.md](LESSONS-PORT.md) section 4 also says.
   `ULTIMA6.EXE` has no source, so what it does besides starting `U.EXE` is not known here.
3. **The `$` option.** `main.c` calls `GrDriverOption` "meaning unknown" and
   [../FINDINGS.md](../FINDINGS.md) lists it as a low-confidence name. `U.EXE` sets it only for
   Tandy (section 15). What the Tandy driver does with parameter 0Ah is not known: U6TANDY.DRV
   is not reverse-engineered ([REMAINING.md](REMAINING.md)).
4. **Driver entry names.** [../FINDINGS.md](../FINDINGS.md) "Still unknown" lists
   `GR_ANIMATE_TILES` (3Fh) and `GR_CODEX_EFFECT` (4Eh) as low-confidence names, and `gr.h`
   comments them as "presumably" tile animation and "some screen transition effect". For MCGA
   both are documented in [port/MCGA_DRIVER.md](port/MCGA_DRIVER.md) "3Fh and 4Bh" (copies tile
   pixels through ANIMMASK masks) and "4Eh" (the spiral effect). The other drivers are not
   checked.
5. **Which disk holds `map`.** `u6.h` comments `DISK_MAP` as "map", but
   `map.c` `MAP_LoadChunkIndexes` calls `DISK_confirm(DISK_PLAYER)` before opening `map`;
   `chunks` follows `DISK_MAP` (`GAME_Load`, `cacheChunk`). Either the comment is loose or the
   map file sat on the Player disk.
6. **Hercules.** `GAME.EXE` gives Hercules `U6CGA.DRV` with B000h; whether that driver really
   draws on a Hercules card is not documented (U6CGA.DRV is not reverse-engineered).
7. **Music during conversations.** `talk.c`'s header says the interpreter runs "with the
   conversation music", but `TALK_initTalk` calls `MUS_PlaySong(0)` before `TalkDriver`, and
   [MECHANICS.md](MECHANICS.md) says the music is turned off. The code is right; the header
   comment is loose.
8. **Animation speed in DOS.** Section 3 infers at most 18.2 display ticks a second from one
   `OSI_delay(1)` per tick. On a slow machine a frame (tiles, objects, a full 11x11 redraw and
   the ambient sounds) may take longer than a tick; how fast the original ran on period
   hardware was not measured.
9. **Memory headroom.** How much conventional memory the graphics driver needs, and what the
   game does on a machine where it barely fits, is not documented beyond `pDriverMem == 0`
   ending the program. The stack size and the headroom left in DGROUP above DS:ECCA were not
   examined.
10. **Other music drivers' timing.** Only `U6ADLIB.DRV`'s timer use is documented (in
    `port/sys/adlib.c`). The other five music drivers are not reverse-engineered
    ([REMAINING.md](REMAINING.md)).
