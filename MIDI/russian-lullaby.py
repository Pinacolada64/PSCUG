"""Russian Lullaby (Irving Berlin, 1927) for midi.prg, 6 voices.

usage: russian-lullaby.py <out.mid>

Transcribed by hand from the original sheet music (Irving Berlin, Inc., 1927),
scan at Arizona State University: https://prism.lib.asu.edu/items/109021
Public domain in the United States, but not everywhere: Berlin died in 1989,
so countries with "life + 70 years" copyright protect the song until 2059.

Each bar (3/4) is written as   melody | right hand | inner line | bass
as "notes:length" in quarter notes: "A3+F3:1" is a chord, "-" a rest, "~A4" a
note tied to the one before it.  An empty part is silent.  In the piano
part, notes that only repeat the melody are left out.
"""
import sys

TITLE = b'Russian Lullaby (Irving Berlin, 1927) - 6 voices for midi.prg'
BPM = 96                    # "Valse moderato"
DIV = 96                    # ticks per quarter note
MAXV = 6
# part: (GM program, velocity)
PARTS = [(73, 110),         # melody: flute
         (24, 80),          # right-hand chords: guitar
         (48, 85),          # inner line / left-hand countermelody: strings
         (32, 100),         # bass
         (48, 65)]          # 2nd chorus: melody doubled an octave up, strings

INTRO = '''
D4:2.5 E4:.5            | -:1 A3+F3:1 A3+F3:1                 |                      | D3:3
F4:2.5 G4:.5            | -:1 C#4+A3:1 C#4+A3:1               |                      | C#3:3
A4:2.5 D5:.5            | -:1 F4+C4+A3:1 F4+C4+A3:1           |                      | C3:3
F5:2 D5:1               | F4:1 F4+D5+A4:1 D4:1                | -:1 A3:2             | B2+B1:1 F3:2
A4:3                    | -:1 D4+A3:1 D4+A3:1                 |                      | Bb2+Bb1:3
G#4:3                   | -:1 D4+G#3:1 D4+G#3:1               |                      | Bb2:3
A4:3                    | -:1 G4+C#4:1 F#4+C#4:1              | -:1 B3:1 A3:1        | A2:3
~A4:3                   | E4+C#4:1 D4+B3:1 E4+C#4:1           | G3:3                 | A2:3
'''
VERSE = '''
-:1 D5:1 D5:1           | -:1 A4+D4:1 G#4+D4:1                | F#3:1 F#3:1 F3:1     | D2:.25 A2:.75 F#2:1 F2:1
C#5:.5 D5:.5 E5:1 C#5:1 | A4+G4:.5 B4+G4:.5 C#5+G4:1 G4+C#4:1 | E3:1 A2:2            | E2:1 A1:2
A4:3                    | -:1 F#4+D4+A3:1 F#4+D4+A3:1         |                      | D2:1 A2:2
~A4:3                   | F#4+A3:1 F4+A3:1 E4+A3:1            |                      | D3:1 C#3:1 C3:1
~A4:1 A4:1 A4:1         | D#4+A3:1 D#4+C4:1 D#4+C4:1          |                      | B2:3
G4:.5 A4:.5 B4:1 G4:1   | D#4+B3:.5 D#4+C4:.5 G4+D#4:1 D#4+B3:1 | B2:2 B2:1          | B1:3
E4:3                    | -:1 B3+G3:1 B3+G3:1                 | -:1 E3:1 D#3:1       | E2:3
~E4:3                   | -:1 B3+G3:1 B3+G3:1                 | D3:1 C#3:1 B2:1      | E2:3
-:1 G4:1 G4:1           | -:1 E4+D4+G3:1 E4+D4+G3:1           |                      | Bb2:3
G4:1.5 F#4:.5 E4:1      | C#4+B3:1.5 C#4+A3:.5 C#4+A3:.5 G3:.5 |                     | A2:2 A1:1
~E4:1 A4:1 A4:1         | C4+F#3:1 F#4+E4+C4:1 F#4+D4+C4:1    |                      | D2:3
A4:1.5 G4:.5 F#4:1      | D#4+C4:1.5 D#4+B3:.5 D#4+B3:.5 A3:.5 |                     | B2:2 B1:1
~F#4:1 D5:1 D5:1        | D4+G#3:1 G#4+F#4+D4:1 G#4+F#4+D4:1  |                      | E2:1 E3:2
C#5:.5 D5:.5 E5:1 C#5:1 | G#4+E4:.5 G#4+F#4:.5 C#5+G#4:1 G#4+E4:1 |                  | E2:1 E3:2
B4:1 A4:2               | G4+D4:1 G4+C#4:2                    |                      | A2:1 E3:1 A3:1
F4:1 E4:2               | D4+G#3:1 C#4+G3:2                   |                      | Bb2:1 A2:1 A1:1
'''
CHORUS = '''
D4:2.5 E4:.5            | -:1 A3+F3:1 A3+F3:1                 | D3:3                 | D2:1 -:2
F4:2.5 G4:.5            | -:1 C#4+A3:1 C#4+A3:1               |                      | C#3:3
A4:2.5 F4:.5            | -:1 C4+A3:1 C4+A3:1                 |                      | C3:3
A4:2.5 G4:.5            | -:1 F4+D4+A3:1 D4+Bb3:1             |                      | B2:2 Bb2:1
F4:2.5 A4:.5            | -:1 D4+A3:1 D4+A3:1                 |                      | A2:3
E4:2.5 A4:.5            | -:1 D4+G#3:1 C#4+G3:1               |                      | B2:1 Bb2:1 A2:1
D4:3                    | -:1 A3+F3:1 A3+F3:1                 |                      | D2:1 A2:2
~D4:3                   | C4+F3:1 B3+F3:1 Bb3+E3:1            |                      | A2:1 Ab2:1 G2:1
F4:2.5 G4:.5            | -:1 C4+A3:1 C4+A3:1                 | F3:3                 | F2:1 -:2
A4:2.5 Bb4:.5           | -:1 C4+A3:1 C4+A3:1                 |                      | E3:3
C5:2.5 A4:.5            | -:1 A4+F4+C4:1 A4+F4+C4:1           |                      | Eb3:3
C5:2.5 Bb4:.5           | -:1 F4+C4:1 F4+Eb4:1                |                      | D3:2 Db3:1
A4:2.5 C5:.5            | -:1 F4+C4:1 F4+C4:1                 |                      | C3:3
G#4:2.5 C5:.5           | -:1 E4+Bb3:1 E4+Bb3:1               |                      | C2:1 C3:2
A4:3                    | -:1 F4+A3:1 F4+A3:1                 | -:1 C3:1 D3:1        | F2:3
~A4:3                   | -:1 F4+C4:1 F4+C4:1                 | E3:1 F3:1 G3:1       | F2:3
A4:2.5 B4:.5            | -:1 G4+C#4:1 G4+C#4:1               | A3:2.5 B3:.5         |
C#5:2.5 D5:.5           | -:1 A4+G4+E4:1 A4+G4+E4:1           | C#4:2.5 D4:.5        |
F5:3                    | -:1 D5+Bb4+G#4:1 D5+Bb4+G#4:1       | F4:3                 |
E5:3                    | -:1 C#5+A4+G4:1 C#5+A4+G4:1         | E4:3                 |
D5:3                    | -:1 A4+F4:1 A4+F4:1                 | D4:3                 |
C5:2.5 A4:.5            | -:1 F4+Eb4:1 F4+Eb4:1               | -:1 A3:2             | F2:1 F3:2
G4:3                    | -:1 D4+Bb3:1 D4+Bb3:1               | -:1 F3:2             | Bb2:3
F4:2 G4:1               | -:1 D4+Bb3:1 E4+D4:1                |                      | Bb2:3
A4:2.5 G#4:.5           | -:1 F4+D4:1 F4+D4:1                 |                      | A2:3
A4:2.5 Bb4:.5           | -:1 F4+D4:1 F4+D4:1                 |                      | A1:1 A2:2
G4:2.5 F#4:.5           | -:1 D4+Bb3:1 D4+Bb3:1               |                      | E2:3
G4:2 A4:.5 G4:.5        | -:1 E4+D4+G3:1 -:1                  |                      | Bb2:3
F4:2.5 A4:.5            | -:1 D4+Bb3:1 D4+A3:1                |                      | A2:3
E4:2.5 A4:.5            | -:1 C#4+Bb3+G3:1 C#4+A3+G3:1        |                      | A1:1 A2:2
'''
FIRST_ENDING = '''
D4:3                    | A3+F3:1 D5+A4+F4:1 C5+G4+E4:1       |                      | D2:1 A2:2
~D4:3                   | A4+E4+C4:1 G4+Bb3:1 E4+Bb3+G3:1     |                      | D2:3
'''
# The last two chords are rolled and have 8-9 notes; the octave doublings that
# don't fit in 6 voices are left out.  The last bar has a fermata: 6 beats.
SECOND_ENDING = '''
D5:3                    | -:1 A4+F4+D4:1 A5+F5:1              | D3:1 A3:1 F4:1       | D2:1 D3:1 D4+A3:1
~D5:6                   | D6+A5+F5:6                          | A4:6                 | D4:6
'''

STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def pitch(name):
    return STEP[name[0]] + name.count('#') - name[1:].count('b') + 12 * (int(name[-1]) + 1)

notes = []                  # [part, pitch, start, end]
def play(text, at, doubled=False):
    for n, line in enumerate(text.strip().split('\n'), 1):
        bar = len(line.split('|')[0].split()) and [p.split() for p in line.split('|')]
        assert len(bar) == 4, line
        size = sum(float(x.split(':')[1]) for x in bar[0])
        for part, items in enumerate(bar):
            t = at
            for item in items:
                names, length = item.split(':')
                end = t + float(length)
                for name in names.split('+'):
                    if name == '-':
                        continue
                    for p, up in [(part, 0)] + ([(4, 12)] if doubled and part == 0 else []):
                        num = pitch(name.lstrip('~')) + up
                        if name[0] == '~':
                            last = [x for x in notes if x[0] == p][-1]
                            assert last[1:] == [num, last[2], t], f'bad tie: {line}'
                            last[3] = end
                        else:
                            notes.append([p, num, t, end])
                t = end
            assert not items or t == at + size, f'part {part + 1} is {t - at} beats, not {size}: {line}'
        at += size
    return at

at = play(INTRO, 0)
at = play(VERSE, at)
at = play(CHORUS, at)
at = play(FIRST_ENDING, at)
at = play(CHORUS, at, doubled=True)
at = play(SECOND_ENDING, at)

ev = [(0, 0, bytes([0xff, 0x51, 3]) + round(60e6 / BPM).to_bytes(3, 'big'))]
ev += [(0, 0, bytes([0xc0 | c, prog])) for c, (prog, vel) in enumerate(PARTS)]
for part, num, start, end in notes:
    # chords a little short, so repeated ones are struck again cleanly
    gap = 8 if part == 1 and end - start <= 1 else 0
    ev += [(round(start * DIV), 2, bytes([0x90 | part, num, PARTS[part][1]])),
           (round(end * DIV) - gap, 1, bytes([0x80 | part, num, 0]))]
ev.sort(key=lambda e: e[:2])

held = {}
peak = 0
for t, order, m in ev:
    if order == 2:
        assert (m[0] & 15, m[1]) not in held, f'note {m[1]} struck twice at beat {t / DIV}'
        held[m[0] & 15, m[1]] = 1
        peak = max(peak, len(held))
        assert len(held) <= MAXV, f'{len(held)} voices at beat {t / DIV}'
    elif order == 1:
        del held[m[0] & 15, m[1]]
print(f'{at / 3:.0f} bars, {len(notes)} notes, {at * 60 / BPM:.0f} s, max simultaneous: {peak}')

def vlq(x):
    b = [x & 0x7f]; x >>= 7
    while x: b.insert(0, (x & 0x7f) | 0x80); x >>= 7
    return bytes(b)
data = b'\0\xff\x03' + bytes([len(TITLE)]) + TITLE
last = 0
for t, order, m in ev:
    data += vlq(t - last) + m; last = t
data += b'\0\xff\x2f\0'
open(sys.argv[1], 'wb').write(b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + (1).to_bytes(2, 'big')
                              + DIV.to_bytes(2, 'big') + b'MTrk' + len(data).to_bytes(4, 'big') + data)
