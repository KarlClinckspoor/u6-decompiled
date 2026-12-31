# Ultima VI, native port (branch `portable`)

The game's own C compiled for Windows, Linux and macOS on SDL2: `GAME.EXE`'s (`SRC/`) and `U.EXE`'s
(`SRC_U/`: the title, the main menu, the introduction, the gypsy's character creation, the
transfer of a character) and `END.EXE`'s (`SRC_END/`: the ending), the same files that still build byte-identical programs for DOS,
with the DOS pieces they need rewritten in C under `port/`: the OSI assembly libraries,
the MCGA graphics drivers, the AdLib music driver, DOS files and memory. On top: a settings
screen over the game (F11) and a recording of every session that replays exactly.

You need your own copy of Ultima VI (the GOG version works): the port reads the game's data
files from its folder and never writes there.

## Building

Ready-made builds for Windows, Linux and macOS (Apple Silicon) are on the repository's
Releases page. On macOS the download is not signed by a registered developer, so macOS refuses
to start it at first. In Terminal, in the folder you unpacked it in:

    xattr -dr com.apple.quarantine u6port-macos-arm64
    ./u6port-macos-arm64/u6 --data "/path/to/Ultima 6"

(or allow it under System Settings, Privacy & Security, "Open Anyway", once for `u6` and once
for `libSDL2-2.0.0.dylib`).

The port lives on the `portable` branch, so check it out first (the commands below run
from the repository's top folder):

    git fetch origin
    git checkout portable

Linux, and Windows' WSL (Debian/Ubuntu: `sudo apt install cmake ninja-build clang libsdl2-dev`;
under WSL the window opens through WSLg, Windows 11 or a recent Windows 10):

    cmake -S port -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build
    ./build/u6 --data "/path/to/Ultima 6"

Under WSL the game folder can stay on the Windows side, e.g.
`--data "/mnt/c/GOG Games/Ultima 6"`.

Windows, with MSYS2 (UCRT64 shell: `pacman -S mingw-w64-ucrt-x86_64-{gcc,cmake,ninja,SDL2}`):

    cmake -S port -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build

then copy `SDL2.dll` (from the MSYS2 `ucrt64/bin` folder) next to `build/u6.exe`.

Windows, cross-compiled from Linux (`apt install mingw-w64`, and SDL2's
`SDL2-devel-2.x-mingw.tar.gz` from its GitHub releases):

    cmake -S port -B build-win -G Ninja -DCMAKE_BUILD_TYPE=Release \
          -DCMAKE_TOOLCHAIN_FILE=$PWD/port/cmake/mingw64.cmake \
          -DSDL2_DIR=/path/to/SDL2-2.x/x86_64-w64-mingw32/lib/cmake/SDL2
    cmake --build build-win

and put `SDL2.dll` (from `SDL2-2.x/x86_64-w64-mingw32/bin`) next to `u6.exe`.
MSVC's own compiler does not take the game's C89; clang-cl does.

macOS (Xcode's command line tools, and Homebrew: `brew install cmake ninja sdl2`):

    cmake -S port -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build
    ./build/u6 --data "/path/to/Ultima 6"

The DOS build is unchanged: `python3 tools/dosbuild.py --tools DIR` builds `GAME.EXE` with
Turbo C 2.0 and MASM in a headless DOSBox and checks that it is identical to the reference.

## Playing

`u6 --data FOLDER` the first time (the folder with `MAPTILES.VGA`, `U6PAL`, ...); it is
remembered. Without `--data` the port also looks in the current folder, `U6_DATA`, and the
usual GOG folders.

- **Home folder**: settings (`u6port.cfg`), your saved game (`SAVEGAME/`), recordings and
  backups. `%APPDATA%\u6port` on Windows, `~/.local/share/u6port` on Linux; `--home DIR`
  chooses another. The game's writes go here; files it has not written are read from the
  game folder.
- **Back to previous save** (F11's Game tab). The game writes a save file by file over the one before, so a
  crash, a power cut or a full disk in the middle leaves files of two saves, in DOS too. Before each save
  the port therefore copies the complete save that is there to `backups/last-save.tar` in the home folder.
  There is one such copy: it is replaced only by another complete save, never by half of one. The row
  shows when that save was made, and asks before it goes back. The port then starts again from it. What you
  did since is lost, but the saved game it replaces is moved to `backups/SAVEGAME-DATE/`.
  After a save that was cut short, the settings screen opens by itself on that row: at the next start, or
  at once when the disk was full. Close it to play on with the saved game as it is; if you then save, the
  copy also stays as `backups/last-save-DATE.tar`. By hand: any archive program opens the `.tar`; its
  `SAVEGAME` folder goes in the home folder, in place of the one there.
- **The main menu**: as `ULTIMA6.EXE` does in DOS, the port starts with `U.EXE`: Lord
  British's title and the bedroom, then the main menu (Introduction, Create a Character,
  Transfer a Character from Ultima IV or V, Acknowledgements, Journey Onward). A new
  character goes on with the introduction, the moongate and the game; Journey Onward
  goes to the game. With the setting "Main menu at start" off (or `--game`), the port goes
  straight to the game when the saved game has a character. A saved game without one
  always starts with the menu, as `GAME.EXE` sends you back there in DOS.
- **The ending**: when the lenses are placed on the Codex, `GAME.EXE` runs `END.EXE` with
  the time spent in Britannia; the port plays it in its place (the kings and the lenses,
  the Codex among the stars, the sixteen pages of the text, the congratulations), and
  ends there as DOS did. `--ending Y,M,D` plays it on its own.
  To transfer a character, put Ultima IV's `PARTY.SAV` or Ultima V's `SAVED.GAM` in the
  home folder and choose drive C (the port's only drive).
- **Music**: the AdLib music, in the menu and the introduction and in the game
  (`port/sys/adlib.c`: the U6ADLIB.DRV driver in C on an emulated OPL2, Nuked OPL3).
- **Your own keys** (F11's Game tab, Keys). A list of the game's commands, each with its key. Choose one, press
  Enter, then the new key. If another command has that key, the two are swapped; if none has it, the
  command's old key does nothing. Delete gives a command its original key again, "Original keys" gives them all.
  Your keys count only where the game waits for a command: names and conversations, yes/no questions,
  "more" prompts and menus keep the original ones. While a command waits for its target, its key again confirms
  the target, as in the original; Enter and the command's original letter do too. A key that already does
  something there goes on doing that, so confirm with Enter or the original letter: the directions, Space, Tab,
  digits, F1 to F10, `*` `/` `+` `-` `` ` `` `~`, Alt with a command's letter, and Y and N.
  F11, Alt+Enter, Alt+F4 and Esc cannot be given to a command. Recordings hold the original keys, so a replay does
  not depend on yours. The changes are the `keys=` line of the settings file.
- **Known limit: typed text assumes a US keyboard.** On another layout, letters come out right, but some punctuation
  is wrong or missing.
- **F11**: the settings screen; the game is paused while it is open.
  - Display: fullscreen (also Alt+Enter), window scale, 4:3 aspect, whole-number scaling; the port's version.
  - Sound: the PC speaker effects and their volume; the music and its volume.
  - Game: the game's speed and the two rows that go with it ("Game speed", below), the game
    folder, recording on/off, the Hero's journey on/off, the main menu at start, show the screen at
    start, Keys and Back to previous save (above), New game (your
    saved game moves to `backups/` and the game folder's own, as installed, comes back), and
    Open in Cartographer: the game's maps in your browser
    ([Ultima Cartographer](https://karlclinckspoor.github.io/UltimaCartographer/)), with the
    Hero's journey since your last new game drawn on them. The log stays on your computer: the
    port writes `cartographer.html` in the home folder, and that page hands it to the site in
    the part of the address that browsers do not send.
  - Replay: the recordings, to watch; while one plays, its speed and "take over". What you save
    after taking over is kept in `backups/SAVEGAME-takeover-...` when the port ends; your own
    saved game is not touched.
  - Fixes and Enhance: each fix and each enhancement on or off, with a row that turns them
    all on or off, and the selected one's description underneath. The choice is saved as
    `fixes=` and `enhance=` and applies at the next start, because a session keeps its set
    (its recording carries it). A row whose saved choice differs from the running session's
    says "On, next start" or "Off, next start".
  - The volumes and the game speed are sliders: Left and Right step them, a click on the bar
    goes there.
- Saving and loading are the game's own: Ctrl+S saves (it asks first), Ctrl+R goes back to
  the last save, Alt+X or Ctrl+Q quits. Neither quitting nor closing the window saves.

## Game speed

DOS's `GAME.EXE` waits for the PC's timer, 18.2 ticks a second, so a faster PC never made it faster.
Three rows of F11's Game tab change the port's waits, at once, while you play. All are off by
default, and off the port keeps DOS's pace exactly:

- **Game speed** (`game-speed=` in `u6port.cfg`): 100% (DOS) to 800%. Every wait for a tick is that
  much shorter. These keep their own pace: the music; the PC speaker's effects, whose busy loops
  make the sound; whatever waits for such an effect (a missile's flight, a blow, most of a fight's
  time); a replay, which has its own speed; the title, the menu, the introduction and the ending.
- **Idle at normal pace** (`idle-normal=`): while the game only waits for a key, water, fire and
  idle characters keep 18.2 frames a second, at any speed.
- **Wake on key** (`wake-on-key=`): a key or a click ends such a wait at once, not at the next tick
  (up to 55 ms at 100%).

Idle frames draw from the game's random numbers, as in DOS, where a player who waits longer gets
other dice rolls. So the same keys at another speed can lead to other rolls. Recordings are not
affected: a session played at any speed, or with the speed changed on the way, replays the same.

At the map and in menus the game keeps only the last key pressed while it was busy, as DOS did.

The code is in `port/sys/timer.c` (`osi_set_pace`, `OSI_delay`).

## Fixes of the original's faults

The port can fix the faults the code review rated critical or high (docs/CODE_REVIEW.md), and four smaller ones, all at once:
`--fixes all`, `fixes=all` in `u6port.cfg`, or the settings screen's Fixes tab (F11). They are
**off by default**, and off the port plays exactly as DOS.

On, they correct 23 faults. The nine critical ones:
- the vortex cube ending the game for eight potions;
- the inventory hang;
- the spell cast at a map target;
- the powder keg blowing up whatever takes its place;
- the healer raising the wrong body;
- the lens beams drawn outside the view;
- objects lost when an area is too full;
- the fountain's empty wish;
- the object order where the map wraps.

The ten high ones:
- thieves that never steal;
- a rune that frees a shrine of only one gargoyle egg;
- archers without ammunition standing still;
- stacks weighing exactly 255 counting as immovable;
- free casts after paging the spellbook;
- Pickpocket wrapping karma to 251–255;
- control lost after dismissing a companion in combat;
- "look" in a Seance running another NPC's script;
- objects just across a region boundary not seen for a few steps;
- dropping part of a stack taking from the wrong stack.

The four smaller ones: `fishing-water`, `explosion-area`, `egg-modes` and `submission-amulet`
(`--fixes list` describes each).

Enhancements, which change what the original does by design, are turned on apart from the fixes:
`--enhance NAMES` or `all`, `enhance=` in `u6port.cfg` (`--enhance list`), or the Enhance tab (F11):
- `moonstone-guard` asks before a moonstone is buried;
- `grouped-finds` lists identical found items once ("throwing axes (7x)");
- `look-tile` makes Look list everything on a tile;
- `choose-get` lets the arrow keys choose what Get takes;
- `get-list` is `choose-get` with whole names, and tables offered only when nothing else is there;
- `click-keys` uses a key clicked in the inventory, asking on what;
- `bump-doors` opens a door walked into, with the party's key if it is locked;
- `get-to-bag` makes Get fill the bag open in the inventory view;
- `click-use` uses whatever is clicked in the inventory that can't be readied and has a use.

A session played with fixes is recorded with them and replays with them. What each one does,
how they are built (port-only lines in SRC, so GAME.EXE stays identical) and how they are tested:
[docs/port/FIXES.md](FIXES.md); `u6 --fixes list`.

## Recordings and replays

Every session is recorded (unless turned off), the black box: `recordings/YYYYMMDD-HHMMSS/`
in the home folder holds `RECORD.OUT` and `stage/`, a copy of the saved game the session
started from. All are kept while the Hero's journey (below) is on, as it is by default; with it
off, the newest ten, and those the journey logged. The game's exit, closing the window and a crash all
close the recording, so a crash can be replayed up to the moment it happened. A replay copies
`stage/` into a temporary folder (your own save is never touched) and feeds the game the
recorded inputs; the port exits at the end of the recording, unless you take over (F11,
Replay) and play on from there.

The recorder is Exhume's `runtime/replay/replay.c`, the same code the replay DOS build runs
(docs/replay.md), so a port recording and a DOS recording are in the same format. It records
every value the game's own code reads from outside: the keys, the mouse, the random seed, and
the few machine values the game asks DOS and the BIOS for (the DOS version, the drives, the
memory). The timer ticks are not among them: they only pace the game, so a replay runs on a
virtual clock, as fast as you ask. Because the game's C is compiled as Turbo C saw it (16-bit
`int`, packed structs, Borland's random generator, the DOS memory layout where the game
depends on it), a recording made on Windows replays identically on Linux and the other way
round.

    u6 --replay 20261025-093612           # a recording in the home folder, at its own pace
    u6 --replay DIR --speed 0 --hidden    # as fast as possible, no window
    u6 --replay DIR --out OUT             # run it in OUT, writing its dumps (STATE.OUT) there
    u6 --record DIR --keys "..."          # a test session, with dumps; F9 ends it
    u6 --replay DIR --speed 0 --hidden --video bug.mp4   # a recording as a video

A player who finds a bug can send the recording folder (`RECORD.OUT` and `stage/`). Replayed
with `--video`, it becomes a video at the game's real pace, whatever the replay's speed: at
`--speed 0` it takes seconds, and it can also be made while watching it in the window at 2, 4
or 8. The frames are taken when the replay's clock advances, at the same point of the game every
run, so the same recording always gives the same video. They show the game's screen without the
port's overlay. The game's music is in the video, at the volume of the settings screen, each song
from the frame at which the game started it; the PC speaker's effects are not. While a session is
filmed, nothing is heard. ffmpeg must be installed (or named by `U6_FFMPEG`). A recording made with fixes
or enhancements replays and films with them.

A `--record` session also writes the state dumps (`STATE.OUT`, docs/replay.md) at every key,
mouse button change and at its end; its replay with `--out` writes the same dumps, and
`tools/replay.py compare` (or `python tools/rp.py port-self OUT`) compares them.

### The Hero's journey

With "Hero's journey" on (the settings screen's Game tab; `journey=` in `u6port.cfg`; on by
default), each recorded session also writes `journey.jsonl` beside its `RECORD.OUT`: where the
party was on every turn, for drawing the journey on a map. The first line names the fields and
the build (a hash of the program). Each other line is one entry:

    [turn, event, x, y, z, time, type, party, rng]
    [118,"turn",307,349,0,"0161-07-04 08:13",410,4,2882339]

- `event`: `turn` (a turn ended), `start`, `new` (instead of `start`, for a game never played: its
  clock is still at 08:00 on 4 July 161; logs made before 2026-12-28 have `start`), `save`, `restore`, `teleport` and `level` (the new
  place, after a teleport or a ladder, hole or entrance), `moongate` and `redgate` (the old
  place; a `teleport` follows), `orb` (the Orb of the Moons made a gate), `death`,
  `resurrect`, `ending`.
- `x`, `y`, `z`: the vehicle's place when aboard; in combat the Avatar's; otherwise that of the
  member the player leads with. `type`: that object's type, so a ship, skiff or balloon shows.
- `rng`: the random generator's state, which two different runs do not share for long.

Any recording gives its journey later, also one made with the journey off:

    u6 --replay REC --speed 0 --hidden --journey FILE

A replay of a recording that has a `journey.jsonl` is checked against it, entry by entry. The log
(`u6port.log`, and stderr) says that it matches, or the first turn where it differs, and the
port then exits with code 3. A recording is only sure to replay exactly on the build that made
it: a later one replays it the same unless it changes how the game plays or what it reads.

The hooks are `HOOK_JOURNEY` in `SRC/hookgame.h`, nothing in the DOS builds, and
`port/game/journey.c`, which only reads the game's variables, so the log does not change a game
or its replay.

## Options

    --data DIR          the game folder (remembered)
    --home DIR          where settings, saved games and recordings go
    --replay REC        play a recording (a folder, or a name in recordings/)
    --out DIR           with --replay: run it in DIR and write its dumps there (tests)
    --speed N           replay speed: 1, 2, 4, 8, or 0 for as fast as possible
    --journey FILE      write the Hero's journey to FILE, of a replay too
    --record DIR        record this session into DIR, with dumps; F9 ends it (tests)
    --dos-replay FILE   replay a RECORD.OUT (the replay DOS build's or the port's) from the
                        saved game in --home, writing STATE.OUT there (docs/replay.md)
    --no-recording      no black box recording this time
    --hidden            no window (replays, tests)
    --settings          open the settings screen before the game
    --scale N, --fullscreen, --no-aspect, --no-integer, --no-audio
    --menu, --game      start with the main menu (U.EXE), or with the game
    --new-avatar SPEC   make the character without the gypsy (tests): NAME[,M|F[,PORTRAIT[,VIRTUE]]]
    --ending Y,M,D      play the ending (END.EXE), as after Y years, M months and D days
    --screenshot FILE   write the screen as a BMP when the session ends (tests)
    --run-ms N          end the session after N ms (tests)
    --fixes LIST        fix the original's faults: all, none, or names (--fixes list;
                        docs/port/FIXES.md); off by default. With --dos-replay (tests) a DOS
                        recording is replayed with them
    --enhance LIST      changes to the original's design: all, none, or names (--enhance list
                        describes them; docs/port/FIXES.md); off by default
    --keys SCRIPT       type keys at given times (tests): "1500:up 2000:a 2500:^s"; each
                        key waits until the game has taken the one before. The mouse too, in
                        the game's pixels: MS:mouse:X,Y moves it, MS:click:X,Y and
                        MS:rclick:X,Y click (a mouse is there even with --hidden)
    --farcore N         farcoreleft() at most N (tests: the replay DOS build's figure, so that
                        a session recorded in the port replays in DOS)
    --feed SCRIPT       keys typed as KEYFEED.COM types them in DOS ("GAP:AX ...", counted in
                        the game's keyboard polls), with DOSBox-X's mouse and drive Z:. With
                        --seed and --cpuspeed (DOS's), a session recorded in the port is the
                        DOS recording, checkpoint for checkpoint (tests: rp.py port-record of a
                        `feed` session); with an enhancement on it differs only where that acts
    --seed N, --cpuspeed N   the random seed and the delay calibration (tests: DOS's)
    --video FILE        the session as a video (an .mp4 through ffmpeg, or U6_FFMPEG), one
                        frame per tick of the game's clock (18.2 a second), 640x400, without the
                        overlay: a replay's plays at the game's own pace however fast it ran, and
                        is the same at any --speed. It only reads the screen

## How it is put together

- `SRC/u6port.h` (over Exhume's `portable.h`, from the `exhume/` submodule): the only kind of change to the shared sources. Explicit widths
  (`int16`, `uint32`, ...) and a few macros (varargs, a pointer kept in an integer, the
  music driver's far call, a string literal the game writes into) that expand to exactly
  the original tokens under Turbo C. `SRC/u6.h` includes the port's prototypes on the host
  only.
- `runtime/`: the shared runtime of the engine's ports (the `u6-runtime` submodule, also for
  Savage Empire and Martian Dreams; `runtime/README.md`). Its `include/compat.h` is
  force-included in the game's files on the host: the memory-model keywords go away,
  `MK_FP`/`FP_SEG`/`FP_OFF` and the far heap work on a 1 MB DOS arena (`runtime/sys/dosmem.c`),
  Borland's library names are provided, every struct is packed; it includes
  `port/include/gamecompat.h`, Ultima VI's own declarations. The runtime also holds the DOS
  file system (`sys/dosfs.c`), the fixes' parsing (`sys/rtfixes.c`), the settings screen and
  file (`ui/`), `plat.h` and its SDL2 backend (`platform/`) and Nuked OPL3. Ultima VI gives it
  its names (`port/sys/rtgame.c`) and its fixes (`port/sys/fixes.c`).
- Data layout: the game's uninitialised data is one block in DOS's order
  (`port/sys/bss.c`, from `port/tools/gen_bss.py`), and two files keep DOS's exact layout as
  packed blocks (`port/tools/gen_block.py`): `gamestat.c` (the saved game's state block)
  and `monsdata.c` (read past its tables for creatures that are not monsters).
- `port/sys/`: the OSI library (files, LZW, random, timer, keyboard, mouse, speaker) and
  the DOS interrupts, in C (`docs/port/OSILIB.md`); `portmain.c` (start-up)
  and `session.c` (home folder, recordings, replays).
- `port/gfx/mcga.c`: the MCGA driver U6MCGA.DRV in C (`docs/port/MCGA_DRIVER.md`).
- `port/u/`: `U.EXE` in the port. Its C (`SRC_U/`, with `SRC_U/u6port.h` as `SRC/` has)
  is compiled with its public names renamed `U_*` (`uport.h`, `urename.h`), so that both
  programs live in one executable; `uprot.h` (prototypes) and `ubss.c` (its uninitialised
  data in DOS's order) come from `port/tools/gen_u.py`. `ugfx.c` is its graphics driver
  MCGADRV.BIN in C (`docs/port/U_DRIVER.md`), `osilib/` its OSI library in C
  (`docs/port/U_OSILIB.md`), `urun.c` the rest (LoadZFile, the DOS handlers, the code its
  noise effects read). `U.EXE`'s exec of `GAME.EXE` goes on with the game in the same
  process; `GAME.EXE`'s exec of `ULTIMA6.EXE` restarts the port with the menu.
- `port/end/`: `END.EXE` in the port, the same way: its C (`SRC_END/`) with its names
  renamed `E_*` (`eport.h`, and `erename.h`, `eprot.h`, `ebss.c` from
  `port/tools/gen_u.py --prog end`). It links the same OSI library, LoadZFile and graphics
  driver as `U.EXE`, so it uses their ports in `port/u/` (the library's names stay `U_*`);
  `lib/stars.c` is its starfield (`stars.asm`) in C, `erun.c` runs it. `GAME.EXE`'s exec of
  `END.EXE` runs it in the same process, after the session (the ending is not recorded).
- `port/sys/adlib.c`: the AdLib driver U6ADLIB.DRV in C, run at 60 Hz in the audio
  callback, through Nuked OPL3 (`runtime/third_party/nuked-opl3`, LGPL 2.1).
- Recording and replaying: Exhume's `runtime/replay/replay.c` (in `exhume/`), with the port's
  bindings (`port/include/rpport.h`, `port/game/rpport.c`); `port/ui/newchar.c`: a
  character without U.EXE's screens (tests, `--new-avatar`).
- Not ported: the other music drivers (Roland, CMS, Tandy, ...: the port plays AdLib), the
  graphics modes other than VGA. The parts in `U.EXE` and `END.EXE` are not recorded; the
  recording is the game's. Their screens are compared with DOS's one by one instead
  (`port/u/utest.c`; tests/replay/README.md, "The title, the menu, ...").

## Tests

- `port/tests/run_osilib_tests.sh`: the C OSI library against the original routines of
  `GAME.EXE` run in unicorn (`pip install unicorn`), and unit tests.
- `python3 port/tests/mcga_diff.py`: the C MCGA driver against U6MCGA.DRV in unicorn.
- `python3 port/tests/ugfx_diff.py`, `python3 port/tests/uosi_diff.py`: `U.EXE`'s graphics
  driver and OSI library against MCGADRV.BIN and `U.EXE`'s own routines in unicorn.
- `python3 port/tests/adlib_diff.py`: the AdLib driver's OPL writes against U6ADLIB.DRV's,
  every song.
- Replays: `python tools/rp.py port-self OUT [--all]` records a session with `--record` and
  `--keys`, replays it with `--out`, and compares the dumps and the saved games; then the same
  keys as a black box session, whose replay must leave the same saved game.
  `python tools/rp.py port-check OUT --all` replays DOS's recordings in the port
  (docs/replay.md); with `--fixes all`, with the fixes on (docs/port/FIXES.md); with `--video
  DIR`, also a video of each build's replay (REC-VARIANT.mp4; `build/videos` is outside git).
  Since the port replays DOS's recordings identically, the video is DOS's run. `rp.py port REC
  OUT --session S --video FILE` makes one alone.
  `python tools/rp.py port-record OUT SESSION [--fixes LIST]` records a session in the port
  from its stage: its `port_keys` (the mouse) or its `keys`; without fixes the recording
  replays in DOS (`rp.py check OUT2 --session SESSION --rec OUT/rec/RECORD.OUT`).

### Goldens, make test and the pre-push hook

- `python tools/rp.py verify [NAME ...|all] [--all]` replays the sessions in the port and
  compares them with their DOS goldens (tests/replay/golden/; tests/replay/README.md,
  "Goldens"). No DOS is needed. `rp.py golden` makes the goldens from two DOS runs.
- `make test` runs the gate, the port build and its tests, then every session against its golden.
- `sh tools/install-hooks.sh` (once per clone) makes every `git push` run `tools/prepush.sh`
  first, a few minutes:
  - the gate;
  - three short sessions (`smoke`, `cr016`, `savereload`) in this machine's build: win-gcc from
    Git Bash, linux-gcc on Linux.

  `git push --no-verify` skips it. `U6_PREPUSH_SESSIONS` and `U6_PREPUSH_VARIANT` choose
  others.

### CI

`.github/workflows/accuracy.yml` checks the port against DOS on GitHub's runners, in three jobs:
- **build:** the port on Ubuntu (gcc, clang) and macOS (clang, Apple Silicon). It needs no data,
  so forks' pull requests run it too.
- **gate:** `tools/gate.py check` on Ubuntu, with snap DOSBox-X: the three programs rebuilt with
  the original toolchain, byte-identical to the originals.
- **verify:** every session against its golden (`rp.py verify all`) on Linux gcc, Linux clang,
  macOS, and Windows gcc and clang (the image's MSYS2), and with the two memory checks on Linux
  (`linux-ubsan` and `linux-msan`, below), where a report fails the session. It runs on pushes to `portable`, by
  hand, and for pull requests from this repository's own branches, as does the gate.

The game is never in this repository. `gate` and `verify` take it from an encrypted bundle, as Exhume
does (exhume/docs/ci-bundle.md):
- **The bundle:** `sh tools/makebundle.sh` writes `~/u6-ci-assets.tar.gz.age`. It holds your
  copy of the game, the original toolchain and the character every session starts from, with
  SHA256SUMS, encrypted with age to the CI's public key (in the script). Commit that one file
  to the private repository `KarlClinckspoor/u6port_testing`, whose Actions are turned off.
- **The two secrets of this repository:**
  - `U6_ASSETS_DEPLOY_KEY`, a read-only deploy key of the storage repository;
  - `U6_ASSETS_AGE_KEY`, the age secret key. Without it the bundle is noise.
- **On the runner:** `tools/ci-fetch.sh` clones the storage repository with the deploy key,
  trusting only the SSH host keys GitHub publishes, and deletes the key. Then
  `tools/ci-assets.sh` decrypts with the age key on age's standard input, checks every file
  against SHA256SUMS, and puts them where the tools expect them.
- **The character:** `rp.py chargen` accepts it by its SHA-1, so `verify` needs no DOSBox-X.

`.github/workflows/port-release.yml` ("port builds") builds the downloads: Linux (Ubuntu 22.04,
clang), Windows (MinGW, cross-compiled) and macOS (Apple Silicon, macOS 11 and later, SDL2
built from source and shipped beside `u6`). It runs when the sources, `runtime` or `exhume`
change on `portable`. A `port-v*` tag publishes them as a release.

To make the bundle again after a change to the game files or the toolchain, run
`sh tools/makebundle.sh` and commit the new file in place of the old one.

### Sanitizers

A replay that matches DOS cannot show an out-of-bounds read that returns what DOS's memory
holds. AddressSanitizer (ASan) and UndefinedBehaviorSanitizer (UBSan) can. `tools/sanbuild.sh`
builds the port with both (clang, Linux or WSL) and a wrapper that runs it with the
sanitizers' options. rp.py replays a session with it:

    bash tools/sanbuild.sh                      # in WSL: ~/u6port-asan/u6, u6-san
    U6_PORT_WSL='~/u6port-asan/u6-san' python tools/rp.py port-check OUT --rec R --session S --variant linux-clang

`U6_PORT_WSL` names an executable on WSL's side for a Linux variant run from Windows (`U6_PORT`,
on Linux). The reports are in the run's `port.log`. The wrapper turns off address-space
randomisation: clang 14's ASan crashes at random at start-up on WSL's kernel (6.6), before it
can report anything.

On Linux, two builds of rp.py's own are quicker and need no wrapper (docs/replay.md):

    python tools/rp.py verify all --variant linux-ubsan     # null pointers and array bounds
    python tools/rp.py verify all --variant linux-msan      # reads of memory never set

`linux-msan` is the only one that finds an uninitialised local. A session with a report fails.

**The run of 2026-11-28 (50 sessions and the long run).** Every session was still identical to
DOS, every checkpoint and the saves (the long run: all 2,079).
- **ASan:** nothing.
- **UBSan:** 33 sites, none an unknown fault:
  - **unaligned loads and stores (23):** the port keeps the game's globals at their DOS
    offsets, and reads the game's files byte-packed, so a pointer or an int16 can sit at an
    odd address (rpport.c, main.c's memory pointer, map.c, object.c, gfx.c, visible.c,
    talkdr.c). x86 and ARM64 allow them; C calls them undefined;
  - **a 2-D array indexed as a flat one (7):** visible.c's `AreaTiles[0][AreaOffset]` and
    the like, AreaOffset up to 40x40. The memory is contiguous, but ISO C allows a compiler to
    assume an index under 40, and gcc -O3 did in Martian Dreams' port, dropping squares; so
    `AREA_SQ` indexes each table as the bytes it is. In the long run only,
    combat.c's tangle vine reads `VineFrames[8][2]` as a 4x4 table (`[dir][0..3]`, dir even),
    within its 16 bytes;
  - **out of bounds (3):** `Tile_11x11[y][11]` and `Obj_11x11[0][-1]` (object.c), CR-006's
    lens beam (cr006, cr006b), fixed by `lens-beam`; and MUS_AddAmbientSource (music.c), whose
    loop reads `MUS_AmbientDist[4]` before its count test ends it. That read cannot change
    the result (either test ends the loop at 4, and `pos >= 4` returns), so it is harmless
    in DOS and in the port (docs/CODE_REVIEW.md, CR-147).

**Since 2026-12-28** none of the out-of-bounds sites is left in `linux-ubsan`: the port indexes
the 2-D tables as the flat bytes they are, and where the original reads past a table to some
effect (CR-031, CR-036, CR-045, CR-061, CR-141) `u6_dos_byte` (rpport.c) gives the byte DOS has at that
DGROUP offset (SRC/u6port.h). So a report there is always something new.
