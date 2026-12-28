#!/bin/sh
# The pre-push check (tools/install-hooks.sh installs it as .git/hooks/pre-push), a few minutes:
#   1. the gate: GAME.EXE, U.EXE and END.EXE rebuilt with the original tools, byte-identical to
#      the originals (tools/gate.py check);
#   2. a few short sessions in this machine's port build against their DOS goldens, no DOS
#      (tools/rp.py verify): one with no setup, one from an edited saved game, one that saves
#      and restores.
# The full check is `make verify` (all the sessions; on Windows `python tools/rp.py verify all
# --all`, the four builds, about an hour). Skip this one with `git push --no-verify`;
# U6_PREPUSH_SESSIONS changes the sessions, U6_PREPUSH_VARIANT the build.
set -e
cd "$(git rev-parse --show-toplevel)"
PY=$(command -v python3 || command -v python)
case "$(uname -s)" in
	MINGW*|MSYS*|CYGWIN*) VARIANT=${U6_PREPUSH_VARIANT:-win-gcc} ;;
	*) VARIANT=${U6_PREPUSH_VARIANT:-linux-gcc} ;;
esac
SESSIONS=${U6_PREPUSH_SESSIONS:-smoke cr016 savereload}
echo "pre-push: the gate"
"$PY" tools/gate.py check
echo "pre-push: $SESSIONS in the $VARIANT port, against their goldens"
"$PY" tools/rp.py verify $SESSIONS --variant "$VARIANT" > build/prepush-verify.log 2>&1 || {
	sed -n '/^== verify/,$p' build/prepush-verify.log
	grep 'u6golden:' build/prepush-verify.log | grep -v 'identical to the golden' | head -20
	echo "pre-push: FAILED (build/prepush-verify.log; git push --no-verify to push anyway)"
	exit 1
}
sed -n '/^== verify/,$p' build/prepush-verify.log
echo "pre-push: passed"
