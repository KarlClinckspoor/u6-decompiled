"""The words of the dump sections where far segments are kept, for the goldens
(tests/replay/golden/segslots.json, which tools/u6golden.py gives golden.py as its
[replay.segments] slots: canon replaces each with the far block it names, so that a golden made
in DOS is compared with the port without the second dump that replay.py's compare works them
out from).

    python3 tools/segslots.py OUT.json PAIR_DIR|DOSRUN+PORTRUN ...

Each PAIR_DIR holds a DOS run and port runs of one session (rp.py port-check's OUT: `dos` and
`port` or `port-VARIANT`); DOSRUN+PORTRUN names the two runs outright. For every checkpoint the two share, replay.py's segment_words finds the
words where DOS has one far block's segment and the port the same block's; their offsets, by
section, over all the pairs, are written to OUT.json (added to what it holds already).

They are many (about 1,100 in one session): the graphics driver's tables of far pointers (GDRV),
the far heap's block headers (GRMM), and the game's far pointers in DATA and BSS."""
import json, os, sys

import dumps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.argv[1:1] = ['--config', os.path.join(ROOT, 'exhume.toml')]
sys.path.insert(0, os.path.join(ROOT, 'exhume', 'tools'))
import replay as R                                                    # noqa: E402
out = sys.argv[3]
args = sys.argv[4:]

slots = {}
if os.path.exists(out):
    slots = {k: set(v) for k, v in json.load(open(out)).get('slots', {}).items()}
for d in args:
    if '+' in d:            # DOSRUN+PORTRUN: one pair named outright (the long run's DOS run lives elsewhere)
        dosdir, portdir = d.split('+', 1)
        pairs = [os.path.abspath(portdir)]
    else:
        dosdir = os.path.join(d, 'dos')
        pairs = [os.path.join(d, p) for p in sorted(os.listdir(d))
                 if p.startswith('port') and os.path.exists(os.path.join(d, p, 'STATE.OUT'))]
    if not os.path.exists(os.path.join(dosdir, 'STATE.OUT')) or not pairs:
        print('segslots: %s: no dos and port runs' % d, file=sys.stderr)
        continue
    a = dumps.read_dump(dosdir)
    seen = {}               # a section as in the checkpoint before, in both runs, has the same words
    for p in pairs:
        b = dumps.read_dump(p)
        for ca, cb in zip(a, b):
            ca, cb = ca['secs'], cb['secs']
            sa, sb = ca.get('SEGS'), cb.get('SEGS')
            if not sa or not sb:
                continue
            for tag, x in ca.items():
                if tag in ('NULL', 'SEGS') or tag not in cb or seen.get(tag) == (x, cb[tag], sa, sb):
                    continue
                seen[tag] = (x, cb[tag], sa, sb)
                for lo, _ in R.segment_words(x, cb[tag], sa, sb):
                    slots.setdefault(tag.strip(), set()).add(lo)
    print('segslots: %s: %d offsets so far' % (os.path.basename(d), sum(map(len, slots.values()))), file=sys.stderr)

os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
json.dump({'about': 'made by tools/segslots.py from the DOS and port runs of the sessions (rp.py port-check): '
                    'the offsets of the words, by dump section, that hold a far segment',
           'slots': {k: sorted(v) for k, v in sorted(slots.items())}}, open(out, 'w'), indent=0)
print('segslots: %s: %s' % (out, ', '.join('%s %d' % (k, len(v)) for k, v in sorted(slots.items()))))
