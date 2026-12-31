Version 1.0 of the native Ultima VI port, for Windows, Linux and, new, macOS (Apple Silicon). It runs the decompiled `GAME.EXE`, `U.EXE` and `END.EXE` sources on SDL2: the whole game, from the title to the ending, with its AdLib music.

You need your own copy of Ultima VI (the GOG version works). The port reads the game's files from that folder and never writes there. Start it with `--data <game folder>` once and it remembers the folder. On Windows it also offers a folder picker if it can't find the game.

**Proved equal to DOS**
- 51 recorded sessions (walking, combat, conversations, every spell, shops, ships, the balloon, dungeons, dusk and dawn, camping, saving and reloading, the endgame, and a long run of 2,079 steps) replay in the port with the same game state, memory, screen and saved games as the original DOS program, at every step. A few masked ranges the port has no counterpart for (Turbo C's runtime data, for one) are left out of the comparison.
- Checked on every change in five builds: Linux (gcc, clang), Windows (gcc, clang) and macOS. The DOS programs still rebuild byte for byte from the same sources.
- How it is done: `docs/PROVING_A_PORT.md` in the repository. The sessions cover `GAME.EXE`; the menu, introduction, character creation and the ending come from the same checked sources but are not yet covered by sessions of their own.

**New since 0.2 beta**
- macOS (Apple Silicon, macOS 11 and later).
- **Fixes of the original's faults, optional and off by default.** The code review found nineteen faults that change the game, each confirmed in DOS. For example: eight potions in the vortex cube end the game, the inventory can hang for good, a powder keg can blow up a quest item, thieves never steal, archers out of arrows stand still. Turn them on in the settings screen's **Fixes** tab (F11), with `--fixes all`, or `fixes=all` in `u6port.cfg`. Off, the port plays exactly as DOS.
- **Enhancements, optional and off by default** (the **Enhance** tab): ask before burying a moonstone; one line per kind when a creature drops several of the same item; choose which object to Get on a crowded tile; Look lists everything on a tile.
- **Videos:** `u6 --replay <recording> --speed 0 --hidden --video bug.mp4` turns a recording into a video at the game's own pace, the same every time (needs ffmpeg).
- Recordings now use the format of the DOS replay build (the original game rebuilt with recording hooks), so a port recording replays in DOS too. Recordings made by 0.2 beta or earlier do not replay in 1.0.

**What's in it**
- The game, the menu, the introduction, the gypsy's character creation, the transfer of an Ultima IV or V character, and the ending.
- The AdLib music through an emulated OPL2 (Nuked OPL3), and the PC-speaker sound effects.
- F11 opens a settings screen over the game or the menu (display, sound, game, replays, fixes, enhancements). The game is paused while it's open.
- Every game session is recorded and can be replayed exactly, on any of the three systems.

**Known limits**
- Not ported: sound cards other than the AdLib, video modes other than VGA.
- Typed text (names, conversations) assumes a US keyboard: on another layout some punctuation comes out wrong or missing.
- The macOS build is for Apple Silicon only, and is not signed by a registered developer (see below).

**Downloads**
- `u6port-windows-x64.zip`: `u6.exe` with `SDL2.dll`. Unzip and run `u6.exe`.
- `u6port-linux-x64.tar.gz`: `u6`, built on Ubuntu 22.04. It needs glibc 2.35 or newer and SDL2 (`sudo apt install libsdl2-2.0-0`).
- `u6port-macos-arm64.tar.gz`: `u6` with `libSDL2-2.0.0.dylib`. macOS refuses an unsigned download at first: after unpacking, run `xattr -dr com.apple.quarantine u6port-macos-arm64` in Terminal, then `./u6port-macos-arm64/u6 --data "/path/to/Ultima 6"`.

`README.md` inside each archive has the options, keys and details. The OPL emulator is Nuked OPL3 (LGPL 2.1); SDL2 is under the zlib license. Each archive includes the licenses of what it ships.
