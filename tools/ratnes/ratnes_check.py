#!/usr/bin/env python3
"""ratnes_check.py - play our FCEUX movies on RatNes (https://github.com/mikolalysenko/ratnes) and compare the game state.

subcommands
  trace  MOVIE.fm2 OUT.npy           record the reference: game-state bytes after every frame on FCEUX 2.3.0 (needs --lib)
  rnm    MOVIE.fm2 OUT.rnm STATE     write the movie as a RatNes movie for one power-on state
  replay MOVIE.fm2 REF.npy [STATE..] play it on RatNes in the given power-on states (default: 18) and report where the
                                     game state differs from the reference, and whether it gets back in step
  retune MOVIE.fm2 REF.npy OUT.fm2 STATE   repair a desynchronised movie by random search: before each break, change only
                                     B, Up and Down until the game state is back on the reference

STATE is RAM/get-first/dot-offset[/alignment], for example stripes/0/2, fill:00/1/0 or fill:ff/0/1.
"In step" means: the bytes in STATE_BYTES equal the reference after every frame (from frame 200 on; the boot is skipped).
A single differing frame is not a break: the random-number byte can be off for a few frames and come back. "breaks" means
that the state kept differing for PERSIST frames in a row, or was still different at the end.
REF.npy is the FCEUX trace of the run that the movie should follow. For a re-tuned movie that is the trace of the movie it
was made from; its own FCEUX trace can differ from that for a few frames.
RatNes boots this game 10 frames (fill:00), 7 or 8 frames (fill:ff) earlier than FCEUX, 0 with FCEUX's own RAM pattern
(stripes). The movie's leading blank frames are cut by that amount, so that the game gets every press at the same game frame.

RatNes is run as a separate program: --ratnes "COMMAND", for example a sandbox wrapper followed by the binary. If the wrapper
shows the ROM or the work directory under other names, give them with --rom-inside and --work-inside.
After retune, run replay on the result and tools/verify.py on FCEUX: a repair is only a candidate until both pass.
Nothing here is a proof. A replay that stays in step is a fact about RatNes's model for that one power-on state.
"""
import argparse
import os
import random
import shlex
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'))
import rm2  # noqa: E402

# frame-rule counter, stage, X screen, X, X sub, Y, Y sub, energy, boss energy, RNG
STATE_BYTES = [0x1C, 0x2A, 0x440, 0x460, 0x480, 0x4A0, 0x4C0, 0x6C0, 0x6C1, 0x4A]
SKIP = 200                       # frames of boot and title that are not compared
PERSIST = 2000                   # replay: this many differing frames in a row count as a break
SETTLE = 60                      # retune: a difference that lasts this long gets repaired
RAMS = ('stripes', 'fill:00', 'fill:ff')
ALL = ['%s/%d/%d' % (r, g, d) for r in RAMS for g in (0, 1) for d in (0, 1, 2)]


def parse_state(s):
    p = s.split('/')
    ram, g, d = p[0], int(p[1]), int(p[2])
    al = int(p[3]) if len(p) > 3 else 0
    boot = {'stripes': 0, 'fill:00': 10, 'fill:ff': 8 if d == 2 else 7}[ram]
    return ram, g, d, al, boot


def header(state):
    ram, g, d, al, _ = parse_state(state)
    return ('rnm 1\nregion ntsc\npower-on.ram %s\npower-on.alignment %d\npower-on.get-first %d\n'
            'power-on.dot-offset %d\nport0 gamepad\nport1 none\nport2 none\n' % (ram, al, g, d))


class Rat:
    """One `ratnes pipe` process, powered on in the given state."""

    def __init__(self, a, state):
        self.a = a
        os.makedirs(a.work, exist_ok=True)
        self.tag = '%s_%d_%d' % (state.replace('/', '').replace(':', ''), os.getpid(), random.randrange(1 << 30))
        with open(os.path.join(a.work, self.tag + '.rnm'), 'w') as f:
            f.write(header(state))
        self.p = subprocess.Popen(shlex.split(a.ratnes) + ['pipe', a.rom_inside or a.rom, '--movie',
                                  os.path.join(a.work_inside or a.work, self.tag + '.rnm')],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1 << 20)
        if not self.p.stdout.readline().startswith(b'ok'):
            sys.exit('ratnes pipe did not start')

    def cmd(self, *lines):
        self.p.stdin.write(('\n'.join(lines) + '\n').encode())
        self.p.stdin.flush()
        r = [self.p.stdout.readline() for _ in lines]
        if not all(x.startswith(b'ok') for x in r):
            raise RuntimeError(r)
        return r

    def step(self, pads):
        """Play frames without reading RAM."""
        out, i = [], 0
        while i < len(pads):
            j = i
            while j < len(pads) and pads[j] == pads[i]:
                j += 1
            out.append('step_n %d %02x 00' % (j - i, pads[i]))
            i = j
        for k in range(0, len(out), 200):
            self.cmd(*out[k:k + 200])

    def play(self, pads):
        """Play frames; returns the STATE_BYTES after each."""
        res = np.zeros((len(pads), len(STATE_BYTES)), np.uint8)
        for i in range(0, len(pads), 64):
            lines = []
            for p in pads[i:i + 64]:
                lines += ['step_n 1 %02x 00' % p, 'peek 0000 2048']
            r = self.cmd(*lines)
            for j in range(len(r) // 2):
                ram = bytes.fromhex(r[2 * j + 1].split()[3].decode())
                res[i + j] = [ram[x] for x in STATE_BYTES]
        return res

    def path(self):
        return os.path.join(self.a.work_inside or self.a.work, self.tag + '.st')

    def save(self):
        self.cmd('save ' + self.path())

    def load(self):
        self.cmd('load ' + self.path())

    def close(self):
        self.p.stdin.close()
        self.p.wait()
        for e in ('.rnm', '.st'):
            if os.path.exists(os.path.join(self.a.work, self.tag + e)):
                os.remove(os.path.join(self.a.work, self.tag + e))


def compare(r, pads, ref, k, boot, persist):
    """Play from frame k on. Returns (break, differing): the first frame of a difference that lasted `persist` frames or
    until the end (None if there is none), and every differing frame before that. Movie numbering without the boot shift."""
    seen, run = [], None
    while k < len(pads):
        n = min(512, len(pads) - k)
        diff = (r.play(pads[k:k + n]) != ref[k:k + n]).any(1)
        for i in range(n):
            f = k + i
            if not diff[i] or f + boot < SKIP:
                run = None
                continue
            run = f if run is None else run
            seen.append(f)
            if f - run + 1 >= persist:
                return run, [x for x in seen if x < run]
        k += n
    return run, [x for x in seen if run is None or x < run]


def load(a, state):
    _, _, _, _, boot = parse_state(state)
    pads = [p for _, p in rm2.read_fm2(a.movie)[1]] + [0] * 300
    ref = np.load(a.ref)
    if len(ref) < len(pads):
        sys.exit('the reference is shorter than the movie plus 300 frames')
    return pads[boot:], ref[boot:len(pads)], boot


def trace(a):
    pads = [p for _, p in rm2.read_fm2(a.movie)[1]] + [0] * 300
    e = rm2.Emu(a.lib, a.rom)
    out = np.zeros((len(pads), len(STATE_BYTES)), np.uint8)
    for i, p in enumerate(pads):
        e.frame(p)
        b = bytes(e.ramblock(0, 2048))
        out[i] = [b[x] for x in STATE_BYTES]
    np.save(a.out, out)
    print('%d frames recorded' % len(out))


def make_rnm(a):
    _, _, _, _, boot = parse_state(a.state)
    pads = [p for _, p in rm2.read_fm2(a.movie)[1]][boot:]
    with open(a.out, 'w') as f:
        f.write(header(a.state) + ''.join('f . %s -\n' % rm2.pad_to_fm2(p) for p in pads))
    print('%d frames written for %s' % (len(pads), a.state))


def replay(a):
    good = 0
    for s in a.states or ALL:
        pads, ref, boot = load(a, s)
        r = Rat(a, s)
        d, seen = compare(r, pads, ref, 0, boot, PERSIST)
        r.close()
        good += d is None
        note = ''
        if seen:
            note = ' (%d frame%s between %d and %d differ and the state comes back)' % (
                len(seen), 's' * (len(seen) > 1), seen[0] + boot, seen[-1] + boot)
        print('%-12s %s%s' % (s, 'to the end' if d is None else 'breaks at frame %d' % (d + boot), note), flush=True)
    print('to the end in %d of %d states' % (good, len(a.states or ALL)))


def retune(a):
    random.seed(a.seed)
    pads, ref, boot = load(a, a.state)
    hdr, fr = rm2.read_fm2(a.movie)
    last = len(fr) - boot                       # frames from here on are padding and cannot be edited
    orig, t0, tries = list(pads), time.time(), 0
    r = Rat(a, a.state)
    d = compare(r, pads, ref, 0, boot, SETTLE)[0]
    while d is not None and time.time() - t0 < a.seconds:
        print('breaks at frame %d (%d tries so far)' % (d + boot, tries), flush=True)
        r.close()
        r = Rat(a, a.state)
        start, stop = d - random.choice((50, 70, 90)), min(d + 1, last)
        if start < 0 or start >= stop or d + 13 > len(pads):
            break
        r.step(pads[:start])
        r.save()
        while time.time() - t0 < a.seconds:
            q = pads[start:stop]
            if random.random() < .5:
                q = [p & ~0x32 for p in q]
            for _ in range(random.randint(1, 6)):
                q[random.randrange(len(q))] ^= random.choice((2, 2, 2, 2, 16, 32, 34, 18))
            new = pads[:start] + q + pads[stop:]
            tries += 1
            r.load()
            r.step(new[start:d + 1])
            if (r.play(pads[d + 1:d + 13])[-1] != ref[d + 12]).any():
                continue
            r.load()
            d2 = compare(r, new, ref, start, boot, SETTLE)[0]       # from the first edited frame on
            if d2 is None or d2 > d + SETTLE:
                pads, d = new, d2
                break
    r.close()
    if d is not None:
        sys.exit('stopped at frame %d after %d tries; nothing written' % (d + boot, tries))
    rm2.write_fm2(a.out, hdr, [p for _, p in fr][:boot] + pads[:last])
    print('repaired after %d tries; %d frames differ from the input movie. Now run replay on it, and tools/verify.py' %
          (tries, sum(x != y for x, y in zip(orig, pads))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', required=True)
    ap.add_argument('--lib', help='librm2.so of FCEUX 2.3.0 (trace only)')
    ap.add_argument('--ratnes', help='command that runs ratnes')
    ap.add_argument('--work', default='ratnes-work', help='directory for header movies and savestates')
    ap.add_argument('--rom-inside')
    ap.add_argument('--work-inside')
    sub = ap.add_subparsers(dest='what', required=True)
    p = sub.add_parser('trace')
    p.add_argument('movie'), p.add_argument('out')
    p = sub.add_parser('rnm')
    p.add_argument('movie'), p.add_argument('out'), p.add_argument('state')
    p = sub.add_parser('replay')
    p.add_argument('movie'), p.add_argument('ref'), p.add_argument('states', nargs='*')
    p = sub.add_parser('retune')
    p.add_argument('movie'), p.add_argument('ref'), p.add_argument('out'), p.add_argument('state')
    p.add_argument('--seed', type=int, default=1), p.add_argument('--seconds', type=float, default=240)
    a = ap.parse_args()
    if a.what in ('replay', 'retune') and not a.ratnes:
        ap.error('--ratnes is needed')
    {'trace': trace, 'rnm': make_rnm, 'replay': replay, 'retune': retune}[a.what](a)


if __name__ == '__main__':
    main()
