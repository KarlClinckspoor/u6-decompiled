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

126 sessions (`tests/replay/sessions.toml`), each a key script recorded in DOS or replayed there:
walking, combat, conversation, spells, shops, ships, the balloon, the dungeon, dusk and dawn,
camping, saving and reloading, the endgame, one for each fault the code review found, and, since
2026-12-28, the everyday commands: moving, dropping, wearing, doors and keys, levers, horses, food,
and each thing that can be used. One long run plays for 2,079 checkpoints, and one plays the whole
quest from the throne room to the ending, 5,345 checkpoints.

The sessions prove `GAME.EXE`. `U.EXE` (the menu, introduction and character creation) and
`END.EXE` (the ending) are ported from the same gate-checked C and play in the port, but have
no replay build and sessions of their own yet: that is the next step of the proof.

A session proves only the code it runs. `tools/coverage.py` (Linux, gcc) replays them all in a
build with counters and writes [COVERAGE.md](COVERAGE.md): what they run, and each function none
of them reaches. In Martian Dreams that page showed that none of 33 sessions had looked at,
picked up, dropped, moved or worn anything. A long script does not show such a gap; the page does.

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
- verifies every session against its golden on Linux gcc, Linux clang, macOS, Windows gcc and
  Windows clang.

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

**The index a compiler may discard.** `visible.c` reads its 40x40 tables through their first row,
`AreaTiles[0][AreaOffset]`. The memory is there, but C lets a compiler assume an index below 40.
All of Ultima VI's sessions passed with that form, and so did Savage Empire's; in Martian Dreams'
port gcc -O3 dropped the squares past the first row. All three now index the whole table
(`AREA_SQ`; the original tokens under Turbo C). UBSan had listed these sites here in November,
and they were set down as harmless: a passing replay clears one build by one compiler, no more.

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
`python3 runtime/tools/argorder.py` is that scan: it follows the calls, so `RandomX(...)` counts as a
draw, and it fails on every place that is not in a list of harmless ones with a reason
(`tests/argorder.txt`). It runs in CI. Of the nine places it was written for, four in U.EXE's intro
had been seen before and left as cosmetic; frames compared one by one do not agree.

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
plays exactly as DOS, and all the sessions prove it. Each fix is tested by replaying DOS's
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

Both Worlds of Ultima games (Origin, 1990 and 1991) run on the Ultima VI engine, and both are
already decompiled, with gates that rebuild their programs byte for byte (`../u6se-decompiled`,
`../u6md-decompiled`). Their compiler is Turbo C++ 1.00, not Ultima VI's Turbo C 2.0, and Martian
Dreams' `GAME.EXE` has 17 VROOMM overlays. How the engine changed from game to game, and why, is
in `../u6md-decompiled/docs/ENGINE_EVOLUTION.md`.

The plan for their native ports is [docs/PORTING_SE_MD.md](PORTING_SE_MD.md): what carries over
from this port (the DOS arena, the OSI rewrites, the VGA driver, of which Savage Empire's is a
96% match; the whole proof chain), what each game needs new (STRAX.DRV's AdLib layer, EMS, the
title drivers, MD's overlay buffer and stub entries), one shared runtime instead of three forks,
the order of the work and the risks.

### The same review on those games

Running Ultima VI's code review on the shared code would show which of its faults (CR-001 to
CR-022) the later games still have. Where the code is shared, the same sessions, adapted to
each game's map, would prove it.
