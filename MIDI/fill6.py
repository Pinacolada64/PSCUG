"""Fill a MIDI file with fewer than 6 parts out to 6 voices for midi.prg.

usage: fill6.py <in.mid> <out.mid> <spec> [title] [bpm]
spec: comma-separated parts, "source:program:velocity[:octave]"
  source    channel 1-16 in the file; add t or b to take only the top or the
            bottom voice of a two-voice staff (soprano/alto on one channel)
  program   GM program to send (picks the player's instrument)
  velocity  loudness of the part, 1-127
  octave    semitones to move it, for doubling a part: 12, -12
A part may be listed more than once: that is how voices are doubled.  Every
spec entry gets its own channel, 1, 2, 3 ...  bpm replaces the file's tempo.
To play the file several times (verses), give one spec per verse with " / "
between them.
The counterpart for files with too many voices is reduce6.py.
"""
import sys
sys.path.insert(0, '.')
from midiscan import parse

MAXV = 6
src, dst, spec = sys.argv[1:4]
TITLE = (sys.argv[4] if len(sys.argv) > 4 else 'arranged for midi.prg').encode('latin1')[:120]
BPM = float(sys.argv[5]) if len(sys.argv) > 5 else None

fmt, div, tracks = parse(src)
tempos = []; notes = {}                       # channel -> [[start, end, pitch], ...]
for tr in tracks:
    held = {}
    for t, k, a, b in tr:
        if k == 'meta' and a == 0x51:
            tempos.append((t, b))
        elif k == 'ch' and a & 0xf0 in (0x80, 0x90):
            key = (a & 15, b[0])
            if a & 0xf0 == 0x90 and b[1] > 0:
                n = [t, None, b[0]]
                held.setdefault(key, []).append(n); notes.setdefault(a & 15, []).append(n)
            elif held.get(key):
                held[key].pop(0)[1] = t       # unisons: first on, first off

def split(ns):
    """Two-voice staff -> {'t': notes, 'b': notes}, following each voice."""
    out = {'t': [], 'b': []}
    for n in sorted(ns, key=lambda n: (n[0], -n[2])):
        free = [v for v in 'tb' if not out[v] or out[v][-1][1] <= n[0]]
        assert free, f'more than two voices at tick {n[0]}'
        if len(free) == 2:
            mates = sum(1 for m in ns if m[0] == n[0])
            if mates > 1:
                free = ['t']                  # highest of a pair starting together
            # one note for both: a unison, which files store as a single note
        for v in free:
            out[v].append(n)
    return out

sounding = [n for ns in notes.values() for n in ns if n[1] is not None]
period = max(n[1] for n in sounding) - min(n[0] for n in sounding)   # one verse
verses = spec.split('/')

ev = []                                       # (tick, order, bytes): 0 setup, 1 off, 2 on
for v, verse in enumerate(verses):
    at = v * period                           # a pickup starts as the last note ends
    start = min(n[0] for n in sounding) + at if v else 0
    if len(verses) > 1:
        print(f' verse {v+1}:')
    for c, item in enumerate(verse.strip().split(',')):
        f = item.split(':')
        voice = f[0][-1] if f[0][-1] in 'tb' else ''
        ns = notes[int(f[0].rstrip('tb')) - 1]
        if voice:
            ns = split(ns)[voice]
        program, vel, shift = int(f[1]), int(f[2]), int(f[3]) if len(f) > 3 else 0
        assert c != 9, 'channel 10 is drums'
        ev.append((start, 0, bytes([0xc0 | c, program])))
        for s, e, p in ns:
            if e is None or e <= s:
                continue
            ev += [(at + s, 2, bytes([0x90 | c, p + shift, vel])), (at + e, 1, bytes([0x80 | c, p + shift, 0]))]
        ps = [n[2] + shift for n in ns]
        print(f'  ch{c+1} from {f[0]:>3} program {program:3} velocity {vel:3}: {len(ns):4} notes, range {min(ps)}-{max(ps)}')
if BPM:
    tempos = [(0, round(60e6 / BPM).to_bytes(3, 'big'))]
ev += [(t + v * period, 0, b'\xff\x51\x03' + b) for t, b in dict(tempos).items()
       for v in range(len(verses)) if t or not v]
ev.sort(key=lambda e: e[:2])

held = 0; peak = 0
for t, o, m in ev:
    held += (o == 2) - (o == 1); peak = max(peak, held)
print(f'  max simultaneous: {peak}')
assert peak <= MAXV, 'too many voices: use reduce6.py'

def vlq(x):
    b = [x & 0x7f]; x >>= 7
    while x: b.insert(0, (x & 0x7f) | 0x80); x >>= 7
    return bytes(b)
data = vlq(0) + b'\xff\x03' + bytes([len(TITLE)]) + TITLE
last = 0
for t, o, m in ev:
    data += vlq(t - last) + m; last = t
data += vlq(0) + b'\xff\x2f\x00'
open(dst, 'wb').write(b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + (1).to_bytes(2, 'big')
                      + div.to_bytes(2, 'big') + b'MTrk' + len(data).to_bytes(4, 'big') + data)
