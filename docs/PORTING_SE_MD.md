# Native ports of The Savage Empire and Martian Dreams: a plan

The two Worlds of Ultima games run on Ultima VI's engine, and both are already decompiled to
sources that rebuild the original executables byte for byte:

| | Savage Empire (1990) | Martian Dreams (1991) |
|---|---|---|
| Repository | `../u6se-decompiled` | `../u6md-decompiled` |
| Programs | `SAVAGE.EXE` (launcher, title, introduction, character creation, endgame) and `GAME.EXE` | `MARTIAN.EXE` and `GAME.EXE` (17 VROOMM overlays) |
| Gate | `tools/se/sebuild.py --target savage\|game`: both identical | `tools/md/mdbuild.py --target martian\|game`: both identical |
| Compiler | Turbo C++ 1.00 (library with three 1.01 modules), TLINK 3.0, MASM 3.0 for TASM | Turbo C++ 1.00 (game) and 1.01 (Origin's library), `OVERLAY.LIB` |
| Calling convention | `GAME.EXE` pascal (`-p`), `SAVAGE.EXE` cdecl | `GAME.EXE` pascal (`-p`), `MARTIAN.EXE` cdecl |

This document plans native Windows, Linux and macOS ports of both, proved equal to DOS the way
the Ultima VI port was (`docs/PROVING_A_PORT.md`). It says what carries over from the Ultima VI
port, what each game needs new, the order of the work, and the risks. Measurements below were
made on the GOG releases; statements about code come from the two decompilations' documents
(`docs/FINDINGS.md`, `MD-WRITEUP.md`, `../u6md-decompiled/docs/ENGINE_EVOLUTION.md`).

## 1. Starting point

The hardest step of the Ultima VI port is already done for both games: C that the original
compiler turns into the original bytes. Every later change to it can be checked by the gate, so
the port's rule holds from day one: **the port compiles the DOS sources, never a fork**, and
host-only changes go behind `#ifndef __TURBOC__`.

What the decompilations do not have yet, and the Ultima VI port needed before its own first
build:
- the type pass: Ultima VI's sources had `portable.h` before the port began, which maps
  `int16`, `uint16`, `int32` and `uint32` to Turbo C's types under Turbo C and to fixed widths
  on the host. The SE and MD sources are named (909 of 909 functions in MD) and mostly use those
  names already (3,178 uses in SE's `GAME.EXE` C, 4,860 in MD's), but as `typedef int int16`
  (SE's `se.h`, and repeated per file in MD, e.g. `console.c`), and 564 and 896 plain `int`,
  `long` and `unsigned` remain. A 64-bit host reads `int` as 32 bits and `long` as 32 or 64. One
  shared `portable.h` per game and the remaining declarations converted, gate after each file;
- a replay build (recording hooks) and sessions.

## 2. What carries over from the Ultima VI port

The engine's game-neutral layer survived both games almost unchanged (ENGINE_EVOLUTION.md,
1.3): the conversation interpreter (MD's talkdr.c is 99% SE's, and SE's is Ultima VI's plus one
opcode), the console, the file and memory library, the OSI assembly (keyboard, mouse, file,
random numbers: 99 to 100%), and the data formats (objects, map, chunks, schedules, saved
games). The port reuses, in order of value:

| From `port/` | Use in SE and MD |
|---|---|
| `include/compat.h`, `sys/dosmem.c` | the same: far pointers on a 1 MB arena, Borland's library names, packed structs (kept past system headers: the macOS lesson) |
| `sys/` OSI rewrites (keyboard, mouse, timer, file, LZW, random) | the OSI assembly is Ultima VI's, slightly newer (SE's `FINDINGS.md`, "Build"); each routine re-checked against its game's machine code with the emulator tests (`port/tests/*_diff.py`) |
| `gfx/mcga.c` (U6MCGA.DRV in C) | SE's VGA driver, entry 0 of `SYSTEM.LZC` (13,512 bytes), shares 96% of its bytes with Ultima VI's unpacked U6MCGA.DRV (13,796). A close variant: diff the two disassemblies, port the differences, test against SE's driver in the emulator. MD's entries are stored in another form (entry flag E0h, read by MD's new `LZCTYPE.C`) and were not compared yet |
| `u/` drivers (U.EXE's, in C) | `SAVAGE.EXE`/`MARTIAN.EXE` load their own title drivers from `TM.DRV` and `SUPERTM.DRV` (both LZC files, an entry per adapter). Same job as U.EXE's drivers, different code: a new rewrite, with the same method |
| `platform/` (SDL2), `ui/` (F11 settings, fixes and enhancements tabs), `sys/session.c` (black box, replays, videos) | unchanged, behind a small per-game interface (title, data files, key bindings) |
| `third_party/nuked-opl3` and the OPL write buffer | the AdLib output, unchanged |
| Exhume's `replay.c`, `tools/rp.py`, `tools/u6golden.py`, `tools/segslots.py`, KEYFEED.COM, `tests/replay/dosbox-x.conf` | the whole proof chain, generalised per game (section 5) |
| `port/tools/gen_bss.py`, `gen_block.py`, `gen_dgroup.py`, `gen_u.py` | the same generators: their inputs are each game's `BSS.ASM`, map file, and the far data blocks (`MSGS.ASM`, `MONSDATA.ASM`) |
| `tools/u6save.py` | the object and area formats are unchanged; the state block (`gamestat.c`) differs per game, and type numbers mean other things |
| `.github/workflows/`, `tools/makebundle.sh`, `ci-fetch.sh` | one more bundle per game |

## 3. What each game needs new

### Both games

- **Music.** Ultima VI's AdLib music is a binary driver (U6ADLIB.DRV) that the port rewrote in
  C. In SE and MD the music logic is Origin's C (`music.c`, already decompiled and compiled
  natively), and only the hardware layer is a driver: `STRAX.DRV` (4,869 bytes, the same file in
  both games), with an entry per card (Roland, AdLib, and a third that runs the timer at
  7,680 Hz). The port needs STRAX.DRV's AdLib entry in C, tested register write for register
  write against the original in the emulator, and a capture from DOSBox (`.dro`) to compare the
  timing. Smaller than the Ultima VI work, but the timer rate differs and must be measured.
- **EMS.** Both games' library has an EMS heap (`EMSINIT`, `EMSALLOC`, `EMSMAP`; MD adds
  compaction). Whether EMS exists is an input the game reads, so DOS and the port must agree.
  Simplest: run the proofs with EMS off in DOSBox-X (`ems=false`) and have the port report no
  EMS, so both use the conventional heap. Later, optionally, emulate EMS pages in the arena for
  players.
- **Two programs, not three.** The launcher runs `GAME.EXE`, which runs the launcher again for
  the end (`martian.exe !` in MD). The Ultima VI port's exec handling (U.EXE, GAME.EXE and
  END.EXE in one executable, renamed symbols, a fresh arena per program) covers this with one
  program fewer.
- **Turbo C++ 1.00's habits.** The argument order rule is the same: `GAME.EXE` is pascal (left
  to right), the launchers cdecl (right to left). Scan for calls with two side-effecting
  arguments again (the clang AST scan of the Ultima VI port). Turbo C++ always pushes a frame and
  reuses registers differently, which matters only for reads of uninitialised locals and
  out-of-bounds reads, found the same way: by the dumps.
- **The replay build.** Hooks at every input of each `GAME.EXE` (keys, mouse, seed, date, DOS and
  drive queries, `farcoreleft`, CPU calibration), a `rpgame.h` per game (dump sections, masks),
  and the map check that keeps DGROUP's offsets. The launchers' `Calibrate` uses the 8087
  emulator and a square root (MD): record its result, as Ultima VI's CPU speed is recorded.

### Savage Empire

- **Type pass** (section 1), then the port: SE's 19 game modules are Ultima VI's 19, in
  the same link order and about the same size (24,248 lines against 24,231). Many port-only
  changes in Ultima VI's shared C have an exact counterpart. Ultima VI's port is the map.
- **Floppy disks.** `DISK_confirm` asks for disks identified by `se.<n>`. The GOG release has
  the files, so the port answers as a hard-disk install does.
- **Graphics driver.** Port the differences from U6MCGA.DRV (section 2).

### Martian Dreams

- **Overlays.** On the host, the 17 overlaid modules are ordinary modules: nothing to load. Two
  things still need care:
  - **Code pointers in data.** The use table's function pointers point at overlay stub entries,
    and stub entries are what DOS's dumps hold. The DGROUP generator's code-pointer table must
    list stub entries (the decompilation already records each overlay's stub order).
  - **Memory layout.** VROOMM's overlay buffer takes conventional memory, which changes
    `farcoreleft()` and where the far heap's blocks sit. The port's arena must reserve the same
    buffer so the recorded values and the block segments match DOS.
- **More of everything.** 37 game modules, 13 cut scenes, the dream, machinery, survival rules,
  and a map that wraps at 1,024 tiles (506 wrap sites). Each is ordinary C for the port, but
  each needs sessions.
- **Graphics driver.** Read MD's `SYSTEM.LZC` entries (LZCTYPE's format), then compare with SE's
  and Ultima VI's drivers. Expect SE's driver with changes.
- **Known bugs of the original** stay as they are, behind port-only fix flags later (MD's
  `FINDINGS.md`, "Bugs of the original": `TalkFlags[2] &= 4` for `&= ~4`, an uninitialised local
  in the radium action, SE's `CmdGet` and `CmdMove` faults carried over).

## 4. One port runtime, three games

Origin forked the whole source for each game, and ENGINE_EVOLUTION.md shows what that cost.
The ports should not repeat it. The proposal:

- **A shared runtime**: `port/sys` (DOS arena, OSI, timer, input), `port/platform` (SDL2),
  `port/ui` (settings, fixes, enhancements), `sys/session.c` (recordings, replays, videos), the
  OPL emulator, and the proof tools. Built once, linked by each game.
- **Per game**: the game's sources (in its own repository, as a submodule, the way this
  repository uses `exhume`), its drivers in C, its generated tables (BSS, DGROUP, renames,
  prototypes), its `rpgame.h` and `rpport.h`, its sessions and goldens.

The first step is to move Ultima VI's port to that split without changing a byte of its
behaviour: its 51 goldens prove it. Then Savage Empire is the second user of the runtime, and
Martian Dreams the third. Where to keep the runtime (here, in Exhume, or in a repository of its
own) is a decision to make before starting.

## 5. Proof

The same chain as Ultima VI's, per game:

1. **The gate** (exists): both programs identical.
2. **The replay build** and two DOS replays of each recording identical (`rp.py check`).
3. **Sessions** with KEYFEED.COM (the key feeder works for any DOS program that polls the
   keyboard through the BIOS; check that each game does) and set-ups through the saved game
   (`u6save.py` with each game's state block and numbers).
4. **The port replays DOS's recordings**, dumps in DOS's layout, in five builds.
5. **Goldens** and `rp.py verify`, CI with an encrypted bundle per game.
6. **The launchers** (`SAVAGE.EXE`, `MARTIAN.EXE`): their own replay build and sessions. This
   is the step Ultima VI's port has not done yet for `U.EXE` and `END.EXE`. Doing it for
   Ultima VI first would give the tools all three games need.

Session lists to start from:
- **SE**: the start in Intanya's hut, walking, a conversation with an OP_EVENT, Invoke with each
  offering, combat with a boulder, a segmented creature and an exploding object, crafting (tar,
  clay, loom, gunpowder), level-up in the dream, party death and waking in the hut, saving and
  reloading, a long run.
- **MD**: the start, the wrap-around seam (both directions), the dream, a cut scene, the
  machinery (power, a belt, a drawbridge, a barge, a jetter), survival (air, cold, lamp fuel),
  the use table with a three-object combination, the obelisks' level-up, revive, saving and
  reloading, a long run.

## 6. Order of work and estimates

The Ultima VI port, for scale: its skeleton on 25 October 2026, a playable beta with the menu and
the ending by 1 November, every session identical to DOS on 26 November, goldens and CI by
29 November. About five weeks, starting from readable, typed sources.

| Step | Savage Empire | Martian Dreams |
|---|---|---|
| 0. Split the runtime out of Ultima VI's port, goldens unchanged | 3-5 days, once | (done) |
| 1. Type pass: `portable.h`, the remaining plain types, prototypes; gate after each module | 3-5 days | 1 week |
| 2. First native build: compat layer, BSS and far data blocks, the VGA driver, the two-program exec | 1-1.5 weeks | 1.5-2 weeks (overlays' memory) |
| 3. STRAX.DRV's AdLib entry in C, tested in the emulator; the title drivers | 1 week | a few days (STRAX.DRV is the same file) |
| 4. Replay build, sessions, port against DOS in five builds | 2 weeks | 2.5-3 weeks |
| 5. Goldens, CI, release | 2-3 days | 2-3 days |
| **Total** | **about 5-7 weeks** | **about 5-7 weeks after SE** |

Martian Dreams after Savage Empire, because MD runs on SE's version of the engine, uses the
same compiler, and shares SE's library: most of SE's port work carries over directly.

## 7. Risks

- **MD's overlay buffer.** If its size or place depends on something the game measures at run
  time, the recorded `farcoreleft()` and the far heap's layout depend on it too. Measure the
  layout with a probe, as the Ultima VI work did for the emulators, before writing the port's
  arena.
- **The EMS decision.** Proofs with EMS off are simple. A player's port with EMS emulated takes
  other code paths in the library, which the sessions would not cover unless they are run both
  ways.
- **Turbo C++ 1.00 against 1.01 in one program** (MD). A port compiles both kinds of source the
  same way, which is fine, but the type pass must keep each file under its own compiler for the
  gate.
- **Drivers not compared yet**: MD's VGA driver and the title drivers. Each could turn out further
  from Ultima VI's than SE's VGA driver is.
- **The type numbers.** Every port-only change in Ultima VI's shared C that names an object type
  has to be re-found in each game; nothing about types transfers by name.

## 8. First steps

1. Decide where the shared runtime lives (section 4).
2. Split Ultima VI's port into runtime and game, proved by its goldens.
3. In `u6se-decompiled`: the type pass, module by module, gate after each.
4. SE's first native build, on the runtime, playing to the first conversation.
5. Then the replay build, and the proof.
