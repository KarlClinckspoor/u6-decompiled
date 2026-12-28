"""A STATE.OUT read a checkpoint at a time. Exhume's replay.py read_dump holds a dump twice over
while it reads it and once after, and the quest's is 2.9 GB: more than a CI runner has to spare.
read_dump here gives the same list of checkpoints (dicts with kind, n, events, time and secs), whose
`secs` is read from the file each time it is asked for, and not kept."""
import mmap, os, struct


class Checkpoint(dict):
    def __init__(self, data, at, first=None, **head):
        super().__init__(head)
        self.data, self.at, self.first = data, at, first

    def __getitem__(self, k):
        if k != 'secs':
            return super().__getitem__(k)
        out = {tag: self.data[lo:hi] for tag, lo, hi in self.at}
        if self.first and not out.get('SEGS'):
            out['SEGS'] = self.first
        return out


def read_dump(path, first_segs=False):
    """FIRST_SEGS: a checkpoint without SEGS gets the run's first (tools/u6golden.py says why)"""
    if os.path.isdir(path):
        path = os.path.join(path, 'STATE.OUT')
    out = []
    if not os.path.getsize(path):
        return out
    with open(path, 'rb') as f:
        d = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    p = 0
    while p + 20 <= len(d):
        if d[p:p + 4] != b'CKPT':
            raise SystemExit('%s: no checkpoint at byte %d' % (path, p))
        kind, n, ev, t, ns = struct.unpack_from('<HHIIH', d, p + 4)
        p += 18
        at = []
        for _ in range(ns):
            if p + 8 > len(d):
                break
            tag, ln = d[p:p + 4].decode('latin1'), struct.unpack_from('<I', d, p + 4)[0]
            p += 8
            at.append((tag, p, min(p + ln, len(d))))
            p += ln
        out.append(Checkpoint(d, at, kind=kind, n=n, events=ev, time=t))
    if first_segs:
        first = next((s for s in (c['secs'].get('SEGS') for c in out) if s), None)
        for c in out:
            c.first = first
    return out
