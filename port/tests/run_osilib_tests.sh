#!/bin/sh
# Builds and runs the OSILIB tests (port/sys against the original routines):
#   test_osi_unit     unit tests: the DOS file system layer, the OSI file error protocol,
#                   OSI_delay and the timer, live and under replay, dosmem, dosint
#   speaker_test      the speaker's effects as rendered samples (runtime/platform/speaker.c)
#   osilib_diff.py    differential tests: GAME.EXE's routines in unicorn vs port/sys
# Needs: cc (clang or gcc), python3 with unicorn; GAME.EXE of this source's DOS build
# (U6_DOS_EXE, default /home/claude/bld/dos/B/GAME.EXE) and the game data (U6_GAMEDATA).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PORT=$(cd "$HERE/.." && pwd)
RT=$(cd "$PORT/../runtime" && pwd)     # the shared runtime (the runtime submodule)
OUT="$HERE/build"
CC=${CC:-cc}
mkdir -p "$OUT"
SRCS="$PORT/sys/osi.c $PORT/sys/kbd.c $PORT/sys/lzw.c $PORT/sys/mouse.c $PORT/sys/rand.c \
$PORT/sys/sound.c $PORT/sys/timer.c $PORT/sys/dosint.c $RT/sys/dosfs.c $RT/sys/dosmem.c \
$PORT/sys/rtgame.c $PORT/gfx/vgadac.c $HERE/osi_stubs.c"
CFLAGS="-std=c99 -O1 -g -Wall -Wextra -I$RT/sys -I$RT/platform -iquote $RT/include"
$CC $CFLAGS -fPIC -shared -o "$OUT/libosi_test.so" $SRCS "$HERE/osi_testlib.c"
$CC $CFLAGS -o "$OUT/test_osi_unit" $SRCS "$HERE/test_osi_unit.c"
$CC $CFLAGS -Dplat_ms=stub_ms -Dplat_sleep_ms=stub_sleep_ms -Dplat_pump=stub_pump \
	-Dplat_speaker_pit=stub_speaker_pit -c -o "$OUT/osi_stubs_speaker.o" "$HERE/osi_stubs.c"
$CC $CFLAGS -o "$OUT/speaker_test" $(echo "$SRCS" | sed "s|$HERE/osi_stubs.c||") \
	"$OUT/osi_stubs_speaker.o" "$RT/platform/speaker.c" "$HERE/speaker_test.c" -lm
"$OUT/test_osi_unit"
"$OUT/speaker_test"
python3 "$HERE/osilib_diff.py" "$@"
