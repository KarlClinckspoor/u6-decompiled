#!/usr/bin/env python3
"""The replay DOS build's commands, one front end (docs/replay.md; PLAN-exact-port.md, Phase 1).

    python3 tools/rp.py build [--force]               build the replay DOS build (tools/rpbuild.py, through
                                                      Exhume's replay.py build); fails if DGROUP moved
    python3 tools/rp.py chargen [OUT] [--force]       the character: U.EXE run by [_chargen]'s keys, its OBJLIST
                                                      checked against objlist_sha1 (cached by its inputs)
    python3 tools/rp.py record OUT [--session NAME | --keys "KEYS"] [--feed N] [--wait S] [--pace S] [--timeout S]
                                                      record a session in headless DOSBox-X from that
                                                      character; F9, the stop key, is sent after the keys
    python3 tools/rp.py replay REC OUT                replay REC (a RECORD.OUT) in DOSBox-X (Exhume's replay.py dos)
    python3 tools/rp.py port REC OUT [--variant V]    replay REC in the port (--dos-replay; V one of linux-gcc,
                                                      the default, linux-clang, win-gcc, win-clang: PORT_VARIANTS)
    python3 tools/rp.py port-build [--variant V ... | --all]
    python3 tools/rp.py port-check OUT [--rec REC] [--variant V ... | --all]
                                                      REC (default tests/replay/first.rec) in DOS and in each
                                                      port build, the dumps compared across the builds and the
                                                      saved games
    python3 tools/rp.py stage SESSION                 the saved game SESSION starts from: the character with
                                                      the session's `setup` (tools/u6save.py) applied, shown
    (record, check, replay, port and port-check take --session NAME: the runs start from its stage)
    python3 tools/rp.py port-self OUT [--variant V ... | --all] [--keys SCRIPT]
                                                      the port against itself: a --record session replayed
                                                      (dumps and saves compared), and a black box session
                                                      replayed (saves compared)
    python3 tools/rp.py port-dgroup                   regenerate the port's DGROUP table and the masks from a
                                                      port build's symbols (port/tools/gen_dgroup.py)
    python3 tools/rp.py compare A B [--cross]         compare two STATE.OUT files (or run directories) with
                                                      exhume.toml's masks (replay.py compare --same-build;
                                                      --cross for DOS against the port)
    python3 tools/rp.py show STATE [PNGDIR]           list a dump's checkpoints, write each one's screen as a PNG
    python3 tools/rp.py log REC                       what a recording holds
    python3 tools/rp.py check OUT [--session NAME | --keys "KEYS" | --rec REC]
                                                      record (or take REC), replay it twice, compare the
                                                      recording with the first replay and the two replays,
                                                      write the screens of the second replay's dumps
    python3 tools/rp.py golden [NAME ... | all] [--check | --redigest]
                                                      each session's golden reference (tests/replay/golden/
                                                      NAME/golden.json: digests, no data): two DOS runs from
                                                      its stage, required identical (tools/u6golden.py)
    python3 tools/rp.py verify [NAME ... | all] [--variant V ... | --all]
                                                      each session in the port against its golden: no DOS
    python3 tools/rp.py start-screens OUT [--session NAME]
                                                      U.EXE's and END.EXE's screens (_title, _menu, _intro,
                                                      _gypsy, _transfer, _transfer5, _ending): DOS and the
                                                      port, every frame compared; golden and verify take
                                                      these names too
    python3 tools/rp.py enhanced [NAME ... | all]     the sessions with an `enhance`: recorded again in the
                                                      port with that enhancement on, with a golden of its
                                                      own (enhanced/NAME), which verify checks too

Everything but record goes to exhume/tools/replay.py with --config exhume.toml (its [replay]
section: the masks, the segments, the stop key, the build command, the DOSBox-X configuration).
Recording is ours: Exhume records in js-dos (dos-mcp), and here the keys are typed by DOSBox-X's
AUTOTYPE, in the same DOSBox-X configuration as the replays (tests/replay/dosbox-x.conf; cycles=max, turbo off)
so that the program loads at the same segment in both.

The saved game is made by the real U.EXE from the user's game directory ([replay] data:
$U6_GAMEDATA or gamedata/), driven by [_chargen] of tests/replay/sessions.toml (tools/keyfeed.py,
`python3 tools/rp.py chargen [OUT]`), cached in build/dos/stage/ and copied over the game in
every run. Sessions are key scripts in tests/replay/sessions.toml; one with `feed` is typed by
KEYFEED.COM at the game's own key polls (the same run every time), one without by AUTOTYPE.

Environment: U6_DOSBOX or EXHUME_DOSBOX_X (a DOSBox-X; default tools/Dosbox-X on Windows, else
dosbox-x on PATH), U6_GAMEDATA. Needs Python 3.11+, and Node.js for the replays.
"""
import argparse, hashlib, json, re, shlex, os, shutil, subprocess, sys, tempfile, time, tomllib
sys.dont_write_bytecode = True   # no __pycache__ in exhume/tools

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXHUME_TOOLS = os.path.join(ROOT, 'exhume', 'tools')
CONFIG = os.path.join(ROOT, 'exhume.toml')
SESSIONS = os.path.join(ROOT, 'tests', 'replay', 'sessions.toml')
sys.path.insert(0, EXHUME_TOOLS)
sys.path.insert(0, HERE)


def rc():
    import config, portcfg
    return portcfg.replay(config.load(CONFIG))


def dosbox_x():
    """the DOSBox-X to run: EXHUME_DOSBOX_X, U6_DOSBOX, tools/Dosbox-X (Windows), dosbox-x on PATH"""
    for p in (os.environ.get('EXHUME_DOSBOX_X'), os.environ.get('U6_DOSBOX'),
              os.path.join(HERE, 'Dosbox-X', 'dosbox-x.exe') if os.name == 'nt' else None,
              shutil.which('dosbox-x'), '/snap/bin/dosbox-x'):
        if p and os.path.exists(p):
            return os.path.abspath(p)
    sys.exit('rp: no DOSBox-X (set U6_DOSBOX or EXHUME_DOSBOX_X)')


def tmp_base():
    """where staged game directories go: under the home folder off Windows, where a snap DOSBox-X
    can see it (snap's /tmp is private), as tools/gate.py does"""
    if os.name == 'nt':
        return None
    d = os.path.expanduser('~/tmp')
    os.makedirs(d, exist_ok=True)
    return d


def env():
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    e['EXHUME_DOSBOX_X'] = dosbox_x()          # replaydos.mjs finds DOSBox-X by this
    if tmp_base():
        e['TMPDIR'] = tmp_base()               # replaydos.mjs stages under os.tmpdir()
    return e


def exhume(*args):
    """exhume/tools/replay.py --config exhume.toml ARGS, from the repository's root"""
    cmd = [sys.executable, os.path.join(EXHUME_TOOLS, 'replay.py'), '--config', CONFIG] + [str(a) for a in args]
    return subprocess.run(cmd, cwd=ROOT, env=env()).returncode


def build(force=False):
    if force:
        stamp = os.path.join(rc().work, 'build.sha1')
        if os.path.exists(stamp):
            os.remove(stamp)
    return exhume('build')


LONGRUN_COMPANIONS = [(62, 'Jaana'), (66, 'Gwenno'), (67, 'Julia'), (186, 'Sentri')]


def longrun_spots():
    """the long run's places: a 5x5 grid over the surface (1024 tiles a side) and a 3x3 grid over
    each of the five levels below (256 a side), each moved to the nearest passable tile (by
    terrain, tools/u6save.py) within 40 tiles; a grid point with none (the open sea) is left out"""
    import u6save
    t = u6save.Save(chargen(), u6save.default_base()).terrain()
    spots = []
    for z, side, n in ((0, 1024, 5), (1, 256, 3), (2, 256, 3), (3, 256, 3), (4, 256, 3), (5, 256, 3)):
        for gy in range(n):
            for gx in range(n):
                cx, cy = (2 * gx + 1) * side // (2 * n), (2 * gy + 1) * side // (2 * n)
                best = None
                for r in range(41):
                    ring = [(cx + dx, cy + dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
                            if max(abs(dx), abs(dy)) == r and 0 <= cx + dx < side and 0 <= cy + dy < side]
                    ok = [p for p in ring if t.passable(p[0], p[1], z)]
                    if ok:
                        best = ok[0]
                        break
                if best:
                    spots.append((best[0], best[1], z))
    return spots


def longrun_session():
    """[longrun], made here rather than written in sessions.toml: a full party of eight (the four
    of the start, then LONGRUN_COMPANIONS), strong; at each of longrun_spots(), GAME's own debug
    teleport (Alt+2 1 4, gameloop.c: "go to coordinate", x, y and z in hexadecimal), then 20
    steps in circles (left, down, right, up, five times). The same keys in DOS and in the port,
    so the long run is proved against DOS like any other session"""
    setup = ['party 1 2 3 4 ' + ' '.join('%d:%s' % c for c in LONGRUN_COMPANIONS)]
    for n in [1, 2, 3, 4] + [c[0] for c in LONGRUN_COMPANIONS]:
        setup += ['npc %d hp 255' % n, 'npc %d str 30' % n, 'npc %d dex 30' % n, 'npc %d level 8' % n]
        if n > 4:
            setup += ['npc %d mode 1' % n, 'npc %d commode 3' % n]
    setup.append('teleport 307 352 0')
    keys = []
    spots = longrun_spots()
    if os.environ.get('U6_LONGRUN_SPOTS'):           # a trial: the first N, and the first of each level
        n = int(os.environ['U6_LONGRUN_SPOTS'])
        spots = spots[:n] + [s for i, s in enumerate(spots) if s[2] and (i == 0 or spots[i - 1][2] != s[2])]
    for x, y, z in spots:
        keys += ['altnum+214'] + list('%03x' % x) + ['enter'] + list('%03x' % y) + ['enter', '%x' % z, 'enter']
        keys += ['left', 'down', 'right', 'up'] * 5
    return {'feed': 40, 'setup': setup, 'keys': ' '.join(keys)}


def session(name, private=False):
    if name == 'longrun':
        return longrun_session()
    s = tomllib.load(open(SESSIONS, 'rb'))
    if name not in s or (name.startswith('_') and not private):
        sys.exit('rp: no session %s in %s (there are: %s)' % (name, SESSIONS, ' '.join(n for n in s if not n.startswith('_'))))
    s = s[name]
    if 'keys_file' in s:
        # tests/replay/FILE: a line GAP:AX for each key, GAP polls and the BIOS's AX in hex, and # notes
        with open(os.path.join(os.path.dirname(SESSIONS), s['keys_file'])) as f:
            keys = [x.strip().split(':') for x in f if x.strip() and not x.startswith('#')]
        s['keys'] = ' '.join('x:%s/%s' % (ax, gap) for gap, ax in keys)
    return s


def game_dir(R, dst):
    """copies the user's game directory, less [replay] data_skip, to dst"""
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    if not os.path.isdir(data):
        sys.exit('rp: the game directory %s is missing (set U6_GAMEDATA)' % data)
    skip = {s.upper() for s in R.data_skip}
    shutil.copytree(data, dst, ignore=lambda d, names: [n for n in names if os.path.samefile(d, data) and n.upper() in skip])
    return data


def run_dosbox(g, conf, cmds, timeout, log=None):
    """runs DOSBox-X headless on conf (text) with the -c commands cmds, in g; seconds taken, or None on a timeout"""
    cf = os.path.join(os.path.dirname(g), 'run.conf')
    open(cf, 'w').write(conf + '\n')
    args = [dosbox_x(), '-defaultconf', '-conf', cf, '-silent', '-fastlaunch', '-nogui', '-nomenu'] + os.environ.get('RP_DOSBOX_ARGS', '').split()
    for c in cmds:
        args += ['-c', c]
    t0 = time.time()
    try:
        subprocess.run(args, cwd=g, env=dict(env(), SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'),
                       stdout=log or subprocess.DEVNULL, stderr=subprocess.STDOUT if log else subprocess.DEVNULL,
                       timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    return time.time() - t0


def sha1(path):
    import hashlib
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()


# GAME.EXE while U.EXE runs: an MZ header (2 paragraphs, SS:SP 2:100h, 20h paragraphs more), then
# push cs; pop ds; mov ah,3Ch; xor cx,cx; mov dx,16h; int 21h; mov bx,ax; mov ah,3Eh; int 21h;
# mov ax,4C00h; int 21h; 'STUB.TXT',0
STUB_EXE = bytes.fromhex('4d5a3f000100000002002000ffff020000010000000000001c000000000000000e1fb43c31c9'
                         'ba1600cd2189c3b43ecd21b8004ccd21535455422e54585400')


def chargen(force=False, out=None, check=True):
    """the saved game every session starts from: U.EXE's character creation, run in DOSBox-X from a
    fresh copy of the game with the key script [_chargen] of tests/replay/sessions.toml, typed by
    tools/keyfeed.py's KEYFEED.COM (counted in the program's keyboard polls, with a fixed date and
    time, so that every run makes the same character). Returns the stage directory holding
    SAVEGAME/OBJLIST. Cached in build/dos/stage by a sha1 over its inputs; fails if the
    OBJLIST's sha1 is not the script's objlist_sha1 (unless check is False)"""
    import hashlib, keyfeed
    R = rc()
    s = session('_chargen', private=True)
    d = [int(x) for x in s['date'].split('-')]
    import datetime
    dow = (datetime.date(*d).weekday() + 1) % 7                      # DOS: 0 is Sunday
    clock = tuple(int(x) for x in s['time'].split(':'))
    com = keyfeed.code(keyfeed.parse_keys(s['keys'], s.get('gap', 30)), (d[0], d[1], d[2], dow), clock)[1]
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    uexe = os.path.join(data, 'U.EXE')
    if not os.path.exists(uexe):
        sys.exit('rp: no U.EXE in the game directory %s' % data)
    # the character is fixed ([_chargen] objlist_sha1): a stage OBJLIST with that sha1 is it,
    # whatever DOSBox-X made it. CI takes it from the assets bundle (tools/ci-assets.sh) and has
    # no DOSBox-X, which the cache key below reads, so this comes first
    stage = out or os.path.join(os.path.dirname(os.path.abspath(R.work)), 'stage')
    objlist = os.path.join(stage, 'SAVEGAME', 'OBJLIST')
    if not force and check and os.path.exists(objlist) and s.get('objlist_sha1') and sha1(objlist) == s['objlist_sha1']:
        return stage
    conf = open(R.dosbox_conf, encoding='latin-1').read() if R.dosbox_conf else '[cpu]\n'
    h = hashlib.sha1()
    for part in (com, open(uexe, 'rb').read(), open(os.path.join(data, 'SAVEGAME', 'OBJLIST'), 'rb').read(),
                 conf.encode('latin-1'), open(dosbox_x(), 'rb').read(64 << 10)):
        h.update(hashlib.sha1(part).digest())
    key = h.hexdigest()
    # beside the replay build, not in it: rpbuild empties R.work when it builds again, which a
    # replay does after chargen() has returned (once seen as replaydos.mjs's cpSync failing)
    stage = out or os.path.join(os.path.dirname(os.path.abspath(R.work)), 'stage')
    objlist = os.path.join(stage, 'SAVEGAME', 'OBJLIST')
    stamp = os.path.abspath(stage) + '.sha1'      # beside it: the stage is copied into the game
    if not force and os.path.exists(objlist) and os.path.exists(stamp) and open(stamp).read().strip() == key:
        return stage
    if sha1(uexe) != s.get('u_sha1', sha1(uexe)):
        print('rp: warning: U.EXE is sha1 %s, not the %s the script was made with' % (sha1(uexe), s['u_sha1']))
    tmp = tempfile.mkdtemp(prefix='u6chr-', dir=tmp_base())
    try:
        g = os.path.join(tmp, 'c')
        game_dir(R, g)
        open(os.path.join(g, 'KEYFEED.COM'), 'wb').write(com)
        # U.EXE ends by running GAME.EXE (credits.c, StartGame: execl in a loop until it works):
        # here a 63-byte EXE of ours that creates STUB.TXT and exits, so that the batch goes on
        open(os.path.join(g, 'GAME.EXE'), 'wb').write(STUB_EXE)
        bat = ['KEYFEED.COM', 'U.EXE', 'echo done > DONE.TXT', '']
        open(os.path.join(g, 'CHARGEN.BAT'), 'w', newline='').write('\r\n'.join(bat))
        print('rp: character creation: U.EXE, %d keys from [_chargen]' % len(keyfeed.parse_keys(s['keys'])))
        secs = run_dosbox(g, conf, ['mount c "%s"' % g, 'c:', 'call CHARGEN.BAT', 'exit'], s.get('timeout', 300))
        names = {n.upper(): n for n in os.listdir(g)}
        if secs is None or 'DONE.TXT' not in names:
            sys.exit('rp: character creation did not finish (%s): the key script no longer fits U.EXE'
                     % ('timeout' if secs is None else 'U.EXE did not exit'))
        made = os.path.join(g, 'SAVEGAME', 'OBJLIST')
        got = sha1(made)
        os.makedirs(os.path.dirname(objlist), exist_ok=True)
        shutil.copy(made, objlist)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('rp: character creation took %.0f s: OBJLIST %d bytes, sha1 %s' % (secs, os.path.getsize(objlist), got))
    if check and s.get('objlist_sha1') and got != s['objlist_sha1']:
        os.remove(objlist)
        sys.exit('rp: FAIL: character creation made OBJLIST sha1 %s, expected %s ([_chargen] objlist_sha1 in %s)'
                 % (got, s['objlist_sha1'], SESSIONS))
    open(stamp, 'w').write(key + '\n')
    return stage


# ---- U.EXE and END.EXE, screen by screen (Savage Empire's savage-screens is the model) ----
START_SESSIONS = ('_title', '_menu', '_intro', '_gypsy', '_transfer', '_transfer5', '_ending')
FRAME = 64000 + 768     # a SCREENS.BIN frame: A000:0000, then the DAC (6 bits each)
LOOPS = {'U.EXE': 0x6836, 'END.EXE': 0x21BE}    # loopsPerTick in each one's DGROUP
LOOPS_PER_TICK = 20000                          # the port's (port/u/osilib/uosi.h)


def frame_png(frame, path):
    """a SCREENS.BIN frame as a 320x200 PNG"""
    import struct, zlib
    pal = frame[64000:]
    rows = b''.join(b'\0' + bytes(c for i in frame[y * 320:(y + 1) * 320]
                                  for c in (pal[i * 3] * 255 // 63, pal[i * 3 + 1] * 255 // 63,
                                            pal[i * 3 + 2] * 255 // 63)) for y in range(200))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 320, 200, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


# a program that writes its CS to SEG.TXT and ends: named as U.EXE (DOS tells a .COM by its missing
# "MZ"), it is loaded where U.EXE is. push cs; pop ds; mov [130h],cs; mov ah,3Ch; xor cx,cx;
# mov dx,126h; int 21h; mov bx,ax; mov ah,40h; mov cx,2; mov dx,130h; int 21h; int 20h
PROBE_COM = bytes.fromhex('0e1f8c0e3001b43c31c9ba2601cd2189c3b440b90200ba3001cd21cd20').ljust(0x26, b'\0') + \
    b'SEG.TXT\0'.ljust(0x10, b'\0')


def old_save(which):
    """(name, bytes) of an Ultima IV or V saved game (`old_save` "u4" or "u5"), made here, for the menu's
    "Transfer a Character": only what SRC_U/transfer.c reads of it (its tU4Char, tU4Rest, tU5Char)"""
    import struct
    if which == 'u4':
        c = struct.pack('<HH8h16sBBBB', 480, 600, 5240, 38, 27, 45, 31, 0, 1, 1, b'Iolana', 0x0c, 3, 0x47, 0)
        rest = struct.pack('<ih8h', 30000, 250, 0, 40, 0, 55, 0, 0, 60, 0)
        return 'PARTY.SAV', bytes(8) + c + bytes(7 * len(c)) + rest
    c = struct.pack('<9sBBBBBBBhhhB', b'Quentin', 0x0b, 0x41, 0x47, 24, 21, 28, 28, 210, 240, 9120, 8)
    return 'SAVED.GAM', bytes(2) + c.ljust(32, b'\0') + bytes(4096)


def start_dos(s, out, timeout=900):
    """the U.EXE or END.EXE session s in DOSBox-X, from a fresh copy of the game (with stage = true,
    the character's saved game over it): its frames (KEYFEED.COM's dump) to OUT/dos.bin"""
    import datetime, keyfeed
    R = rc()
    d = [int(x) for x in s['date'].split('-')]
    dow = (datetime.date(*d).weekday() + 1) % 7
    prog, _, args = s['run'].partition(' ')
    keys = keyfeed.parse_keys(s['keys'], s.get('gap', 30))
    com = keyfeed.code(keys, (d[0], d[1], d[2], dow), tuple(int(x) for x in s['time'].split(':')), dump=True,
                       timer=(s['ticks'], LOOPS[prog], LOOPS_PER_TICK))[1]
    conf = open(R.dosbox_conf, encoding='latin-1').read() if R.dosbox_conf else '[cpu]\n'
    tmp = tempfile.mkdtemp(prefix='u6scr-', dir=tmp_base())
    try:
        g = os.path.join(tmp, 'c')
        game_dir(R, g)
        if s.get('stage'):
            shutil.copytree(chargen(), g, dirs_exist_ok=True)
        if s.get('old_save'):
            n, b = old_save(s['old_save'])
            open(os.path.join(g, n), 'wb').write(b)
        open(os.path.join(g, 'KEYFEED.COM'), 'wb').write(com)
        open(os.path.join(g, 'GAME.EXE'), 'wb').write(STUB_EXE)
        open(os.path.join(g, 'RUN.BAT'), 'w', newline='').write('\r\n'.join(
            ['KEYFEED.COM', 'copy %s REAL.BIN' % prog, 'copy PROBE.BIN %s' % prog, s['run'],
             'copy REAL.BIN %s' % prog, s['run'], 'echo done > DONE.TXT', '']))
        open(os.path.join(g, 'PROBE.BIN'), 'wb').write(PROBE_COM)
        print('rp: in DOS: %s, %d keys and shots' % (s['run'], len(keys)))
        secs = run_dosbox(g, conf, ['mount c "%s"' % g, 'c:', 'call RUN.BAT', 'exit'], timeout)
        names = {n.upper(): n for n in os.listdir(g)}
        if 'SCREENS.BIN' in names:
            shutil.copy(os.path.join(g, names['SCREENS.BIN']), os.path.join(out, 'dos.bin'))
        if secs is None or 'DONE.TXT' not in names:
            sys.exit('rp: the DOS run did not finish')
        if s.get('saves'):
            shutil.copytree(os.path.join(g, names['SAVEGAME']), os.path.join(out, 'dos-save', 'SAVEGAME'))
        seg = int.from_bytes(open(os.path.join(g, names['SEG.TXT']), 'rb').read(2), 'little') + 0x10
        if prog == 'U.EXE' and seg != s['segment']:     # (END.EXE reads none of its code)
            sys.exit('rp: DOS loads U.EXE at %#x, the session says %#x (sessions.toml)' % (seg, s['segment']))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def start_port(s, out, timeout=900, exe=None, variant='linux-gcc'):
    """the same session in the port: its frames (--dump-screens) to OUT/port.bin"""
    import keyfeed
    home = os.path.join(out, 'home')
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home)
    if s.get('stage'):
        shutil.copytree(chargen(), home, dirs_exist_ok=True)
    if s.get('old_save'):
        n, b = old_save(s['old_save'])
        open(os.path.join(home, n), 'wb').write(b)
    prog, _, args = s['run'].partition(' ')
    args = args.split()
    keys = keyfeed.parse_keys(s['keys'], s.get('gap', 30))
    a = ['--data', data_dir(), '--home', home, '--hidden', '--no-audio', '--no-recording',
         '--start-args', args[0], '--date', '%s %s' % (s['date'], s['time']), '--tick-polls', str(s['ticks']),
         '--feed-dos', ' '.join('%d:%x' % k for k in keys), '--dump-screens', os.path.join(out, 'port.bin')]
    a += ['--menu', '--u-segment', str(s['segment'])] if prog == 'U.EXE' else ['--ending', ','.join(args[1:4])]
    a += ['--run-ms', str(timeout * 1000)]
    exe = exe or port_build(variant)
    print('rp: in the port (%s)' % exe)
    code, log = port_run(exe, a, variant, timeout + 60)
    open(os.path.join(out, 'port.log'), 'w').write(log)
    if code:
        print('rp: the port exited with %d (%s)' % (code, os.path.join(out, 'port.log')))
    return code


def data_dir():
    R = rc()
    return R.data if os.path.isabs(R.data) else os.path.join(ROOT, R.data)


def start_screens(out, name, timeout=900):
    """session NAME of START_SESSIONS in DOS and in the port, every frame compared. Frames that differ
    go to OUT as PNGs (the first four)"""
    s = session(name, private=True)
    out = os.path.abspath(out)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    start_dos(s, out, timeout)
    start_port(s, out, timeout)
    r = frames_compare(out, name)
    if s.get('saves'):
        a, b, game = (save_files(d) for d in (os.path.join(out, 'dos-save'), os.path.join(out, 'home'), data_dir()))
        bad = [n for n in a if a[n] != b.get(n, game.get(n))] + [n for n in b if n not in a]
        print('rp: %s: the saved game: %d files, %d written by the port, %s' % (
            name, len(a), len(b), 'DIFFER: ' + ' '.join(bad) if bad else 'identical to DOS'))
        r |= bool(bad) or not b
    return r


def frames_compare(out, name):
    A, B = open(os.path.join(out, 'dos.bin'), 'rb').read(), open(os.path.join(out, 'port.bin'), 'rb').read()
    na, nb = len(A) // FRAME, len(B) // FRAME
    bad = 0
    for i in range(min(na, nb)):
        fa, fb = A[i * FRAME:(i + 1) * FRAME], B[i * FRAME:(i + 1) * FRAME]
        if fa != fb:
            bad += 1
            if bad <= 4:
                print('rp: frame %d differs: %d pixels, %d DAC bytes' % (
                    i, sum(1 for k in range(64000) if fa[k] != fb[k]), sum(1 for k in range(64000, FRAME) if fa[k] != fb[k])))
                frame_png(fa, os.path.join(out, 'frame%04d_dos.png' % i))
                frame_png(fb, os.path.join(out, 'frame%04d_port.png' % i))
    if na != nb:
        print('rp: DOS has %d frames, the port %d' % (na, nb))
    ok = not bad and na == nb and na > 0
    print('rp: %s: %d frames, %s' % (name, na, 'identical to DOS' if ok else '%d DIFFERENT from DOS' % bad))
    return 0 if ok else 1


def frame_digests(path):
    b = open(path, 'rb').read() if os.path.exists(path) else b''
    return [hashlib.blake2b(b[i:i + FRAME], digest_size=8).hexdigest() for i in range(0, len(b) - FRAME + 1, FRAME)]


def screens_meta(name):
    """what a screen session's golden depends on: its settings in sessions.toml and the program"""
    s = session(name, private=True)
    prog = s['run'].split()[0]
    names = {n.upper(): n for n in os.listdir(data_dir())}
    return {'session': name,
            'settings_sha256': hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest(),
            'program_sha1': sha1(os.path.join(data_dir(), names[prog]))}


def screens_golden_path(name):
    return os.path.join(ROOT, 'tests', 'replay', 'golden', 'screens', name + '.json')


def changed_saves(d):
    """{NAME: sha1} of d's saved game that are not the game folder's own"""
    game = save_files(data_dir())
    return {n: v for n, v in sorted(save_files(d).items()) if game.get(n) != v}


def screens_golden(name, check=False):
    """NAME's golden (golden/screens/NAME.json: a digest of each frame, and of what it saved) from two
    DOS runs, required identical; with CHECK, two DOS runs against the committed one"""
    runs = []
    for k in ('dos1', 'dos2'):
        o = os.path.join(ROOT, 'build', 'golden-work', 'screens', name, k)
        shutil.rmtree(o, ignore_errors=True)
        os.makedirs(o)
        start_dos(session(name, private=True), o)
        runs.append({'frames': frame_digests(os.path.join(o, 'dos.bin')), 'saves': changed_saves(os.path.join(o, 'dos-save'))})
        shutil.rmtree(o, ignore_errors=True)        # (the frames are large)
    if runs[0] != runs[1]:
        return 'the two DOS runs differ'
    new = dict(screens_meta(name), **runs[0])
    p = screens_golden_path(name)
    if check:
        return 'ok' if os.path.exists(p) and json.load(open(p)) == new else 'differs from the committed golden'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', newline='\n').write(json.dumps(new, indent=1) + '\n')
    return 'ok'


def screens_verify(name, exe, variant, out):
    """NAME in the port's build EXE against its golden"""
    p = screens_golden_path(name)
    if not os.path.exists(p):
        return 'no golden, or stale'
    g = json.load(open(p))
    if any(g.get(k) != v for k, v in screens_meta(name).items()):
        return 'no golden, or stale'
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    code = start_port(session(name, private=True), out, exe=exe, variant=variant)
    got = frame_digests(os.path.join(out, 'port.bin'))
    bad = [i for i, (a, b) in enumerate(zip(g['frames'], got)) if a != b]
    if code:
        return 'the port failed (%s)' % os.path.join(out, 'port.log')
    if bad or len(got) != len(g['frames']):
        with open(os.path.join(out, 'port.bin'), 'rb') as f:
            for i in bad[:4]:
                f.seek(i * FRAME)
                frame_png(f.read(FRAME), os.path.join(out, 'frame%04d_port.png' % i))
        return 'DIFFERS: %d of %d frames %s, the port has %d' % (len(bad), len(g['frames']), bad[:8], len(got))
    if g['saves'] and changed_saves(os.path.join(out, 'home')) != g['saves']:
        return 'DIFFERS: the saved game'
    os.remove(os.path.join(out, 'port.bin'))
    return 'ok'


def session_stage(name=None):
    """the saved game session NAME starts from: [_chargen]'s character, with the session's
    `setup` (tools/u6save.py commands: teleport, give, npc, set) applied to it, in
    build/dos/stage-NAME (cached by a sha1 of the commands, the character and u6save.py). DOS's
    runs and the port's start from the same files, so the session stays proved against DOS
    (PLAN-exact-port.md section 19). A session without `setup`, or none, is the character alone."""
    import hashlib, u6save
    base = chargen()
    setup = session(name).get('setup', []) if name else []
    if not setup:
        return base
    R = rc()
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    h = hashlib.sha1('\n'.join(setup).encode())
    h.update(open(os.path.join(base, 'SAVEGAME', 'OBJLIST'), 'rb').read())
    h.update(open(os.path.join(HERE, 'u6save.py'), 'rb').read())
    key = h.hexdigest()
    stage = os.path.join(os.path.dirname(base), 'stage-' + name)
    stamp = stage + '.sha1'
    if os.path.exists(stamp) and open(stamp).read().strip() == key and os.path.isdir(stage):
        return stage
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(base, stage)
    files = u6save.edit(stage, setup, base=data)
    print('rp: [%s] setup: %d commands, wrote %s' % (name, len(setup), ' '.join(files)))
    open(stamp, 'w').write(key + '\n')
    return stage


def conf_set(conf, section, settings):
    """conf (a DOSBox-X configuration's text) with settings {key: value} in [section], replacing
    the section's own lines for those keys. Section-aware: a comment that mentions "[cpu]" is
    left alone (the str.replace this replaces put "cycles=max" into such a comment's line and
    dropped the real section's cycles, so a recording ran at DOSBox-X's default speed)"""
    out, cur, done = [], None, False
    for line in conf.splitlines():
        t = line.strip()
        if t.startswith('[') and t.endswith(']'):
            cur = t[1:-1].strip().lower()
            out.append(line)
            if cur == section and not done:
                out += ['%s=%s' % kv for kv in settings.items()]
                done = True
            continue
        if cur == section and not t.startswith(('#', ';')) and '=' in t and t.split('=', 1)[0].strip().lower() in settings:
            continue
        out.append(line)
    if not done:
        out += ['[%s]' % section] + ['%s=%s' % kv for kv in settings.items()]
    return '\n'.join(out) + '\n'


def record(out, keys, wait=25, pace=2, timeout=300, feed=None, stage=None):
    """records KEYS then the stop key into OUT/RECORD.OUT and STATE.OUT (and the saved game).
    feed None: KEYS are AUTOTYPE's names, typed in real time, `wait` seconds after the start and
    `pace` apart. feed N: KEYS are tools/keyfeed.py's names, typed by KEYFEED.COM (mode bios,
    loaded high so that the program loads where it does in a replay) at the program's own key
    polls, N polls apart unless a key says KEY/GAP; the run is then the same on every host."""
    R = rc()
    if exhume('build'):
        return 1
    exe = os.path.join(R.work, R.exe_name)
    stop = (R.stop_key or 'F9').lower()
    keys = keys.split()
    if stop in [k.lower() for k in keys]:
        sys.exit('rp: the keys contain the stop key %s; it is sent after them' % stop)
    keys.append(stop)
    stage = stage or chargen()
    out = os.path.abspath(out)
    os.makedirs(out, exist_ok=True)
    for f in R.out_files + ['keys.txt']:
        if os.path.exists(os.path.join(out, f)):
            os.remove(os.path.join(out, f))
    tmp = tempfile.mkdtemp(prefix='u6rec-', dir=tmp_base())
    try:
        g = os.path.join(tmp, 'c')
        game_dir(R, g)
        shutil.copy(exe, os.path.join(g, R.exe_name))
        shutil.copytree(stage, g, dirs_exist_ok=True)
        # the same batch as replaydos.mjs's but for the AUTOTYPE line: another start-up (an
        # autoexec, a redirection) changed the environment's size and moved the program
        # (and [replay] dos_env, then the replay build's switches, [replay] env, set as replaydos.mjs sets them)
        sets = ['set %s' % e for e in R.dos_env] + ['set %s=%s' % (k, os.environ[k]) for k in R.env if os.environ.get(k)]
        conf = open(R.dosbox_conf, encoding='latin-1').read() if R.dosbox_conf else '[cpu]\n'
        if feed is None:
            bat = sets + ['autotype -w %g -p %g %s' % (wait, pace, ' '.join(keys)), R.exe_name, 'echo done > DONE.TXT', '']
            # the replays' configuration with the CPU as fast as the host can run it and turbo off,
            # so that AUTOTYPE's keys come in real time (tests/replay/README.md). The CPU settings
            # do not move the program; DOSBox-X's other settings and the batch do
            conf = conf_set(conf, 'cpu', {'cycles': 'max', 'turbo': 'false'})
        else:
            import keyfeed
            com = keyfeed.code(keyfeed.parse_keys(' '.join(keys), feed, 'bios'), mode='bios')[1]
            open(os.path.join(g, 'KEYFEED.COM'), 'wb').write(com)
            # LH: in an upper memory block, so that conventional memory is as in a replay
            bat = sets + ['lh KEYFEED.COM', R.exe_name, 'echo done > DONE.TXT', '']
        open(os.path.join(g, 'REPLAYRN.BAT'), 'w', newline='').write('\r\n'.join(bat))
        cf = os.path.join(tmp, 'record.conf')
        open(cf, 'w').write(conf)
        cmds = ['mount c "%s"' % g, 'c:', 'call REPLAYRN.BAT', 'exit']
        args = [dosbox_x(), '-defaultconf', '-conf', cf, '-silent', '-fastlaunch', '-nogui', '-nomenu'] + os.environ.get('RP_DOSBOX_ARGS', '').split()
        for c in cmds:
            args += ['-c', c]
        if feed is None:
            print('rp: recording %d keys (%s), %gs wait, one every %gs' % (len(keys), ' '.join(keys), wait, pace))
        else:
            print('rp: recording %d keys typed by KEYFEED.COM, %d polls apart: %s' % (len(keys), feed, ' '.join(keys)))
        t0 = time.time()
        try:
            subprocess.run(args, cwd=g, env=dict(env(), SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
        except subprocess.TimeoutExpired:
            print('rp: TIMEOUT after %d s: the game did not exit (killed)' % timeout)
        names = {n.upper(): n for n in os.listdir(g)}
        print('rp: DOSBox-X ran %.0f s; the game %s' % (time.time() - t0, 'exited' if 'DONE.TXT' in names else 'did NOT exit'))
        for f in R.out_files:
            if f in names:
                shutil.copy(os.path.join(g, names[f]), os.path.join(out, f))
                print('rp: %s %d bytes' % (f, os.path.getsize(os.path.join(out, f))))
        # the saved game the session left ([replay] saves), as replaydos.mjs copies it out of a replay
        for d in R.saves:
            if d.upper() in names and os.path.isdir(os.path.join(g, names[d.upper()])):
                if os.path.isdir(os.path.join(out, d)):
                    shutil.rmtree(os.path.join(out, d))
                os.makedirs(os.path.join(out, d))
                for f in os.listdir(os.path.join(g, names[d.upper()])):
                    shutil.copy(os.path.join(g, names[d.upper()], f), os.path.join(out, d, f.upper()))
        open(os.path.join(out, 'keys.txt'), 'w').write('wait %g pace %g\n%s\n' % (wait, pace, ' '.join(keys)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not os.path.exists(os.path.join(out, 'RECORD.OUT')) or not os.path.getsize(os.path.join(out, 'RECORD.OUT')):
        print('rp: no RECORD.OUT: the recording did not reach the stop key')
        return 1
    exhume('log', os.path.join(out, 'RECORD.OUT'))
    return 0


def replay(rec, out, stage=None):
    out = os.path.abspath(out)
    for f in ('STATE.OUT', 'TRACE.OUT'):
        if os.path.exists(os.path.join(out, f)):
            os.remove(os.path.join(out, f))
    # an earlier run's saves too: replaydos copies out the files a run leaves, so a file an
    # interrupted run left (an area's .TMP, which a finished run deletes) would stay and be compared
    shutil.rmtree(os.path.join(out, 'SAVEGAME'), ignore_errors=True)
    r = exhume('--stage', stage or chargen(), 'dos', os.path.abspath(rec), out)
    if not os.path.exists(os.path.join(out, 'STATE.OUT')):
        print('rp: the replay wrote no STATE.OUT')
        return r or 1
    return r


# ---- the port against DOS (PLAN-exact-port.md, Phase 2) ----

# The port's builds that rp.py makes and checks against DOS. Phase 2's exit asks for Linux and
# Windows, gcc and clang:
#   linux-gcc, linux-clang  CMake with gcc or clang. On Windows they are built and run in WSL, on
#                           WSL's own file system (~/u6port-replay, ~/u6port-replay-clang), which
#                           builds far faster than /mnt/c; elsewhere in build/port-linux-CC.
#   win-gcc, win-clang      native Windows builds with MSYS2 (U6_MSYS2, default C:\msys64):
#                           MINGW64's gcc and SDL2, or CLANG64's clang with MINGW64's SDL2
#                           (build/port-win-CC). They run with MINGW64's bin on PATH, for SDL2.dll.
# U6_PORT, if set, names an executable that is used as it is, run natively.
# Two more are for Linux only, and not part of --all (INSTRUMENTED: the compiler's flags, the
# linker's, Release's). `verify` fails a session whose port.log holds one of their reports:
#   linux-ubsan             gcc with UBSan's null pointer and table bounds checks: the first fault
#                           ends the run (UBSAN_OPTIONS=halt_on_error=0: all are reported)
#   linux-msan              clang with MemorySanitizer: variables read before they are set; all
#                           are reported, the run goes on
PORT_VARIANTS = ('linux-gcc', 'linux-clang', 'win-gcc', 'win-clang')
INSTRUMENTED = {
    'linux-ubsan': ('gcc', '-fsanitize=null,bounds -fno-omit-frame-pointer -g', '-fsanitize=null,bounds', '-O1'),
    'linux-msan': ('clang', '-fsanitize=memory -fsanitize-recover=memory -fno-sanitize-memory-param-retval '
                   '-fno-omit-frame-pointer -g', '-fsanitize=memory', '-O0'),
}


def sanitizer_reports(log):
    """the sanitizers' reports in a run's port.log that are the port's own: {place: count}. MSan
    also reports in the system's libraries (SDL's D-Bus), which are not built with it: a report
    counts when its innermost frame, or the one that called a libc function MSan stands in for,
    is in this repository's C"""
    found, frames = {}, None
    ours = re.compile(re.escape(ROOT) + r'/(?:port/\.\./)?((?:SRC|port|runtime|exhume)\w*/\S+?\.[chCH]:\d+)')
    for l in open(log, errors='replace'):
        if 'runtime error:' in l:
            m = ours.search(l)
            k = (m.group(1) if m else l.split(' runtime error:')[0]) + l.split('runtime error:')[1].rstrip()
            found[k] = found.get(k, 0) + 1
        elif ': MemorySanitizer:' in l and '==' in l:
            frames = 2                       # how many frames may still be looked at
        elif frames and re.match(r'\s+#[01] ', l):
            m = ours.search(l)
            if m:
                k = m.group(1) + ' read before it is set'
                found[k] = found.get(k, 0) + 1
            frames = frames - 1 if not m and '/build/port-' in l else 0
    return found
PORT_WSL_BUILD = {'linux-gcc': '~/u6port-replay', 'linux-clang': '~/u6port-replay-clang'}


def msys2(*p):
    return os.path.join(os.environ.get('U6_MSYS2', r'C:\msys64'), *p)


def wsl_path(p):
    """a Windows path as WSL sees it (C:/x/y is /mnt/c/x/y)"""
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:] if len(p) > 1 and p[1] == ':' else p


def on_wsl_side(variant='linux-gcc'):
    """whether the port runs through WSL: a Linux build on Windows, unless U6_PORT names an executable"""
    return os.name == 'nt' and variant.startswith('linux') and not os.environ.get('U6_PORT')


def port_env(variant):
    """the environment a native run of the port needs: MSYS2's DLLs (SDL2.dll, the C runtime's) on
    PATH for a Windows build"""
    e = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
    if variant.startswith('win'):
        dirs = [msys2('mingw64', 'bin')] + ([msys2('clang64', 'bin')] if variant == 'win-clang' else [])
        e['PATH'] = os.pathsep.join(dirs + [e.get('PATH', '')])
    if variant == 'linux-ubsan':
        e.setdefault('UBSAN_OPTIONS', 'print_stacktrace=1:halt_on_error=1')
    if variant == 'linux-msan':
        e.setdefault('MSAN_OPTIONS', 'halt_on_error=0:exit_code=0')
    return e


def port_build(variant='linux-gcc'):
    """builds the port (port/, CMake, Release) as VARIANT (PORT_VARIANTS). Returns the executable's
    path as the side that runs it sees it. U6_PORT names an executable to run instead (natively);
    U6_PORT_WSL one on WSL's side, for a Linux variant run from Windows (a sanitizer build)"""
    if os.environ.get('U6_PORT'):
        return os.environ['U6_PORT']
    if os.environ.get('U6_PORT_WSL') and on_wsl_side(variant):
        return os.environ['U6_PORT_WSL']
    if variant not in PORT_VARIANTS and variant not in INSTRUMENTED:
        sys.exit('rp: no port variant %s (there are: %s)' % (variant, ' '.join((*PORT_VARIANTS, *INSTRUMENTED))))
    cc = INSTRUMENTED[variant][0] if variant in INSTRUMENTED else variant.split('-')[1]
    src = os.path.join(ROOT, 'port')
    if on_wsl_side(variant):
        if variant in INSTRUMENTED:
            sys.exit('rp: %s is built on Linux only' % variant)
        b = PORT_WSL_BUILD[variant]
        # a failed build stops here (an old u6 left in the build folder is not run)
        cmd = ('cmake -S %s -B %s -DCMAKE_C_COMPILER=%s -DCMAKE_BUILD_TYPE=Release >/dev/null && '
               '{ cmake --build %s -j8 > %s/build.log 2>&1 || { grep -E "error|undefined" %s/build.log | head -40; exit 1; }; } && '
               'test -x %s/u6' % (shlex.quote(wsl_path(src)), b, cc, b, b, b, b))
        if subprocess.run(['wsl', '-e', 'bash', '-lc', cmd]).returncode:
            sys.exit('rp: the port did not build (in WSL, %s)' % b)
        return b + '/u6'
    b = os.path.join(ROOT, 'build', 'port-' + variant)
    if variant.startswith('linux'):
        if os.name == 'nt':
            sys.exit('rp: %s is built in WSL (unset U6_PORT)' % variant)
        cfg = ['cmake', '-S', src, '-B', b, '-DCMAKE_C_COMPILER=' + cc, '-DCMAKE_BUILD_TYPE=Release']
        if variant in INSTRUMENTED:
            _, cflags, ldflags, release = INSTRUMENTED[variant]
            cfg += ['-DCMAKE_C_FLAGS=' + cflags, '-DCMAKE_EXE_LINKER_FLAGS=' + ldflags, '-DCMAKE_C_FLAGS_RELEASE=' + release]
        bld, e = ['cmake', '--build', b, '-j8'], None
    else:
        if os.name != 'nt':
            sys.exit('rp: %s is built on Windows, with MSYS2' % variant)
        env_dir = 'clang64' if cc == 'clang' else 'ucrt64'      # where cmake and ninja are
        cmake = msys2(env_dir, 'bin', 'cmake.exe')
        cfg = [cmake, '-S', src, '-B', b, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
               '-DCMAKE_MAKE_PROGRAM=' + msys2(env_dir, 'bin', 'ninja.exe'),
               '-DCMAKE_C_COMPILER=' + (msys2('clang64', 'bin', 'clang.exe') if cc == 'clang' else msys2('mingw64', 'bin', 'gcc.exe')),
               '-DSDL2_DIR=' + msys2('mingw64', 'lib', 'cmake', 'SDL2').replace('\\', '/')]
        bld = [cmake, '--build', b, '-j8']
        # the compiler's own DLLs: MINGW64's for gcc, CLANG64's for clang
        e = dict(os.environ, PATH=os.pathsep.join([msys2('clang64' if cc == 'clang' else 'mingw64', 'bin'), os.environ.get('PATH', '')]))
    for cmd in (cfg, bld):
        r = subprocess.run(cmd, env=e, capture_output=True, text=True, errors='replace')
        if r.returncode:
            sys.exit('rp: the port did not build (%s):\n%s' % (b, (r.stdout + r.stderr)[-3000:]))
    return os.path.join(b, 'u6.exe' if variant.startswith('win') else 'u6')


def port_dgroup():
    """regenerates the port's DGROUP table (port/tools/gen_dgroup.py --masks: port/game/dgroup_port.c,
    tu_*.c, dgs_*.inc and exhume.toml's generated masks) from a port build's symbols, then builds
    the port again with it"""
    exe = port_build()
    nmf = os.path.join(rc().work, 'port.nm')
    os.makedirs(os.path.dirname(nmf), exist_ok=True)
    if on_wsl_side():
        r = subprocess.run(['wsl', '-e', 'bash', '-lc', 'nm -S --defined-only %s' % exe], capture_output=True, text=True)
    else:
        r = subprocess.run(['nm', '-S', '--defined-only', exe], capture_output=True, text=True)
    if r.returncode:
        sys.exit('rp: nm failed: %s' % r.stderr[-300:])
    open(nmf, 'w').write(r.stdout)
    if subprocess.run([sys.executable, os.path.join(ROOT, 'port', 'tools', 'gen_dgroup.py'), '--nm', nmf, '--masks']).returncode:
        return 1
    port_build()
    return 0


def port_replay(rec, out, exe=None, timeout=1800, variant='linux-gcc', stage=None, fixes=None, video=None):
    """replays REC (a RECORD.OUT of the replay DOS build) in the port (--dos-replay), from the
    character [_chargen] makes (or STAGE, a session's: session_stage), as tools/replay.py's
    run_port does: a fresh home folder with the stage in it, the game's own directory as --data;
    STATE.OUT and the home's SAVEGAME are copied to OUT, the port's log to OUT/port.log.
    VIDEO: an .mp4 to write the replay to (--video, ffmpeg; a test's, never committed)"""
    R = rc()
    exe = exe or port_build(variant)
    stage = stage or chargen()
    out = os.path.abspath(out)
    home = os.path.join(out, 'home')
    shutil.rmtree(home, ignore_errors=True)
    shutil.copytree(stage, home)
    for f in ('STATE.OUT', 'port.log'):
        if os.path.exists(os.path.join(out, f)):
            os.remove(os.path.join(out, f))
    shutil.rmtree(os.path.join(out, 'SAVEGAME'), ignore_errors=True)
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    args = ['--data', data, '--home', home, '--hidden', '--no-audio', '--dos-replay', os.path.abspath(rec)]
    if fixes:
        args += ['--fixes', fixes]
    if video:
        video = os.path.abspath(video)
        os.makedirs(os.path.dirname(video), exist_ok=True)
    print('rp: replaying %s in the port (%s%s)' % (rec, os.environ.get('U6_PORT') or (on_wsl_side(variant) and os.environ.get('U6_PORT_WSL')) or variant,
                                                   ', fixes ' + fixes if fixes else ''))
    t0 = time.time()
    if on_wsl_side(variant):
        line = 'SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout %d %s %s' % (
            timeout, exe, ' '.join(shlex.quote(wsl_path(a)) if os.path.exists(a) else shlex.quote(a) for a in args))
        if video:
            line += ' --video ' + shlex.quote(wsl_path(video))
        r = subprocess.run(['wsl', '-e', 'bash', '-lc', line], capture_output=True, text=True, errors='replace')
    else:
        try:
            r = subprocess.run([exe] + args + (['--video', video] if video else []), capture_output=True, text=True,
                               errors='replace', timeout=timeout, env=port_env(variant))
        except subprocess.TimeoutExpired:
            sys.exit('rp: the port did not finish within %d s' % timeout)
    open(os.path.join(out, 'port.log'), 'w').write(r.stdout + r.stderr)
    if video:
        print('rp: video %s (%s)' % (video, '%d KB' % (os.path.getsize(video) // 1024) if os.path.exists(video) else 'NOT written'))
    if os.path.exists(os.path.join(home, 'STATE.OUT')):
        shutil.move(os.path.join(home, 'STATE.OUT'), os.path.join(out, 'STATE.OUT'))   # moved: the long run's is 1.1 GB
    names = {n.upper(): n for n in os.listdir(home)}
    if 'SAVEGAME' in names:
        shutil.copytree(os.path.join(home, names['SAVEGAME']), os.path.join(out, 'SAVEGAME'))
    print('rp: the port exited with %d after %.0f s' % (r.returncode, time.time() - t0))
    if not os.path.exists(os.path.join(out, 'STATE.OUT')):
        print('rp: the port wrote no STATE.OUT (%s)' % os.path.join(out, 'port.log'))
        return r.returncode or 1
    return r.returncode


def port_run(exe, args, variant, timeout=600):
    """runs the port EXE with ARGS (paths turned into WSL's for a WSL build), no window, no sound;
    returns (exit code, output)"""
    if on_wsl_side(variant):
        line = 'SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout %d %s %s' % (
            timeout, exe, ' '.join(shlex.quote(wsl_path(a)) if os.path.isabs(a) else shlex.quote(a) for a in args))
        r = subprocess.run(['wsl', '-e', 'bash', '-lc', line], capture_output=True, text=True, errors='replace')
        return r.returncode, r.stdout + r.stderr
    try:
        r = subprocess.run([exe] + args, capture_output=True, text=True, errors='replace', timeout=timeout,
                           env=port_env(variant))
    except subprocess.TimeoutExpired:
        return -1, 'timed out after %d s' % timeout
    return r.returncode, r.stdout + r.stderr


# the port's own session for port-self: from the character [_chargen] makes, a few steps, a look
# north, passes, the game saved (ctrl+s, Y); times in ms from the start (each key also waits for
# the game to take the one before: portmain.c's --keys)
SELF_KEYS = ('3000:left 3400:down 3800:down 4200:right 4600:l 5000:up 5400:enter 6000:space '
             '6400:space 6800:space 7200:space 8000:^s 9000:Y')


def save_files(d):
    """{NAME: sha1} of the files in the SAVEGAME folder of d (matched without case)"""
    if not os.path.isdir(d):
        return {}
    sg = [n for n in os.listdir(d) if n.upper() == 'SAVEGAME']
    if not sg:
        return {}
    p = os.path.join(d, sg[0])
    return {n.upper(): sha1(os.path.join(p, n)) for n in os.listdir(p) if os.path.isfile(os.path.join(p, n))}


def same_saves(what, a, b):
    fa, fb = save_files(a), save_files(b)
    bad = sorted(n for n in set(fa) | set(fb) if fa.get(n) != fb.get(n))
    print('rp: saves (%s): %d files, %s' % (what, len(fa), 'all identical' if not bad and fa else
                                           'DIFFER: ' + ' '.join(bad) if bad else 'none'))
    return 1 if bad or not fa else 0


def port_self(out, variant='linux-gcc', keys=SELF_KEYS):
    """The port against itself, through Exhume's recorder (PLAN-exact-port.md, Phase 2 task 4):
    1. a session recorded with --record (the dumps too) from [_chargen]'s character, KEYS typed
       and then F9; replayed with --replay --out, and the two runs' dumps compared (replay.py
       compare --same-build) and their saved games;
    2. the same keys in a black box session (no --record, ended by --run-ms), replayed from its
       recordings/ folder with --out: the saved games compared (a black box has no dumps)."""
    out = os.path.abspath(out)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    exe = port_build(variant)
    R = rc()
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    stage = chargen()
    common = ['--data', data, '--hidden', '--no-audio']
    res = {}

    def home(name):
        h = os.path.join(out, name)
        shutil.copytree(stage, h)
        return h

    def run(what, args, log):
        t0 = time.time()
        code, text = port_run(exe, common + args, variant)
        open(os.path.join(out, log), 'w').write(text)
        print('rp: %s: exit %d after %.0f s (%s)' % (what, code, time.time() - t0, log))
        return code

    print('== 1. --record, --replay --out (%s)' % variant)
    h1 = home('home-rec')
    run('record', ['--home', h1, '--game', '--record', os.path.join(out, 'rec'), '--keys', keys + ' 16000:f9',
                   '--run-ms', '60000'], 'rec.log')
    run('replay', ['--home', home('home-rep'), '--replay', os.path.join(out, 'rec'), '--out', os.path.join(out, 'rep')],
        'rep.log')
    res['recording = replay'] = exhume('compare', os.path.join(out, 'rec'), os.path.join(out, 'rep'), '--same-build')
    res['saves: recording = replay'] = same_saves('recording, replay', h1, os.path.join(out, 'rep'))

    print('\n== 2. the black box (%s)' % variant)
    h2 = home('home-bb')
    run('black box', ['--home', h2, '--game', '--keys', keys, '--run-ms', '16000'], 'bb.log')
    recs = sorted(os.listdir(os.path.join(h2, 'recordings'))) if os.path.isdir(os.path.join(h2, 'recordings')) else []
    if not recs:
        print('rp: the black box session left no recording')
        res['black box'] = 1
    else:
        bb = os.path.join(h2, 'recordings', recs[-1])
        run('black box replay', ['--home', home('home-bbrep'), '--replay', bb, '--out', os.path.join(out, 'bbrep')],
            'bbrep.log')
        res['saves: black box = replay'] = same_saves('black box, replay', h2, os.path.join(out, 'bbrep'))
    print()
    for k, v in res.items():
        print('rp port-self: %-28s %s' % (k, 'DIFFERENT' if v else 'identical'))
    return 1 if any(res.values()) else 0


def dos_value(n, rec='smoke.rec'):
    """recorded value N of a DOS recording (replay.py log's VALUEn): 1 the random seed (fixed by
    KEYFEED's clock in a `feed` session), 2 farcoreleft() as the replay DOS build gets it under
    DOSBox-X (every DOS recording of this build has the same)"""
    cmd = [sys.executable, os.path.join(EXHUME_TOOLS, 'replay.py'), '--config', CONFIG, 'log',
           os.path.join(ROOT, 'tests', 'replay', rec)]
    m = re.search(r'VALUE%d:([0-9A-F]+)' % n, subprocess.run(cmd, cwd=ROOT, env=env(), capture_output=True, text=True).stdout)
    if not m:
        sys.exit('rp: no VALUE%d in tests/replay/%s' % (n, rec))
    return int(m.group(1), 16)


def dos_farcore():
    return dos_value(2)


def port_keys_of(keys, gap=800, start=2000):
    """a session's keyfeed key names (tests/replay/sessions.toml `keys`) as the port's --keys
    script: one key every GAP ms from START (the port types each once the game has taken the one
    before, so the times are only the earliest); t:TEXT is its letters, ctrl+x is ^x"""
    out, t = [], start
    for k in keys.split():
        k = k.split('/')[0]
        if k.startswith('t:'):
            names = list(k[2:])
        elif k.startswith('ctrl+'):
            names = ['^' + k[5:]]
        else:
            names = [k]
        for n in names:
            out.append('%d:%s' % (t, n))
            t += gap
    return ' '.join(out)


def port_record(out, name, variant='linux-gcc', fixes=None, enhance=None):
    """A session recorded in the port: for what DOS's key feeders cannot type, the mouse
    (sessions.toml `port_keys`, the port's --keys script: MS:KEY, MS:click:X,Y ...; F9 is added),
    or a session's own `keys` (port_keys_of) played with the port's FIXES (--fixes, port/sys/fixes.h).
    It starts from the session's stage, as DOS's runs do, with --farcore set to DOS's figure, so
    that a recording without fixes (OUT/rec/RECORD.OUT, with the port's dumps) replays in the
    replay DOS build: `rp.py check OUT2 --session NAME --rec OUT/rec/RECORD.OUT` replays it twice
    in DOS, and `rp.py port-check` holds the port to those replays. One with fixes is the port's
    alone (format 5: DOS reads up to 4)."""
    s = session(name)
    if 'port_keys' not in s and 'keys' not in s:
        sys.exit('rp: session %s has neither port_keys nor keys' % name)
    out = os.path.abspath(out)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    exe = port_build(variant)
    R = rc()
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    home = os.path.join(out, 'home')
    shutil.copytree(session_stage(name), home)
    args = ['--data', data, '--home', home, '--hidden', '--no-audio', '--game', '--record', os.path.join(out, 'rec'),
            '--farcore', str(dos_farcore())]
    if 'port_keys' not in s and s.get('feed'):
        # typed as KEYFEED.COM types it in DOS (the port's --feed), with DOS's seed: without
        # fixes or enhancements the run is the DOS recording's; with them it differs where they act
        import keyfeed
        stop = (R.stop_key or 'F9').lower()
        script = keyfeed.parse_keys(' '.join(s['keys'].split() + [stop]), s['feed'], 'bios')
        args += ['--feed', ' '.join('%d:%X' % (g, ax) for g, ax in script), '--seed', str(dos_value(1)),
                 '--cpuspeed', str(dos_value(10)), '--run-ms', '900000']
    else:
        keys = (s['port_keys'] if 'port_keys' in s else port_keys_of(s['keys'])).split()
        last = max(int(k.split(':', 1)[0]) for k in keys)
        args += ['--keys', ' '.join(keys + ['%d:f9' % (last + 3000)]), '--run-ms', str(last + 60000)]
    args += (['--fixes', fixes] if fixes else []) + (['--enhance', enhance] if enhance else [])
    t0 = time.time()
    code, text = port_run(exe, args, variant)
    open(os.path.join(out, 'rec.log'), 'w').write(text)
    print('rp: [%s] recorded in the port (%s%s): exit %d after %.0f s' % (
        name, variant, (', fixes ' + fixes if fixes else '') + (', enhance ' + enhance if enhance else ''), code, time.time() - t0))
    rec = os.path.join(out, 'rec', 'RECORD.OUT')
    if not os.path.exists(rec):
        print('rp: no %s (%s)' % (rec, os.path.join(out, 'rec.log')))
        return 1
    exhume('log', rec)
    return 0


def port_saves(dos, port, stage=None):
    """the saved game the session left, DOS's against the port's. DOS's run holds the whole
    SAVEGAME (the game's copy, the stage over it, and what the session wrote); the port's home
    holds the stage and what the session wrote, and reads the rest from the game's directory.
    So every file DOS's run changed from the game's own (with the stage) must be in the port's,
    with the same bytes, and every file in the port's must be DOS's. Returns the number of
    differences."""
    R = rc()
    data = os.path.join(ROOT, R.data) if not os.path.isabs(R.data) else R.data
    def files(d):
        if not os.path.isdir(d):
            return {}
        return {n.upper(): os.path.join(d, n) for n in os.listdir(d) if os.path.isfile(os.path.join(d, n))}
    def ci(root, name):
        for n in os.listdir(root):
            if n.upper() == name:
                return os.path.join(root, n)
        return os.path.join(root, name)
    base = files(ci(data, 'SAVEGAME'))
    base.update(files(os.path.join(stage or chargen(), 'SAVEGAME')))
    fd, fp = files(os.path.join(dos, 'SAVEGAME')), files(os.path.join(port, 'SAVEGAME'))
    bad = 0
    changed = [n for n in sorted(fd) if n not in base or sha1(fd[n]) != sha1(base[n])]
    for n in changed:
        if n not in fp:
            print('rp: saves: %s changed in DOS, not written by the port' % n); bad += 1
    for n in sorted(fp):
        if n not in fd:
            print('rp: saves: %s only in the port' % n); bad += 1
        elif sha1(fp[n]) != sha1(fd[n]):
            print('rp: saves: %s differs' % n); bad += 1
    print('rp: saves: %d files DOS changed, %d in the port\'s home, %s' % (
        len(changed), len(fp), 'all identical' if not bad else '%d differences' % bad))
    return bad


def check_dgroup_para():
    """exhume.toml's [replay.segments] first_block_para must be DGROUP's paragraph in the replay
    build's RGAME.MAP (its _DATA segment), which moves when the code before it grows; a stale
    value makes the cross comparison pair code segments wrongly"""
    import re
    if build():
        sys.exit('rp: the replay build failed')
    t = open(os.path.join(rc().work, 'RGAME.MAP'), encoding='latin-1').read()
    m = re.search(r'^\s*([0-9A-F]{5})H\s+[0-9A-F]{5}H\s+[0-9A-F]{5}H\s+_DATA\s+DATA', t, re.M)
    para = int(m.group(1), 16) >> 4
    have = tomllib.load(open(CONFIG, 'rb'))['replay']['segments']['first_block_para']
    if have != para:
        sys.exit('rp: exhume.toml [replay.segments] first_block_para is %04Xh, RGAME.MAP has DGROUP at '
                 '%04Xh: set it (and run python tools/rp.py port-dgroup)' % (have, para))


def port_check(out, rec, variants=('linux-gcc',), stage=None, fixes=None, video=None, dos=None, timeout=1800):
    """REC replayed in DOS (DOSBox-X) and in each of the port's builds VARIANTS, each one's dumps
    compared with DOS's across the builds (replay.py compare: the masks of both scopes,
    [replay.segments]) and its saved games with DOS's. One variant's run goes to OUT/port, more
    to OUT/port-VARIANT. STAGE: the saved game REC starts from (session_stage), by default the
    character alone. FIXES: the port replays with those fixes on (port/sys/fixes.h); a session
    that reaches none of the faults must still be DOS's, one that does differs from that point.
    DOS: an existing DOS replay of REC (a directory with its STATE.OUT and saves, as `rp.py check`
    writes) used instead of replaying again; TIMEOUT: seconds for each run, DOS's and the port's."""
    out = os.path.abspath(out)
    check_dgroup_para()
    exes = [(v, port_build(v)) for v in variants]   # all built before anything runs
    if timeout > 900:                          # replay.py's DOS runs stop at 900 s unless told
        os.environ['EXHUME_DOS_TIMEOUT'] = str(int(timeout))
    dosdir = os.path.abspath(dos) if dos else os.path.join(out, 'dos')
    if not dos and replay(rec, dosdir, stage):
        return 1
    res = {}
    for v, exe in exes:
        d = os.path.join(out, 'port' if len(exes) == 1 else 'port-' + v)
        mp4 = os.path.join(video, '%s-%s%s.mp4' % (os.path.splitext(os.path.basename(rec))[0], v,
                                                    '-fixes' if fixes else '')) if video else None
        if port_replay(rec, d, exe, timeout=int(timeout), variant=v, stage=stage, fixes=fixes, video=mp4):
            print('rp: the port failed (%s)' % os.path.join(d, 'port.log'))
        print('\n== DOS against the port (%s)' % v)
        r = exhume('compare', dosdir, d)
        print('\n== the saved games (%s)' % v)
        b = port_saves(dosdir, d, stage)
        res[v] = (r, b)
    if len(exes) > 1:
        print('\n== summary')
        for v, (r, b) in res.items():
            print('  %-12s checkpoints %s, saves %s' % (v, 'identical' if not r else 'DIFFER', 'identical' if not b else 'DIFFER'))
    return 1 if any(r or b for r, b in res.values()) else 0


def golden_sessions(names):
    """the sessions NAMES ('all' or none: every tests/replay/NAME.rec, then START_SESSIONS)"""
    recs = sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, 'tests', 'replay')) if f.endswith('.rec'))
    if not names or names == ['all']:
        return recs + list(START_SESSIONS)
    bad = [n for n in names if n not in recs and n not in START_SESSIONS]
    if bad:
        sys.exit('rp: no recording tests/replay/%s.rec' % bad[0])
    return names


def u6golden(*args):
    """tools/u6golden.py ARGS (a process of its own: Exhume's golden.py reads exhume.toml on import)"""
    return subprocess.run([sys.executable, os.path.join(HERE, 'u6golden.py')] + [str(a) for a in args], cwd=ROOT).returncode


def golden(names, check=False, redigest=False):
    """Each session's golden reference (tests/replay/golden/NAME/golden.json, tools/u6golden.py):
    its recording replayed in DOS twice from its stage, the two runs required identical (dumps and
    saves), then the digests written. CHECK writes nothing: the new DOS runs are compared with the
    committed golden instead. The long run takes about 30 minutes a run.
    The first run is kept (build/golden-work/NAME/dos1, with its recording's sha1), so
    REDIGEST writes the goldens again from it without DOS, after a change to what the digests
    see (golden/segslots.json); a session with no kept run, or whose recording has changed since,
    is replayed as usual."""
    os.environ.setdefault('EXHUME_DOS_TIMEOUT', '3600')     # the long run's DOS runs
    work = os.path.join(ROOT, 'build', 'golden-work')    # not where a rebuild of the replay EXE empties it
    res = {}
    for name in golden_sessions(names):
        if name in START_SESSIONS:
            print('\n== %s' % name)
            res[name] = screens_golden(name, check)
            continue
        rec = os.path.join(ROOT, 'tests', 'replay', name + '.rec')
        stage = session_stage(name)
        d1, d2 = os.path.join(work, name, 'dos1'), os.path.join(work, name, 'dos2')
        mark = os.path.join(work, name, 'dos1.rec.sha1')
        print('\n== %s' % name)
        if redigest and not check and os.path.exists(os.path.join(d1, 'STATE.OUT')) and os.path.exists(mark) \
                and open(mark).read().strip() == sha1(rec):
            res[name] = 'ok' if u6golden('write', name, d1, stage) == 0 else 'not written'
            continue
        if replay(rec, d1, stage) or replay(rec, d2, stage):
            res[name] = 'a DOS run failed'
            continue
        if exhume('compare', d1, d2, '--same-build') or exhume('saves', d1, d2):
            res[name] = 'the two DOS runs differ'
            continue
        r = u6golden('verify', name, d1, stage, 'dos') if check else u6golden('write', name, d1, stage)
        res[name] = 'ok' if r == 0 else 'differs from the committed golden' if check else 'not written'
        shutil.rmtree(d2, ignore_errors=True)            # the dumps are large: the first run is kept
        if r == 0 and not check:
            open(mark, 'w').write(sha1(rec) + '\n')
    print('\n== golden%s' % (' --check' if check else ''))
    for n, v in res.items():
        print('  %-11s %s' % (n, v))
    return 0 if all(v == 'ok' for v in res.values()) else 1


def enhanced_sessions(names):
    """those of NAMES (golden_sessions') that have an `enhance`: {name: enhancements}"""
    s = tomllib.load(open(SESSIONS, 'rb'))
    return {n: s[n]['enhance'] for n in names if 'enhance' in s.get(n, {})}


def recording(name):
    """session NAME's recording, or enhanced/NAME's (Exhume's golden.py rec_of)"""
    return os.path.join(ROOT, 'tests', 'replay', *([name, 'session.rec'] if '/' in name else [name + '.rec']))


def same_as_dos(name):
    """the enhanced golden of session NAME has the same digests as DOS's: the enhancement did nothing"""
    def digests(n):
        g = json.load(open(os.path.join(ROOT, 'tests', 'replay', 'golden', n, 'golden.json')))
        return [c['secs'] for c in g['checkpoints']]
    return digests(name) == digests('enhanced/' + name)


def enhanced(names):
    """For each session with an `enhance` (the port's enhancements, docs/port/FIXES.md): its keys
    recorded again in the port with them on (tests/replay/enhanced/NAME/session.rec, which names
    them, so a replay has them on), that recording replayed, the two runs required identical, and the replay's
    digests written as a golden of its own (golden/enhanced/NAME). DOS has no such run: look at the
    screens (`rp.py show build/enhanced/NAME/replay/STATE.OUT DIR`) before committing. The session's
    DOS golden must exist, and the enhanced run must differ from it, or it would show nothing."""
    todo = enhanced_sessions(golden_sessions(names))
    if not todo:
        sys.exit('rp: none of these sessions has an `enhance`')
    res = {}
    for name, enh in todo.items():
        out = os.path.join(ROOT, 'build', 'enhanced', name)
        rec = recording('enhanced/' + name)
        stage = session_stage(name)
        if port_record(out, name, enhance=enh):
            res[name] = 'the recording failed'
            continue
        os.makedirs(os.path.dirname(rec), exist_ok=True)
        shutil.copyfile(os.path.join(out, 'rec', 'RECORD.OUT'), rec)
        rep = os.path.join(out, 'replay')
        if port_replay(rec, rep, stage=stage):
            res[name] = 'the replay failed'
        elif exhume('compare', os.path.join(out, 'rec'), rep, '--same-build'):
            res[name] = 'the replay differs from the recording'
        elif u6golden('write', 'enhanced/' + name, rep, stage, 'port'):
            res[name] = 'not written'
        else:
            res[name] = 'THE SAME AS DOS' if same_as_dos(name) else 'ok'
    print('\n== enhanced')
    for n, r in res.items():
        print('  %-11s %-22s %s' % (n, todo[n], r))
    return 0 if all(r == 'ok' for r in res.values()) else 1


def verify(names, variants, timeout=3600):
    """Each session replayed in the port's builds VARIANTS and compared with its golden (tools/
    u6golden.py verify): every checkpoint's digests and the saved games. No DOS needed. A session
    with an `enhance` is replayed twice: DOS's recording, and the port's with the enhancement on
    (enhanced/NAME), which must not be DOS's run."""
    work = os.path.join(ROOT, 'build', 'verify')     # not in the replay build's folder, which a rebuild empties
    res = {}
    names = golden_sessions(names)
    extra = enhanced_sessions(names)
    for v in variants:
        exe = port_build(v)
        for name in names + ['enhanced/' + n for n in extra]:
            if name in START_SESSIONS:
                res[(v, name)] = screens_verify(name, exe, v, os.path.join(work, v, name))
                continue
            rec = recording(name)
            if not os.path.exists(rec):
                res[(v, name)] = 'no recording (rp.py enhanced)'
                continue
            stage = session_stage(name.split('/')[-1])
            out = os.path.join(work, v, name)
            if port_replay(rec, out, exe, timeout=timeout, variant=v, stage=stage):
                res[(v, name)] = 'the port failed (%s)' % os.path.join(out, 'port.log')
                continue
            r = u6golden('verify', name, out, stage)
            res[(v, name)] = {0: 'ok', 1: 'DIFFERS', 2: 'no golden, or stale'}.get(r, 'error')
            if r == 0 and '/' in name and same_as_dos(name.split('/')[-1]):
                res[(v, name)] = 'THE SAME AS DOS: the enhancement does nothing'
            if v in INSTRUMENTED:
                log = os.path.join(out, 'port.log')
                found = sanitizer_reports(log)
                if found:
                    res[(v, name)] += ', but the sanitizer reports (%s)%s' % (log, ''.join(
                        '\n%28s%s (%d)' % ('', k, n) for k, n in sorted(found.items())))
            # the dumps are large (the long run's 1.1 GB): the port's own in its home always goes,
            # the copy in OUT unless the run differs
            for f in [os.path.join(out, 'home', 'STATE.OUT')] + ([os.path.join(out, 'STATE.OUT')] if r == 0 else []):
                if os.path.exists(f):
                    os.remove(f)
    print('\n== verify')
    for (v, n), r in res.items():
        print('  %-12s %-11s %s' % (v, n, r))
    return 0 if all(r == 'ok' for r in res.values()) else 1


def keys_of(a):
    """keys, wait, pace, feed: from --keys and the switches, or a session of sessions.toml (its
    feed, when it has one, says the keys are KEYFEED.COM's, that many polls apart)"""
    if a.keys:
        return a.keys, a.wait or 25, a.pace or 2, a.feed
    s = session(a.session or 'smoke')
    return s['keys'], a.wait or s.get('wait', 25), a.pace or s.get('pace', 2), a.feed or s.get('feed')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('build'); p.add_argument('--force', action='store_true')
    p = sub.add_parser('start-screens', help='U.EXE\'s and END.EXE\'s screens, DOS against the port, frame by frame'); p.add_argument('out'); p.add_argument('--session', default='_menu'); p.add_argument('--timeout', type=int, default=900)
    p = sub.add_parser('chargen'); p.add_argument('out', nargs='?', help='a stage directory (default build/dos/stage, cached)')
    p.add_argument('--force', action='store_true'); p.add_argument('--no-check', action='store_true')
    for name in ('record', 'check'):
        p = sub.add_parser(name)
        p.add_argument('out')
        p.add_argument('--session', help='a key script of tests/replay/sessions.toml (default smoke)')
        p.add_argument('--keys', help='AUTOTYPE key names, space-separated (without the stop key)')
        p.add_argument('--wait', type=float); p.add_argument('--pace', type=float)
        p.add_argument('--feed', type=int, help="type the keys with KEYFEED.COM (tools/keyfeed.py's names), N key polls apart")
        p.add_argument('--timeout', type=float, default=300, help='seconds for the recording')
        if name == 'check':
            p.add_argument('--rec', help='a RECORD.OUT to replay instead of recording one')
    p = sub.add_parser('replay'); p.add_argument('rec'); p.add_argument('out')
    def setup_arg(p):
        p.add_argument('--session', help="the session REC was recorded from, for its saved game's setup "
                       '(tests/replay/sessions.toml, tools/u6save.py)')
    setup_arg(p)
    def variant_args(p, many):
        p.add_argument('--variant', action='append' if many else 'store', choices=(*PORT_VARIANTS, *INSTRUMENTED),
                       help='the port build (default linux-gcc)' + ('; repeatable' if many else ''))
        if many:
            p.add_argument('--all', action='store_true', help='every variant: %s' % ', '.join(PORT_VARIANTS))
    p = sub.add_parser('port'); p.add_argument('rec'); p.add_argument('out'); variant_args(p, False); setup_arg(p)
    p.add_argument('--video', help='write the replay as this .mp4 too (ffmpeg; not committed: e.g. build/videos/)')
    p.add_argument('--fixes', help="the port's fixes on (port/sys/fixes.h)")
    p = sub.add_parser('port-build'); variant_args(p, True)
    p = sub.add_parser('port-dgroup')
    p = sub.add_parser('port-check'); p.add_argument('out'); variant_args(p, True)
    p.add_argument('--rec', default=os.path.join(ROOT, 'tests', 'replay', 'first.rec'),
                   help='a RECORD.OUT of the replay DOS build (default tests/replay/first.rec)')
    setup_arg(p)
    p.add_argument('--fixes', help="the port replays with these fixes on (port/sys/fixes.h): all, or names")
    p.add_argument('--video', help='a folder for a video of each build\'s replay, REC-VARIANT.mp4 (ffmpeg; '
                   'not committed: e.g. build/videos)')
    p.add_argument('--dos', help="an existing DOS replay of REC to compare with (e.g. a `check`'s rep1), "
                   'instead of replaying again')
    p.add_argument('--timeout', type=float, default=1800, help='seconds for each run (DOS and port)')
    p = sub.add_parser('golden', help='each session\'s golden reference from two DOS runs (tools/u6golden.py)')
    p.add_argument('names', nargs='*', help='sessions (tests/replay/NAME.rec), or all (the default)')
    p.add_argument('--check', action='store_true', help='compare new DOS runs with the committed goldens; write nothing')
    p.add_argument('--redigest', action='store_true', help='write the goldens again from the kept DOS runs (no DOS), '
                   'after golden/segslots.json changed')
    p = sub.add_parser('verify', help='each session in the port, against its golden (no DOS)')
    p.add_argument('names', nargs='*', help='sessions, or all (the default)')
    variant_args(p, True)
    p = sub.add_parser('enhanced', help='the sessions with an `enhance`, recorded in the port with it on, and their goldens')
    p.add_argument('names', nargs='*', help='sessions, or all (the default)')
    p = sub.add_parser('stage'); p.add_argument('session')
    p = sub.add_parser('port-record'); p.add_argument('out'); p.add_argument('session'); variant_args(p, False)
    p.add_argument('--fixes', help="the port's fixes (port/sys/fixes.h): all, or names")
    p.add_argument('--enhance', help="the port's enhancements (port/sys/fixes.h): all, or names")
    p = sub.add_parser('port-self'); p.add_argument('out'); variant_args(p, True)
    p.add_argument('--keys', default=SELF_KEYS, help="the port's --keys script (MS:KEY ...; F9 is added)")
    p = sub.add_parser('compare'); p.add_argument('a'); p.add_argument('b'); p.add_argument('--cross', action='store_true')
    p = sub.add_parser('show'); p.add_argument('state'); p.add_argument('pngdir', nargs='?')
    p = sub.add_parser('log'); p.add_argument('rec')
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)   # ours in order with replay.py's, into a log too
    if a.cmd == 'build':
        return build(a.force)
    if a.cmd == 'start-screens':
        return start_screens(a.out, a.session, a.timeout)
    if a.cmd == 'chargen':
        st = chargen(a.force or bool(a.out), a.out, not a.no_check)
        print('rp: %s' % os.path.join(st, 'SAVEGAME', 'OBJLIST'))
        return 0
    # the saved game the session starts from: its setup over the character (session_stage)
    sess = getattr(a, 'session', None)
    if a.cmd in ('record', 'check') and not sess and not a.keys:
        sess = 'smoke'
    stage = session_stage(sess) if sess and a.cmd not in ('stage',) else None
    if a.cmd == 'stage':
        st = session_stage(a.session)
        print('rp: %s' % st)
        import u6save
        u6save.Save(st, u6save.default_base()).cmd_show()
        return 0
    if a.cmd == 'record':
        k, w, pc, fd = keys_of(a)
        return record(a.out, k, w, pc, a.timeout, fd, stage)
    if a.cmd == 'replay':
        return replay(a.rec, a.out, stage)
    if a.cmd == 'port':
        return port_replay(a.rec, a.out, variant=a.variant or 'linux-gcc', stage=stage, fixes=a.fixes, video=a.video)
    if a.cmd == 'port-dgroup':
        return port_dgroup()
    if a.cmd == 'port-record':
        return port_record(a.out, a.session, a.variant or 'linux-gcc', a.fixes, a.enhance)
    variants = PORT_VARIANTS if getattr(a, 'all', False) else (getattr(a, 'variant', None) or ['linux-gcc'])
    if a.cmd == 'golden':
        return golden(a.names, a.check, a.redigest)
    if a.cmd == 'enhanced':
        return enhanced(a.names)
    if a.cmd == 'verify':
        return verify(a.names, variants)
    if a.cmd == 'port-build':
        for v in variants:
            print('rp: %s: %s' % (v, port_build(v)))
        return 0
    if a.cmd == 'port-check':
        return port_check(a.out, a.rec, variants, stage, a.fixes, a.video, a.dos, a.timeout)
    if a.cmd == 'port-self':
        bad = 0
        for v in variants:
            bad |= port_self(a.out if len(variants) == 1 else os.path.join(a.out, v), v, a.keys)
        return bad
    if a.cmd == 'compare':
        return exhume('compare', a.a, a.b, *([] if a.cross else ['--same-build']))
    if a.cmd == 'show':
        return exhume('show', a.state, *([a.pngdir] if a.pngdir else []))
    if a.cmd == 'log':
        return exhume('log', a.rec)
    # check
    out = os.path.abspath(a.out)
    rec = a.rec
    if not rec:
        k, w, pc, fd = keys_of(a)
        if record(os.path.join(out, 'rec'), k, w, pc, a.timeout, fd, stage):
            return 1
        rec = os.path.join(out, 'rec', 'RECORD.OUT')
    if a.timeout > 900:                        # replay.py's DOS runs stop at 900 s unless told
        os.environ['EXHUME_DOS_TIMEOUT'] = str(int(a.timeout))
    bad = 0
    for d in ('rep1', 'rep2'):
        print('\n== replay %s' % d)
        bad |= replay(rec, os.path.join(out, d), stage) != 0
    if bad:
        print('rp check: a replay failed')
        return 1
    res = {}
    if not a.rec:
        print('\n== the recording against the first replay')
        res['recording = replay 1'] = exhume('compare', os.path.join(out, 'rec'), os.path.join(out, 'rep1'), '--same-build')
    print('\n== the two replays')
    res['replay 1 = replay 2'] = exhume('compare', os.path.join(out, 'rep1'), os.path.join(out, 'rep2'), '--same-build')
    if rc().saves:
        print('\n== the saved games ([replay] saves)')
        if not a.rec:
            res['saves: rec = replay 1'] = exhume('saves', os.path.join(out, 'rec'), os.path.join(out, 'rep1'))
        res['saves: replay 1 = 2'] = exhume('saves', os.path.join(out, 'rep1'), os.path.join(out, 'rep2'))
    print('\n== the screens of replay 2 (%s)' % os.path.join(out, 'png'))
    exhume('show', os.path.join(out, 'rep2'), os.path.join(out, 'png'))
    print()
    for k, v in res.items():
        print('rp check: %-22s %s' % (k, 'DIFFERENT' if v else 'identical' if k.startswith('saves') else
                                      'identical apart from the masks'))
    return 1 if any(res.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
