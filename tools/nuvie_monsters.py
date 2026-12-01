#!/usr/bin/env python3
"""Compare Nuvie's U6 monster table (actor_tbl in scripts/u6/actor.lua) with the original's
monster class tables (SRC/monsdata.c): STR, DEX, INT, HP, damage, armour, alignment, the 15
ability flags, and the spell/weapon/armour/treasure lists. Prints one line per difference.

    python3 tools/nuvie_monsters.py SRC <nuvie>/data/scripts/u6/actor.lua \
        <scummvm>/devtools/create_ultima/files/ultima6/scripts/u6/actor.lua

See docs/NUVIE_DEVIATIONS.md.
"""
import re, sys
SRC = sys.argv[1]; luas = sys.argv[2:]
def defs(path):
    d = {}
    for m in re.finditer(r'#define\s+(\w+)\s+(0x[0-9A-Fa-f]+|\d+)\b', open(path, encoding='latin1').read()):
        d[m.group(1)] = int(m.group(2), 0)
    return d
C = {}
for h in ('obj.h', 'spells.h', 'monsdata.h'): C.update(defs(f'{SRC}/{h}'))
C.update(NEUTRAL=0, EVIL=0x20, GOOD=0x40, CHAOTIC=0x60)
txt = open(f'{SRC}/monsdata.c', encoding='latin1').read()
txt = re.sub(r'/\*.*?\*/', '', txt, flags=re.S)
txt = re.sub(r'#if 1.*?#endif', '', txt, flags=re.S)
def arr(name):
    m = re.search(name + r'\[\]\s*=\s*\{(.*?)\};', txt, re.S)
    out = []
    for tok in m.group(1).replace('\n', ' ').split(','):
        tok = tok.strip()
        if not tok: continue
        v = 0
        for part in tok.split('|'):
            part = part.strip()
            v |= C[part] if part in C else int(part, 0)
        out.append(v)
    return out
types = arr('MonsterTypes')[:-1]
tabs = {k: arr('Monster' + k) for k in ('Str', 'Dex', 'Int', 'Armor', 'Damage', 'HP', 'Alignment', 'Flags', 'InvIndex', 'InvLists')}
names = {v: k for k, v in C.items() if k.startswith('OBJ_')}
spn = {v: k for k, v in C.items() if k.startswith('SPELL_')}
FLAGBITS = [0x4000, 0x2000, 0x1000, 0x0800, 0x0400, 0x0200, 0x0100, 0x0080, 0x0040, 0x0020, 0x0010, 0x0008, 0x0004, 0x0002, 0x0001]
FLAGN = {b: k for k, b in C.items() if k.startswith('MONSTER_') and b in FLAGBITS}
AL = {'ALIGNMENT_NEUTRAL': 0, 'ALIGNMENT_EVIL': 0x20, 'ALIGNMENT_GOOD': 0x40, 'ALIGNMENT_CHAOTIC': 0x60, 'ALIGNMENT_DEFAULT': -1}
def orig(cls):
    L = tabs['InvLists']; p = tabs['InvIndex'][cls]; lists = []
    for _ in range(4):
        cur = []
        while L[p]: cur.append(L[p]); p += 1
        p += 1; lists.append(cur)
    fl = tabs['Flags'][cls]
    return dict(str=tabs['Str'][cls], dex=tabs['Dex'][cls], int=tabs['Int'][cls], hp=tabs['HP'][cls], dmg=tabs['Damage'][cls],
                align=tabs['Alignment'][cls], armor=tabs['Armor'][cls], flags=[1 if fl & b else 0 for b in FLAGBITS],
                spells=lists[0], weapons=lists[1], armors=lists[2], treasure=lists[3])
def parse_lua(path):
    s = open(path, encoding='latin1').read()
    s = s[s.index('actor_tbl = {'):]
    s = s[:s.index('\n}')]
    res = {}
    for line in s.splitlines():
        line = line.strip()
        m = re.match(r'\[(\d+)\]\s*=\s*\{(.*)\},?\s*(--.*)?$', line)
        if not m: continue
        body = m.group(2)
        subs = re.findall(r'\{([^}]*)\}', body)
        flat = re.sub(r'\{[^}]*\}', 'L', body)
        f = [x.strip() for x in flat.split(',')]
        sub = iter(subs); vals = []
        for x in f:
            if x == 'L': vals.append([int(y) for y in next(sub).split(',') if y.strip()])
            elif x in AL: vals.append(AL[x])
            else: vals.append(int(x))
        res[int(m.group(1))] = dict(str=vals[0], dex=vals[1], int=vals[2], hp=vals[3], dmg=vals[4], align=vals[5],
                                    flags=vals[6:21], spells=vals[21], weapons=vals[22], armors=vals[23], treasure=vals[24], armor=vals[25])
    return res
def nm(field, lst):
    f = spn if field == 'spells' else names
    return '{' + ', '.join(f.get(x, str(x)).replace('OBJ_', '').replace('SPELL_', '').lower() for x in lst) + '}'
for lua in luas:
    N = parse_lua(lua)
    print(f'##### {lua}: {len(N)} entries, original has {len(types)} classes')
    for cls, t in enumerate(types):
        o = orig(cls); label = f'class 0x{cls:02x} {names.get(t, t)} ({t})'
        if t not in N:
            print(f'{label}: MISSING from Nuvie table'); continue
        n = N[t]
        for k in ('str', 'dex', 'int', 'hp', 'dmg', 'armor', 'align'):
            if o[k] != n[k]: print(f'{label}: {k} orig={o[k]} nuvie={n[k]}')
        if o['flags'] != n['flags']:
            diff = [(FLAGN[b], o['flags'][i], n['flags'][i]) for i, b in enumerate(FLAGBITS) if o['flags'][i] != n['flags'][i]]
            print(f'{label}: flags ' + '; '.join(f'{fn} orig={a} nuvie={b}' for fn, a, b in diff))
        for k in ('spells', 'weapons', 'armors', 'treasure'):
            if o[k] != n[k]: print(f'{label}: {k} orig={nm(k, o[k])} nuvie={nm(k, n[k])}')
    extra = set(N) - set(types)
    if extra: print('extra Nuvie entries:', sorted(extra))
