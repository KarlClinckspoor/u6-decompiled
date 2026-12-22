#!/usr/bin/env python3
"""The PC speaker's sound in DOS against the port's, as waveforms.

    python3 tools/soundcmp.py run OUT [NAME ...] [--port EXE] [--cycles N]
                                    record tests/replay/sounds.toml's sessions in DOS with the
                                    sound captured, and replay each in the port
    python3 tools/soundcmp.py port OUT [NAME ...] [--port EXE]
                                    only the port's side again, from OUT's recordings
    python3 tools/soundcmp.py compare OUT [NAME ...]
                                    how alike the waveforms are (needs numpy and scipy)

For each session OUT/NAME holds RECORD.OUT, dos.wav and port.wav. DOS: the replay build
(rp.py build), its keys typed by KEYFEED.COM, in DOSBox-X with the PC speaker on, no sound card
and DX-CAPTURE writing the mixer's sound in emulated time. The CPU runs at a speed the game can
measure (--cycles, instructions a millisecond): at the replays' 300000 its 16-bit count wraps,
and the busy loops that time the sounds no longer fit CpuSpeed. The port: --speaker-wav.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, time, tomllib, wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rp, keyfeed  # noqa: E402

RATE = 44100
GAP = 0.001                 # seconds
DOSBOX_LOWPASS = 2500       # Hz, about: from the edges of its waveform
SOUNDS = os.path.join(ROOT, 'tests', 'replay', 'sounds.toml')


def sessions(names):
    s = tomllib.load(open(SOUNDS, 'rb'))
    bad = [n for n in names if n not in s]
    if bad:
        sys.exit('soundcmp: no session %s in %s' % (' '.join(bad), SOUNDS))
    return {n: part(rp.session(s[n]['from']), s[n].get('part')) if 'from' in s[n] else s[n] for n in (names or s)}


def part(s, p):
    """session S, or part [i, n] of its keys, cut where a spell begins (a c after a space)"""
    if not p:
        return s
    k = s['keys'].split()
    at = [i for i in range(len(k)) if k[i] == 'c' and (i == 0 or k[i - 1] == 'space')] + [len(k)]
    lo, hi = ((len(at) - 1) * q // p[1] for q in (p[0] - 1, p[0]))
    return dict(s, keys=' '.join(k[at[lo]:at[hi]]))


def data_dir(out, music):
    """the port's --data: the game's folder, or links to its files with CONFIG.U6 saying no music"""
    data = os.path.join(ROOT, rp.rc().data)
    if music:
        return data
    d = os.path.join(out, 'data')
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n in os.listdir(data):
        if n.upper() == 'CONFIG.U6':
            open(os.path.join(d, n), 'wb').write(no_music(open(os.path.join(data, n), 'rb').read()))
        else:
            os.symlink(os.path.join(data, n), os.path.join(d, n))
    return d


def no_music(config):
    """CONFIG.U6 (letters: the screen, m for a mouse, a388 for an AdLib) without a music card"""
    c = config.split(b'\0')[0].lower()
    return (c[:2] + b'n').ljust(len(config), b'\0')


def stage_of(name, s, tmp):
    """the character with the session's setup applied, in tmp"""
    import u6save
    R = rp.rc()
    stage = os.path.join(tmp, 'stage')
    shutil.copytree(rp.chargen(), stage)
    if s.get('setup'):
        u6save.edit(stage, s['setup'], base=os.path.join(ROOT, R.data))
    return stage


def dos(name, s, out, cycles, timeout, music):
    R = rp.rc()
    exe = os.path.join(R.work, R.exe_name)
    tmp = tempfile.mkdtemp(prefix='u6snd-', dir=rp.tmp_base())
    try:
        stage = stage_of(name, s, tmp)
        shutil.rmtree(os.path.join(out, 'stage'), ignore_errors=True)
        shutil.copytree(stage, os.path.join(out, 'stage'))
        g, cap = os.path.join(tmp, 'c'), os.path.join(tmp, 'cap')
        os.makedirs(cap)
        rp.game_dir(R, g)
        if not music:
            cfg = os.path.join(g, next(n for n in os.listdir(g) if n.upper() == 'CONFIG.U6'))
            data = no_music(open(cfg, 'rb').read())
            open(cfg, 'wb').write(data)
        shutil.copy(exe, os.path.join(g, R.exe_name))
        shutil.copytree(stage, g, dirs_exist_ok=True)
        keys = s['keys'] + ' ' + (R.stop_key or 'F9').lower()
        com = keyfeed.code(keyfeed.parse_keys(keys, s['feed'], 'bios'), mode='bios')[1]
        open(os.path.join(g, 'KEYFEED.COM'), 'wb').write(com)
        # DX-CAPTURE is in one of Z:'s folders, which one depends on the DOSBox-X
        path = 'PATH=Z:\\;Z:\\SYSTEM;Z:\\BIN;Z:\\DOS;Z:\\DEBUG'
        bat = ['set %s' % e for e in R.dos_env if not e.startswith('PATH=')] + \
              ['set ' + path, 'lh KEYFEED.COM', 'DX-CAPTURE /A ' + R.exe_name, 'echo done > DONE.TXT', '']
        open(os.path.join(g, 'RUN.BAT'), 'w', newline='').write('\r\n'.join(bat))
        conf = open(R.dosbox_conf, encoding='latin-1').read()
        for sec, kv in (('dosbox', {'captures': cap}), ('cpu', {'cycles': 'fixed %d' % cycles, 'turbo': 'false'}),
                        ('mixer', {'nosound': 'false', 'rate': '44100'}),
                        ('speaker', {'pcspeaker': 'true', 'pcrate': '44100'}),
                        ('sblaster', {'sbtype': 'none', 'oplmode': 'none'})):
            conf = rp.conf_set(conf, sec, kv)
        # not rp.run_dosbox: its -silent mutes the capture, and turbo stretches the emulated time
        cf = os.path.join(tmp, 'run.conf')
        open(cf, 'w').write(conf)
        args = [rp.dosbox_x(), '-defaultconf', '-conf', cf, '-fastlaunch', '-nogui', '-nomenu']
        for c in ('mount c "%s"' % g, 'c:', 'call RUN.BAT', 'exit'):
            args += ['-c', c]
        t0 = time.time()
        with open(os.path.join(out, 'dosbox.log'), 'w') as log:
            try:
                subprocess.run(args, cwd=g, env=dict(rp.env(), SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'),
                               stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
                secs = time.time() - t0
            except subprocess.TimeoutExpired:
                secs = None
        got = {n.upper(): n for n in os.listdir(g)}
        wavs = sorted(f for f in os.listdir(cap) if f.lower().endswith('.wav'))
        if secs is None or 'DONE.TXT' not in got or 'RECORD.OUT' not in got or not wavs:
            print('%-12s DOS FAILED: %s; files %s' % (name, 'timeout' if secs is None else '%.0f s' % secs, wavs))
            return 1
        for f in ('RECORD.OUT', 'STATE.OUT'):
            if f in got:
                shutil.move(os.path.join(g, got[f]), os.path.join(out, f))
        shutil.move(os.path.join(cap, wavs[-1]), os.path.join(out, 'dos.wav'))
        print('%-12s DOS %.0f s, %d KB of sound' % (name, secs, os.path.getsize(os.path.join(out, 'dos.wav')) // 1024))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def port(name, out, exe, music):
    """port.wav, the port as it plays; port-dosbox.wav, with the delay loops costing what they do
    on DOSBox's CPU"""
    data = data_dir(out, music)
    r = port_run(name, out, exe, data, 'port.wav', []) or \
        port_run(name, out, exe, data, 'port-dosbox.wav', ['--dosbox-cpu'])
    if os.path.exists(os.path.join(out, 'STATE.OUT')):
        os.remove(os.path.join(out, 'STATE.OUT'))
    return r


def port_run(name, out, exe, data, wavname, more):
    home = os.path.join(out, 'home')
    shutil.rmtree(home, ignore_errors=True)
    shutil.copytree(os.path.join(out, 'stage'), home)
    wav = os.path.join(out, wavname)
    if os.path.exists(wav):
        os.remove(wav)
    r = subprocess.run([exe, '--data', data, '--home', home, '--hidden', '--no-audio',
                        '--speaker-wav', wav, '--dos-replay', os.path.join(out, 'RECORD.OUT')] + more,
                       capture_output=True, text=True, errors='replace', timeout=300)
    open(os.path.join(out, 'port.log'), 'w').write(r.stdout + r.stderr)
    st = os.path.join(home, 'STATE.OUT')
    same = ''
    if os.path.exists(st):
        # the game's state too: the sounds are worth comparing only if both played the same game.
        # The dumps are large, and not kept
        dst = os.path.join(out, 'STATE.OUT')
        if os.path.exists(dst):
            c = subprocess.run([sys.executable, os.path.join(HERE, 'rp.py'), 'compare', dst, st, '--cross'],
                               capture_output=True, text=True, errors='replace')
            what = sorted(set(re.findall(r'(\w+) (\d+) bytes? differ', c.stdout)))
            same = ', the game state %s' % ('identical' if c.returncode == 0 else
                                            'DIFFERS: ' + (', '.join('%s %s bytes' % w for w in what[:8]) or '?'))
        os.remove(st)
    if r.returncode or not os.path.exists(wav):
        print('%-12s port FAILED (%d): %s' % (name, r.returncode, (r.stdout + r.stderr)[-300:]))
        return 1
    print('%-12s %s: %d KB of sound%s' % (name, wavname[:-4], os.path.getsize(wav) // 1024, same))
    return 0


def load(path):
    """a WAV as the speaker's level (0 at rest), every rest cut to GAP: DOS's work between two
    sounds, or two steps of a missile's flight, takes time; the port's takes none on its replay's
    clock. The port's gets DOSBox's low-pass filter in place of speaker.c's high-pass one"""
    import numpy as np
    from scipy.ndimage import minimum_filter1d
    from scipy.signal import lfilter
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float).reshape(-1, w.getnchannels()).mean(1)
    assert w.getframerate() == RATE, path
    if not path.endswith('dos.wav'):
        # undo speaker.c's high-pass (hp = k * (hp + level - last level)), then DOSBox's low-pass
        k = 1 - 6.283185307 * 40 / RATE
        d = a / k - np.append(0, a[:-1])
        d[np.abs(d) < 3] = 0                    # the samples' rounding
        a = np.cumsum(d)
        a -= minimum_filter1d(a, RATE // 10)    # and what the rounding added up to
        p = np.exp(-6.283185307 * DOSBOX_LOWPASS / RATE)
        a = lfilter([1 - p], [1, -p], a)
    on = np.flatnonzero(a > 0.05 * a.max())
    near = np.zeros(len(a) + 1, int)            # each sounding sample and GAP after it are kept
    np.add.at(near, on, 1)
    np.add.at(near, np.minimum(on + int(GAP * RATE), len(a)), -1)
    return a[np.cumsum(near)[:-1] > 0]


def follow(x, y):
    """how like x's waveform y's is, 10 ms at a time: the correlation (1: the same) at the place
    that fits best near where the last 10 ms were found, since the clocks drift apart along the
    way, or further off after several that fitted nowhere"""
    import numpy as np
    n, at, lost, out = RATE // 100, 0, 0, []
    if len(y) < n:
        return np.zeros(1)
    for i in range(0, len(x) - n + 1, n):
        w = x[i:i + n] - x[i:i + n].mean()
        e = w @ w
        if e < 1e5:                             # no change in it to compare
            at += n
            continue
        slack = RATE * (3 if lost < 3 else 60) // 1000
        lo = max(0, min(at - slack, len(y) - n))
        hi = max(lo + n, min(len(y), at + slack + n))
        v = np.lib.stride_tricks.sliding_window_view(y[lo:hi], n)
        m = v.mean(1)
        c = v @ w / np.sqrt(np.maximum((v * v).sum(1) - n * m * m, 1.0) * e)
        j = int(c.argmax())
        out.append(float(c[j]))
        fits = c[j] > 0.8
        lost = 0 if fits else lost + 1
        at = (lo + j if fits else at) + n
    return np.array(out or [0.0])


def compare(name, out):
    """prints how like dos.wav's each port WAV's sound is, and for the scale how like it is to
    the port's played backwards: what the same search finds in the wrong sound"""
    import numpy as np
    x = load(os.path.join(out, 'dos.wav'))
    print('%-12s DOS %4.1f s' % (name, len(x) / RATE), end='')
    for f in ('port.wav', 'port-dosbox.wav'):
        y = load(os.path.join(out, f))
        c, w = follow(x, y), follow(x[:5 * RATE], y[::-1])
        print(' | %s %4.1f s: likeness %.3f, %3.0f%% over 0.9 (backwards %.2f, %2.0f%%)' % (
            f[:-4], len(y) / RATE, np.median(c), 100 * (c > .9).mean(), np.median(w), 100 * (w > .9).mean()), end='')
    print(flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['run', 'port', 'compare'])
    ap.add_argument('out')
    ap.add_argument('names', nargs='*')
    ap.add_argument('--port', default=os.path.join(ROOT, 'build', 'port-linux-gcc', 'u6'))
    ap.add_argument('--cycles', type=int, default=3000)   # it wraps from 3580 on
    ap.add_argument('--music', action='store_true', help="keep CONFIG.U6's music card: its driver's interrupt, "
                    'which takes the CPU 60 times a second, then stretches the sounds in DOS')
    ap.add_argument('--timeout', type=int, default=300)
    a = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    bad = 0
    for name, s in sessions(a.names).items():
        out = os.path.join(os.path.abspath(a.out), name)
        if a.cmd == 'compare':
            if os.path.exists(os.path.join(out, 'port-dosbox.wav')):
                compare(name, out)
            else:
                print('%-12s not run' % name)
                bad += 1
            continue
        os.makedirs(out, exist_ok=True)
        r = dos(name, s, out, a.cycles, a.timeout, a.music) if a.cmd == 'run' else 0
        bad += r or port(name, out, os.path.abspath(a.port), a.music)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
