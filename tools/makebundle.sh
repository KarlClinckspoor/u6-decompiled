#!/bin/sh
# The CI's private assets as one encrypted file (exhume/docs/ci-bundle.md): your copy of the
# game (gamedata/) and the original toolchain (tools/turboc20/, tools/masm300/), at their paths
# in this repository, with MANIFEST.txt and SHA256SUMS, tar.gz'ed and encrypted with age to the
# CI's public key. Nothing in it is readable without the age secret key (the repository secret
# U6_ASSETS_AGE_KEY). Commit the one file it writes to the private storage repository
# (KarlClinckspoor/u6port_testing); tools/ci-assets.sh unpacks it in CI.
#
#     sh tools/makebundle.sh [OUT]        # default ~/u6-ci-assets.tar.gz.age
#
# U6_AGE_RECIPIENT overrides the public key below (age-keygen -y KEYFILE prints a key's).
set -e
RECIPIENT=${U6_AGE_RECIPIENT:-age1vrk5lrqgh8un9lkftadl56t49yaavr6cnvth4n2f2n72npvlqvss3hqf30}
OUT=${1:-$HOME/u6-ci-assets.tar.gz.age}
AGE=$(command -v age || true)
[ -n "$AGE" ] || [ ! -x "$LOCALAPPDATA/Microsoft/WinGet/Links/age.exe" ] || AGE="$LOCALAPPDATA/Microsoft/WinGet/Links/age.exe"
[ -n "$AGE" ] || { echo "makebundle: age not found (winget install FiloSottile.age, or your package manager)"; exit 2; }
top=$(git rev-parse --show-toplevel)
cd "$top"
for d in gamedata tools/turboc20 tools/masm300; do
	[ -d "$d" ] || { echo "makebundle: $d is missing"; exit 2; }
done
[ -f build/dos/stage/SAVEGAME/OBJLIST ] || { echo "makebundle: no character (python tools/rp.py chargen)"; exit 2; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/tools" "$tmp/character"
cp -r gamedata "$tmp/"
cp -r tools/turboc20 tools/masm300 "$tmp/tools/"
cp build/dos/stage/SAVEGAME/OBJLIST "$tmp/character/OBJLIST"
cat > "$tmp/MANIFEST.txt" <<EOF
Ultima VI decompilation: the CI's private assets (tools/makebundle.sh, $(date -u +%Y-%m-%d)).
gamedata/         the owner's copy of Ultima VI (GAME.EXE, U.EXE, END.EXE and the data files)
tools/turboc20/   Turbo C 2.0, as tools/gate.py and the replay build expect it
tools/masm300/    Microsoft Macro Assembler 3.00's disk image
character/OBJLIST the character every session starts from (rp.py chargen's, [_chargen] objlist_sha1),
                  so that CI makes the stages without running U.EXE in DOSBox-X
Unpacked at the repository's root by tools/ci-assets.sh, which checks SHA256SUMS.
EOF
(cd "$tmp" && find gamedata tools character MANIFEST.txt -type f | LC_ALL=C sort | xargs -d '\n' sha256sum > SHA256SUMS)
(cd "$tmp" && tar -czf - gamedata tools character MANIFEST.txt SHA256SUMS) | "$AGE" -r "$RECIPIENT" -o "$OUT"
echo "makebundle: $OUT ($(wc -c < "$OUT") bytes, $(wc -l < "$tmp/SHA256SUMS") files)"
