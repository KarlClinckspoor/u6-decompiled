#!/usr/bin/env python3
"""What the sessions run of GAME.EXE's port, and what they never reach: docs/COVERAGE.md. A session
proves the port equal to DOS only in the code it runs, so the functions listed here are unproved,
and the list is where to record new sessions from. Martian Dreams' tools/md/coverage.py is the
model; it reads gcov's counters, since the project's sessions run through rp.py.

    python3 tools/coverage.py [--out FILE] [--no-run] [-j N]
        builds the port with counters (build/port-linux-cov), clears them, replays every recording
        of tests/replay/ with rp.py verify (N groups at once, default 3) and writes the page. A
        failed check stops it: counters of a run that is not DOS's say nothing.
    --no-run
        only the page, from the counters already there: those of the last run, and of whatever
        else was run with that build since, such as a recording of play.

U.EXE and END.EXE are not counted: rp.py verify replays GAME.EXE's sessions only.
Linux only: gcc and gcov of the same version.
"""
import argparse, collections, glob, gzip, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, 'build', 'port-linux-cov')
RP = os.path.join(ROOT, 'tools', 'rp.py')
# the page's parts, by the folder a source is in; what is in none of them (the emulated sound
# chip, Exhume's record and replay code) is left out
PARTS = (('SRC/', "GAME.EXE's sources"), ('port/', "the port's own C"), ('runtime/', 'the shared runtime'))
SKIP = ('runtime/third_party/', 'runtime/vendor/', 'port/u/', 'port/end/')


def build():
    # -fno-builtin-execl: with --coverage gcc turns a call of its builtin execl into libgcov's,
    # and the game's execl is the port's own, which switches programs. -O1: Release's -O3 would
    # merge and drop lines
    for cmd in (['cmake', '-S', os.path.join(ROOT, 'port'), '-B', BUILD, '-DCMAKE_C_COMPILER=gcc',
                 '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_FLAGS=--coverage -fprofile-update=atomic -fno-builtin-execl',
                 '-DCMAKE_EXE_LINKER_FLAGS=--coverage', '-DCMAKE_C_FLAGS_RELEASE=-O1 -fno-inline'],
                ['cmake', '--build', BUILD, '-j4']):
        r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
        if r.returncode:
            sys.exit('coverage: the port did not build:\n' + (r.stdout + r.stderr)[-3000:])


def replay(jobs):
    """rp.py verify of every session in the build with counters, in JOBS processes"""
    build()
    for f in glob.glob(os.path.join(BUILD, '**', '*.gcda'), recursive=True):
        os.remove(f)
    names = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(ROOT, 'tests', 'replay', '*.rec')))
    env = dict(os.environ, U6_PORT=os.path.join(BUILD, 'u6'))
    out = os.path.join(ROOT, 'build', 'coverage')
    os.makedirs(out, exist_ok=True)
    ps = []
    for i in range(jobs):
        log = open(os.path.join(out, 'run%d.log' % i), 'w')
        ps.append((subprocess.Popen([sys.executable, RP, 'verify', *names[i::jobs], '--variant', 'linux-gcc'],
                                    env=env, stdout=log, stderr=log), log.name))
    failed = [name for p, name in ps if p.wait()]
    if failed:
        sys.exit('coverage: a check failed, no page written: ' + ' '.join(failed))


def counters():
    """{source: ({line: count}, {(function, first line): count})}, from gcov's JSON"""
    lines = collections.defaultdict(lambda: collections.defaultdict(int))
    funcs = collections.defaultdict(lambda: collections.defaultdict(int))
    notes = sorted(glob.glob(os.path.join(BUILD, '**', '*.gcno'), recursive=True))
    if not notes:
        sys.exit('coverage: no build with counters in %s' % BUILD)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(0, len(notes), 40):
            r = subprocess.run(['gcov', '--json-format', '--hash-filenames', *notes[i:i + 40]],
                               cwd=tmp, capture_output=True, text=True)
            if r.returncode:
                sys.exit('coverage: gcov failed:\n' + r.stderr[-2000:])
        for f in glob.glob(os.path.join(tmp, '*.gcov.json.gz')):
            d = json.load(gzip.open(f))
            for s in d['files']:
                p = os.path.join(d['current_working_directory'], s['file'])
                p = os.path.relpath(os.path.realpath(p), ROOT).replace(os.sep, '/')
                if p.startswith(SKIP) or not p.startswith(tuple(k for k, _ in PARTS)):
                    continue
                for n in s['lines']:
                    lines[p][n['line_number']] += n['count']
                for n in s['functions']:
                    funcs[p][n['name'], n['start_line']] += n['execution_count']
    return lines, funcs


def pct(a, b):
    return '%d of %d (%d%%)' % (a, b, 100 * a // b) if b else '-'


def page(lines, funcs):
    o = ['# What the sessions reach', '',
         'Written by `python3 tools/coverage.py`: the port replaying every recording of `tests/replay/`,',
         'with the fixes off. The sessions prove the port equal to DOS only in the code they run. A',
         'function listed under "Never run" is unproved. `U.EXE` and `END.EXE` are not counted here.', '',
         '| Part | Functions run | Lines run |', '|---|---|---|']
    ran = lambda d: sum(1 for c in d.values() if c)
    for key, title in PARTS:
        fs = [f for f in lines if f.startswith(key)]
        o.append('| %s (`%s`) | %s | %s |' % (
            title, key, pct(sum(ran(funcs[f]) for f in fs), sum(len(funcs[f]) for f in fs)),
            pct(sum(ran(lines[f]) for f in fs), sum(len(lines[f]) for f in fs))))
    for key, title in PARTS:
        fs = sorted((f for f in lines if f.startswith(key)), key=str.lower)
        o += ['', '## ' + title[0].upper() + title[1:], '', '| File | Functions run | Lines run |', '|---|---|---|']
        o += ['| `%s` | %s | %s |' % (f, pct(ran(funcs[f]), len(funcs[f])), pct(ran(lines[f]), len(lines[f])))
              for f in fs]
        o += ['', '### Never run', '']
        for f in fs:
            never = [n for (n, _), c in sorted(funcs[f].items(), key=lambda x: x[0][1]) if not c]
            if never:
                o.append('- `%s`: %s' % (f, ', '.join('`%s`' % n for n in never)))
    return '\n'.join(o) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'COVERAGE.md'))
    ap.add_argument('--no-run', action='store_true')
    ap.add_argument('-j', type=int, default=3)
    a = ap.parse_args()
    if not a.no_run:
        replay(a.j)
    text = page(*counters())
    with open(a.out, 'w', newline='\n') as f:
        f.write(text)
    print('coverage: ' + a.out)
    print('\n'.join(text.split('\n')[6:11]))


if __name__ == '__main__':
    main()
