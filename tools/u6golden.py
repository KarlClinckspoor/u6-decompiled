"""Golden references for Ultima VI's sessions: Exhume's golden.json (exhume/tools/golden.py),
with this project's two differences. tools/rp.py's `golden` and `verify` run it; it is a process
of its own because Exhume's tools read exhume.toml when they are imported.

    python3 tools/u6golden.py write NAME DOSRUN STAGE [KIND]
        write tests/replay/golden/NAME/golden.json from DOSRUN (a DOS replay's directory, which
        rp.py has compared with a second one: identical), the session starting from STAGE. NAME
        enhanced/SESSION with KIND port: the port's run with the session's enhancement on, which
        DOS cannot make (rp.py enhanced)
    python3 tools/u6golden.py verify NAME RUN STAGE [KIND]
        compare RUN (a port replay's directory, or a DOS one with KIND dos) with the golden;
        exit 1 with the differences, 2 when the golden is missing or stale

The two differences from Exhume's golden:
- **The stage.** Each session starts from its own saved game (rp.py's session_stage: the
  character with the session's `setup` applied by tools/u6save.py). The golden keeps the SHA-256
  of every file of that stage, and a golden whose stage has changed is stale, as one whose
  recording has.
- **The far segments' slots** (golden/segslots.json and segslots-2.json, tools/segslots.py): the
  SHA-256 of the lists (in one JSON form, so a checkout's line ends do not change it) is kept, since
  they change the digests: a golden is compared with the lists it was made with, and is stale if
  they are gone. New goldens use the newest file.
- **The saved games.** A DOS run's SAVEGAME is the whole folder: the game's own files, the
  stage over them and what the session wrote. The port's home holds the stage and what it
  wrote, and reads the rest from the game's folder (rp.py's port_saves). So the golden keeps
  the hash of every file of DOS's SAVEGAME (`saves`) and the names of those the session
  changed from the game's own with the stage (`saves_changed`): a run's every file must have
  DOS's bytes, and every changed one must be there.

Everything else is golden.py's: a BLAKE2b-64 digest of each dump section at each checkpoint, as
tools/replay.py compares DOS with the port (the masks, the string junk, the far segments), the
recording's SHA-256, the replay DOS build's (a golden made by another build is flagged), no game
data and no dump. The screen is in the digests (SCRN); no PNG is written (golden.py writes one
for a VGA section, which this game's dumps do not have).
"""
import hashlib, json, os, sys

import dumps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.argv[1:1] = ['--config', os.path.join(ROOT, 'exhume.toml')]   # read by golden.py's import
sys.path.insert(0, os.path.join(ROOT, 'exhume', 'tools'))
import golden as G                                                   # noqa: E402

R = G.R
del sys.argv[1:3]

# the words that hold far segments, for canon (tools/segslots.py; too many for exhume.toml): the
# lists by their digest. New sessions reach new words; a file changed would make every golden stale,
# so a longer list is a new file, and each golden is compared with the one it was made with
SLOT_LISTS = {}
SLOTS_DIGEST = None                     # the newest file's, which goldens are written with


def use_slots(digest):
    """canon takes the far segments' words from the lists of this digest"""
    G.SEG_SLOTS = SLOT_LISTS[digest]


for _name in ('segslots.json', 'segslots-2.json', 'segslots-3.json'):
    _file = os.path.join(G.GOLDEN, _name)
    if os.path.exists(_file):
        _slots = json.load(open(_file))['slots']
        # the lists' digest, not the file's: a checkout's line ends (CRLF on Windows) leave it alone
        SLOTS_DIGEST = hashlib.sha256(json.dumps(_slots, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        SLOT_LISTS[SLOTS_DIGEST] = {R._sec(k): tuple(v) for k, v in _slots.items()}
        use_slots(SLOTS_DIGEST)


def canon(ck):
    """golden.py's canon, but a slot word naming far block 0 is taken as 0. In the port that
    block's segment is 0, so a slot's every zero would name it there and not in DOS, where it is
    the load segment; replay.py's compare, which pairs two dumps, never meets this, since it
    skips equal words. So a pointer to block 0 and a zero digest alike."""
    out = {}
    segs = ck['secs'].get('SEGS')
    for tag, x in ck['secs'].items():
        if tag in ('NULL', 'SEGS'): continue
        b = bytearray(x)
        for t, lo, hi, _ in R.ALWAYS + R.CROSS:
            if t == tag: b[lo:hi] = bytes(len(b[lo:hi]))
        for lo, hi in R.string_junk(tag, x):
            b[lo:hi] = bytes(len(b[lo:hi]))
        ids = []
        for off in G.SEG_SLOTS.get(tag, ()):
            if segs and off + 2 <= len(b):
                i = G.seg_identity(b[off] | b[off + 1] << 8, segs)
                if i == 'S0':
                    b[off:off + 2] = b'\0\0'
                elif i:
                    ids.append(f'{off:X}={i}'); b[off:off + 2] = b'\0\0'
        h = hashlib.blake2b(bytes(b), digest_size=8)
        if ids: h.update(';'.join(ids).encode())
        out[tag.strip()] = h.hexdigest()
    return out


G.canon = canon


def read_dump(d):
    """replay.py's read_dump, with a checkpoint that has no SEGS (the game writes it once its far
    blocks exist: from the first level on) given the run's first SEGS, as replay.py's compare
    pairs such dumps: neither the load segment nor the far heap's start moves during a run.
    The sections stay in the file until they are asked for (tools/dumps.py): the quest's dump is
    2.9 GB"""
    return dumps.read_dump(d, first_segs=True)


R.read_dump = read_dump


def files_sha(d):
    """{relative path (upper case, /): SHA-256} of every file under d"""
    out = {}
    for top, _, names in os.walk(d):
        for n in names:
            p = os.path.join(top, n)
            out[os.path.relpath(p, d).replace(os.sep, '/').upper()] = G.sha256(p)
    return dict(sorted(out.items()))


def saves_dir(d):
    for n in os.listdir(d) if os.path.isdir(d) else []:
        if n.upper() == 'SAVEGAME' and os.path.isdir(os.path.join(d, n)):
            return os.path.join(d, n)
    return os.path.join(d, 'SAVEGAME')


def base_saves(stage):
    """{NAME: SHA-256} of the saved game a session starts from: the game folder's SAVEGAME with
    the stage's over it (rp.py port_saves's base)"""
    data = RC_DATA
    out = {('SAVEGAME/' + k.split('/')[-1]): v for k, v in files_sha(saves_dir(data)).items()}
    out.update({('SAVEGAME/' + k.split('/')[-1]): v for k, v in files_sha(saves_dir(stage)).items()})
    return out


RC_DATA = R.DATA


def write(name, run, stage, kind='dosbox-x'):
    meta = G.golden_meta(name, run, kind, None)
    base = base_saves(stage)
    meta['u6_stage'] = {'files': files_sha(stage)}
    meta['segslots_sha256'] = SLOTS_DIGEST
    meta['saves_changed'] = sorted(f for f, h in meta['saves'].items() if base.get(f) != h)
    n = G.write_golden(name, run, meta)
    print('u6golden: %s: %d checkpoints, %d saved-game files (%d changed by the session)' % (
        name, n, len(meta['saves']), len(meta['saves_changed'])))
    return 0


def verify(name, run, stage, kind='port'):
    g = G.load_golden(name)
    if not g:
        print('u6golden: %s: no golden (rp.py golden %s)' % (name, name))
        return 2
    bad = [why for fatal, why in G.stale(name, g) if fatal]
    if (g.get('u6_stage') or {}).get('files') != files_sha(stage):
        bad.append('the session\'s stage (its setup, the character or u6save.py) has changed since the golden was made')
    if g.get('segslots_sha256') in SLOT_LISTS:
        use_slots(g['segslots_sha256'])
    else:
        bad.append('the golden/segslots*.json it was made with has changed (rp.py golden --redigest)')
    if bad:
        for why in bad:
            print('u6golden: %s: stale: %s' % (name, why))
        return 2
    flag = G.build_flag(g)
    if flag:
        print('u6golden: %s: note: %s' % (name, flag))
    # the saved games as rp.py's port_saves compares them: a run with the whole folder (DOS's)
    # against all of DOS's; a port run's files against DOS's bytes, the changed ones required
    mine = G.save_hashes(run)
    if kind == 'dos':
        want = g['saves']
        missing = []
    else:
        want = {f: g['saves'][f] for f in mine if f in g['saves']}
        missing = [f for f in g.get('saves_changed', []) if f not in mine]
    g = dict(g, saves=want)
    ok, lines = G.compare_golden(name, g, run, kind)
    for f in missing:
        lines.append('saved game %s: changed by the session in DOS, not written by the %s' % (f, kind))
        ok = False
    for line in lines:
        print('u6golden: %s: %s' % (name, line))
    print('u6golden: %s: %s' % (name, 'identical to the golden (%d checkpoints, saves)' % len(g['checkpoints'])
                                 if ok else 'DIFFERENT from the golden'))
    return 0 if ok else 1


def main(a):
    if len(a) >= 4 and a[0] == 'write':
        return write(a[1], os.path.abspath(a[2]), os.path.abspath(a[3]), *a[4:5])
    if len(a) >= 4 and a[0] == 'verify':
        return verify(a[1], os.path.abspath(a[2]), os.path.abspath(a[3]), a[4] if len(a) > 4 else 'port')
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
