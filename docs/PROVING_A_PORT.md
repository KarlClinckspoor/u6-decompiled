# Proving a port equal to DOS, and the other Ultima VI engine games

This repository decompiled Ultima VI (`GAME.EXE`, `U.EXE`, `END.EXE`) to C that rebuilds the
original programs byte for byte, then ported that C to Windows, Linux and macOS. This guide is
for readers outside the project who want to do the same with another DOS game, or with Savage
Empire and Martian Dreams, which run on this engine. It explains how the port was *proved*
equal to DOS, rather than only made to look right, and what went wrong on the way.

Where this guide is short, the details are in:
- `docs/LESSONS_DECOMPILATION.md`: the decompilation and the byte-identity gate;
- `docs/LESSONS_PORT.md`: porting 16-bit C to a 64-bit host;
- `docs/replay.md`: the replay DOS build, the comparisons, the set-ups;
- `docs/port/FIXES.md`, `docs/CODE_REVIEW.md`: the original's faults and the port's fixes;
- `tests/replay/README.md`: the sessions and the goldens.

## 1. What "equal" means here

Two programs are equal when, fed the same inputs, they hold the same state at every step.
This project made that concrete:

- **The inputs.** Every value the game reads from outside: keys, the mouse, the random seed,
  the date, the DOS version and drive queries, `farcoreleft()`, the CPU speed calibration. A
  recording is the list of those values, in the order the game asked for them.
- **The state.** At every key the game reads, a dump of everything it keeps: the game state
  block, the objects, the NPCs, all of DGROUP (DATA and BSS), the far heap's blocks and their
  segments, the graphics driver's segment, the screen and palette, the random generator, and
  the saved game written to disk. About 30 sections per checkpoint.
- **The proof.** The original DOS program, rebuilt with recording hooks, records a session. The
  same recording replays in DOS and in the port. The two dumps are compared section by
  section, checkpoint by checkpoint. "Equal" means every section identical, except a short,
  reasoned list of masked ranges (below).

A screenshot comparison would have missed most of what this found. In one session the screens
matched while a cannonball's never-set screen position differed in memory.

## 2. The approach, step by step

### 2.1 A gate first

Before any port work: the decompiled C, built with the original Turbo C 2.0 and MASM 3.0 in
DOSBox-X, gives the original executables byte for byte (`tools/gate.py check`, 3 of 3
programs). Every later change to the shared C is checked by this gate. It is what lets the
port's sources stay the DOS sources: changes for the host go behind `#ifndef __TURBOC__`, and
the gate proves the DOS build did not move.

### 2.2 The replay DOS build

A second build of `GAME.EXE` with hooks at every input (Exhume's `runtime/replay/replay.c`, the
game's side in `SRC/rpgame.h` and `SRC/hookgame.h`). It records, replays, and writes the state
dumps. Its build checks that DGROUP's publics keep their offsets, so near pointers kept in the
game state are the real game's.

Two DOS replays of one recording must be identical (`rp.py check`): that proves the recording
holds every input.

### 2.3 The port replays DOS's recordings

The port links the same `replay.c`, with hooks at the same points. For the comparison to mean
anything, the port writes its dumps **in DOS's layout**:

- DGROUP byte for byte at DOS's offsets, from a generated table that maps each DOS range to the
  port's variable (`port/tools/gen_dgroup.py`);
- every pointer in DOS's form: a far pointer as segment:offset in the emulated DOS arena, a
  near pointer as its DOS offset, a code pointer as the map file's segment:offset;
- the graphics driver's segment as DOS's driver keeps it, although the port's driver is C.

This is more work than masking what differs, but then the comparison covers the program's own
data. What stays masked is what the port has no counterpart for (Turbo C's runtime data, the
library's work variables, file handles the replay build's own files shift), each with its
reason in `SRC/rpgame.h` and `exhume.toml`.

### 2.4 Four builds, then five

Every session is replayed in gcc and clang on Linux, gcc and clang on Windows (MSYS2), and
clang on macOS (Apple Silicon). Windows has a 32-bit `long`, macOS a different linker and
calling convention for variadic functions; all five give identical dumps. A port replay takes
about a second, because the port runs DOS's recordings on a virtual clock: the delay loops'
tick count reaches no decision of the game.

### 2.5 Sessions

51 sessions (`tests/replay/sessions.toml`), each a key script recorded in DOS: walking,
combat, conversation, spells, shops, ships, the balloon, the dungeon, dusk and dawn, camping,
saving and reloading, the endgame, and one for each fault the code review found. One long
run plays for 2,079 checkpoints.

The sessions prove `GAME.EXE`. `U.EXE` (the menu, introduction and character creation) and
`END.EXE` (the ending) are ported from the same gate-checked C and play in the port, but have
no replay build and sessions of their own yet: that is the next step of the proof.

### 2.6 Goldens: equality without DOS

Running DOS needs DOSBox-X and the original toolchain, which a CI runner does not have. So each
session's DOS run is kept as a **golden**: a 64-bit BLAKE2b digest of every section at every
checkpoint, with the masks applied and every far segment word replaced by the block it names
(`tools/u6golden.py`, built on Exhume's `golden.py`). `rp.py verify` replays a session in the
port and compares its digests with the golden. No game data is in the golden, so it can be
committed. A golden records the recording's hash, the replay build's, and the session's
starting saved game, and reads as stale when any of them changes.

### 2.7 CI

The game is not in the repository. CI fetches an age-encrypted bundle (the game, the toolchain,
the character) from a private repository with a read-only deploy key, then:
- builds the port on Ubuntu (gcc, clang) and macOS;
- runs the gate in DOSBox-X;
- verifies all 51 sessions against their goldens on Linux gcc, Linux clang, macOS, Windows
  gcc and Windows clang.

Locally, a pre-push hook runs the gate and three sessions in about two minutes.

## 3. What made the port differ from DOS

Each of these was found by a dump that differed, and fixed so that the dump became identical.

### Out-of-bounds reads that DOS answers from its memory layout

The game reads past arrays, and DOS answers with whatever its linker put next:
- `FountainWishes` is compared over 10 entries of a 5-entry table;
- `MonsterInvIndex[-1]` and `MonsterFlags[-1]` for a classless creature read the end of the
  table before;
- `lstack[-1]` in the conversation interpreter reads the caller's saved DI and SI, which only
  the disassembly of the stack frame reveals.

Fix: reproduce DOS's memory layout. The uninitialised globals are one block in DOS's order
(`gen_bss.py`), the abused tables are packed blocks at DOS's offsets (`gen_block.py`), and the
interpreter's stack read is given the compiled code's answer.

**Lesson:** "out of bounds" in the original means "whatever the compiled program put there".
Ask the binary, not the source.

### Uninitialised locals

A local the game never sets reaches a file or a dump with whatever was on the stack, so DOS and
the port differ, and the port differs between `-O0` and `-O3`. `STACK_JUNK_FILL` gives such a
local a fixed value in the replay build and the port, and expands to nothing under Turbo C, so
the gate still passes.

### Argument evaluation order

`GAME.EXE` is compiled with Turbo C's `-p` (Pascal calling convention), which evaluates
arguments left to right; `U.EXE` uses cdecl, right to left. C leaves the order unspecified:
clang matched by luck, gcc swapped two random draws passed as x and y. Read the order from the
compiled code, then find every call with two side-effecting arguments (a clang AST scan).

### `farcoreleft()` and the load segment

`GAME.EXE` records how much far memory is free. A recording therefore only replays in a DOS
that loads the program at the same segment, and **every recording has to be made again when the
replay build's code changes size**. The emulators' memory layout had to be pinned
(`tests/replay/dosbox-x.conf`): DOSBox-X loaded the game 26 KB higher than js-dos, through its
low-memory padding and a longer environment.

### The DGROUP paragraph

The generator of the port's DGROUP table had DGROUP's paragraph as a constant. When a fix grew
the replay build by 64 bytes, a quarter of the symbols stopped matching, silently. Keep one
copy of such a number, read it from the map, and check every other copy against it.

### The port's own platforms

Problems that appeared only on one host, which no amount of DOS knowledge predicts:
- **clang's alignment assumption.** A global array of 16 bytes or more is assumed 16-byte
  aligned, even through an `extern`, and written with aligned SSE stores. The game's arrays
  sit at odd DOS offsets: a crash at `-O2` only. Every extern is declared with alignment 1.
- **Apple's linker** leaves undefined a `.set` alias into a zero-filled block, and refuses a
  pointer at an unaligned address in initialised data. The BSS blocks are data on macOS; the
  port's own tables keep the host's alignment.
- **An Apple system header resets `#pragma pack`.** The port packs every game struct, as Turbo C
  did, through a force-included header. A system header included after it switched packing
  back to the default, so on macOS one file read two pointers at the wrong offsets. The system
  headers are now included before the pragma, and the file checks the layouts at compile time.
- **A failed build that looked like a pass.** A test script built the port, ignored the
  compiler's exit status, and ran the old binary left in the build folder. Check the build's
  exit status, not whether an executable exists.

## 4. Test set-ups through a save editor, not cheats

A session that needs to start somewhere (a place, items, a quest's state) gets its starting
saved game from `tools/u6save.py`, which writes the game's own formats. DOS's recording and
every replay start from that same saved game, so the session is still proved against DOS. A
cheat in the port would not replay in DOS. The editor also turns claims about the original into
reproducible sessions.

Surprises a set-up has to know about:
- the character starts in combat mode (saved in the game state), and walking onto an entrance
  does nothing in combat mode, so most sessions press `b` first;
- Lord British asks the copy-protection questions unless his conversation flag 7 is set;
- Talk needs the person adjacent;
- an egg hatches only more than 8 tiles from the party, out of sight.

## 5. Key feeders and their timing traps

- **Never type in real time.** DOSBox-X's AUTOTYPE types from a host thread: keys arrive after
  a varying number of frames and are lost now and then. `U.EXE` seeds `rand()` from the clock
  and draws every frame, so even character creation came out different each run. KEYFEED.COM,
  a small TSR (`tools/keyfeed.py`), offers each key after a fixed number of the program's own
  keyboard polls and reports a fixed date and time. Every recording of a script is then the
  same file, on any host.
- **The game's keyboard buffer holds one key.** `KBD_GetKey(1)` keeps only the last key, so a
  script that does not wait for the game loses keys whenever it is busy. Each key waits until
  the game has taken the one before.
- **A port trial is not the DOS run.** The random generator also draws for animations each
  frame, so a trial keyed by real time draws other numbers than DOS keyed by its polls. Try a
  script in the port and read its screens (`rp.py show`), but only the DOS recording says what
  happens.

## 6. The mouse: port recordings replayed in DOS

Key feeders cannot drive the mouse. The port records a session with the mouse in DOS's
recording format, and the replay DOS build replays it. A port recording proved in DOS is as
good as a DOS recording.

## 7. Fixes behind port-only flags

The code review found faults in the original (`docs/CODE_REVIEW.md`). The port fixes the
serious ones, each **off by default** (`U6_FIX(f)`, under `#ifndef __TURBOC__`): off, the port
plays exactly as DOS, and all 51 sessions prove it. Each fix is tested by replaying DOS's
recordings with it on: the sessions that never reach the fault stay identical to DOS, and the
session written for the fault shows the corrected behaviour. A player turns fixes on in the
settings screen (F11).

## 8. Deterministic videos

`u6 --replay DIR --speed 0 --hidden --video bug.mp4` turns a recording into a video. Frames are
taken when the replay's clock advances, at the same point of the game every run, so the same
recording always gives the same video, at any replay speed. A player's bug report is a
recording; the video and the replay come from it.

## 9. Review, then confirm by playing it out

Every fault the review claimed was turned into a session and played. The claim changed often:
- **CR-006** (lens beam at the edge of the view): milder in practice; one beam is missing, and
  the corruption needs an NPC in one particular cell.
- **CR-007** (full object table): worse; a test lost 1,111 objects, including all of Britain's,
  at the next save.
- **CR-010** (the map's wrap-around seam): worse; a ship at each edge of the ocean put the
  object list out of order.
- **CR-012** (shrine eggs): unreachable in the shipped game; every shrine has one egg.
- **CR-022** (dropping part of a stack): different from the claim; it takes the items from the
  first stack of that type, so dropping torches can put a lit one out.

**Lesson:** a code review produces hypotheses. Only a recorded session turns one into a fact.

## 10. The practical limits

- **Memory.** Long DOS runs and port replays in WSL were killed when memory ran low. Run one
  heavy job at a time.
- **Disk.** Dumps are large (the long run's is 1.1 GB). The scratch folders reached 66 GB.
  Delete a run's dumps once it is verified; keep only the goldens.
- **Background runs stop.** A run interrupted by the machine, or stopped by hand, left stale
  temporary saves that broke the next replay. Clear the output's saved game before each replay.
- **Orphaned processes on Windows.** Stopping a job can leave DOSBox-X or a script loop
  running. Check for them after every stop.
- **Rate limits.** Anonymous requests to GitHub's API from shared CI runners fail now and then.
  Authenticate them.

## 11. Savage Empire and Martian Dreams

Both are Worlds of Ultima games by Origin (1990, 1991) on the Ultima VI engine. ScummVM's
Ultima VI engine (formerly Nuvie) runs all three games from the same code, which shows how much
they share. Nothing below has been tried yet: it is a plan, with what to check first.

### What should carry over

- **The OSI library** (files, keyboard, LZW, mouse, timer, random numbers, PC speaker), its C
  rewrite and its emulator tests (`port/tests/*_diff.py`), if the games link the same library.
  Compare the library's routines in each EXE against Ultima VI's first.
- **The graphics and music drivers** (`port/gfx/mcga.c`, the AdLib driver), if their driver
  files are the same or close. Compare the `.DRV` files byte for byte.
- **The object and area code, the conversation interpreter, the schedule code**: the engine's
  core. The decompiled names and `docs/FINDINGS.md` should carry over where the code matches.
- **The replay hooks** (`SRC/rpgame.h`, `SRC/hookgame.h`): the same inputs, at the same kind of
  points.
- **u6save's formats** (OBJLIST, the area files), as far as each game's saves match them.

### What each game changes

Its own `GAME.EXE` with game-specific systems: Savage Empire's tribes, crafting and its
different party; Martian Dreams' Victorian-era Mars, its own items and machines. Their own data
files, conversation scripts and maps. Possibly a different introduction and character creation.

### Is a byte-identity gate likely?

Check first whether the games were built with the same Turbo C 2.0 and MASM. Turbo C 2.0 leaves
its copyright string at the start of DGROUP ("Turbo-C - Copyright (c) 1988 Borland Intl."), and
its start-up code and library routines are recognisable. If it is the same compiler, the same
decompile-and-gate method applies, and Ultima VI's decompiled functions are a starting point for
each matching function. If not, the gate needs that compiler.

### An estimated plan

In the order this project took:
1. Identify the compiler and libraries; set up the gate with the original toolchain.
2. Decompile `GAME.EXE` function by function, reusing Ultima VI's C where the code matches,
   until the gate passes.
3. Build the replay DOS build; record sessions with KEYFEED.
4. Port: generate the BSS and DGROUP tables, reuse the OSI library and the drivers, write the
   game's DGROUP in DOS's layout.
5. Prove the port against DOS session by session, then make goldens and CI.
6. Review the code, play each claim out, and fix the real faults behind port-only flags.

The tools to generalise: `rp.py` (game names, sessions, the character stage), `u6save.py` (the
save formats), `gen_dgroup.py` and `gen_bss.py` (their inputs are the map file and `BSS.ASM`),
and `sessions.toml`.

### The same review on those games

Running Ultima VI's code review on the shared code would show which of its faults (CR-001 to
CR-022) the later games still have. Where the code is shared, the same sessions, adapted to
each game's map, would prove it.
