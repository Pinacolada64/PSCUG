# MIDI keyboard display and SID player (C64)

`midi.prg` shows two on-screen keyboards that light up from MIDI input and
plays the notes on one or two SID chips (3 or 6 voices), with instruments,
velocity, drums on channel 10 and a MIDI monitor.

## Building and running

| Command | What it does |
|---|---|
| `make` | Builds `midi.prg` with C64List 4.06, makes VICE labels, and runs `check-branches.py` |
| `make vice` | Runs it in VICE 3.10 with a MIDI cartridge and a second SID at `$D420` (`make vice SID2_ADDR=` for mono) |
| `make demo` | Records a demo video (`midi-demo-*.mp4`): plays a song and shows the keyboards, monitor, instruments and labels (`make demo SONG=jesu-joy-6voice.mid` for another song) |
| `./play.sh` | Plays the prebuilt `midi.prg` from an on-screen piano: starts VICE with two SIDs, opens VMPK and connects them (needs `vmpk` and a MIDI-enabled `x64sc`; `VICE=/path/to/x64sc ./play.sh` for another one). The second SID is at `$DF00`, which `midi.prg` detects more reliably than `$D420` |
| `./play.sh jesu-joy-6voice.mid` | The same, then plays the song into VICE (several songs play in turn) |
| `aplaymidi -p VICE song.mid` | Plays a song into a VICE that is already running |

Keys: **F1** MIDI interface, **1–8** instrument, **CTRL-K** upper keyboard,
**CTRL-I** MIDI monitor, **CTRL-L** note labels, **RUN/STOP** exit.

### Running VICE by hand

This is what `play.sh` runs:

```bash
x64sc +saveres -midi -miditype 2 -sidextra 1 -sid2address 0xdf00 -soundoutput 2 -autostartprgmode 1 -autostart midi.prg
```

| Option | What it does | Needed? |
|---|---|---|
| `-midi` | Turns on the MIDI cartridge | Yes |
| `-miditype 2` | Datel interface, which `midi.prg` expects at startup (**F1** switches) | Yes |
| `-sidextra 1` | Adds a second SID | For 6 voices; 3 without it |
| `-sid2address 0xdf00` | Second SID at `$DF00`, where `midi.prg` looks first | With the second SID |
| `-soundoutput 2` | Forces stereo output | Optional |
| `-autostartprgmode 1` | Loads the program straight into memory | If your VICE settings have no drive 8 |
| `-autostart midi.prg` | Loads and runs the program | Or load it yourself |
| `+saveres` | Doesn't save these settings when VICE exits | Optional |

VICE must be built with MIDI support (`./configure --enable-midi`). If this
prints nothing, yours isn't:

```bash
x64sc -help | grep miditype
```

Then send VICE some notes: play a song with `aplaymidi -p VICE song.mid`, or
open VMPK, go to Edit > MIDI Connections, set the MIDI OUT driver to ALSA and
pick VICE.

## Files

| File | Purpose |
|---|---|
| `midi.bas` | Program source (C64List format: BASIC stub + assembly) |
| `check-branches.py` | Fails the build on out-of-range 6502 branches, which C64List assembles silently |
| `midiscan.py` | Prints a MIDI file's tracks, channels, programs, note ranges and polyphony |
| `reduce6.py` | Reduces a multi-part MIDI file to 6 simultaneous notes for the player |
| `fill6.py` | The opposite: fills 2–5 part files out to 6 voices by doubling parts, and sets tempo and balance |
| `fix-vice-avi.sh` | Repairs the sound in VICE 3.10 ZMBV/AVI recordings |
| `demo.sh` | The demo recorder behind `make demo` (needs ffmpeg, xdotool, aplaymidi, pactl; keep the VICE window visible) |
| `play.sh` | Launcher for VICE + VMPK (above) |
| `*.mid` | Test songs (below) |
| `midi.prg` | Prebuilt program, for running without C64List: `LOAD"MIDI",8` then `RUN` |

## Songs

**`two-chips-in-c.mid`** — original six-voice test piece written for this
project.

**`jesu-joy.mid`** — *Jesu, Joy of Man's Desiring* by Johann Sebastian Bach
(cantata BWV 147, 1723; public domain). Short arrangement written for this
project from memory.

**`jesu-joy-6voice.mid`** — *Jesu, Joy of Man's Desiring* by J. S. Bach
(BWV 147, public domain), reduced to 6 voices from the MIDI file
`Jesu-Joy-Of-Man-Desiring-1.mid` downloaded from BitMidi:
<https://bitmidi.com/jesu-joy-of-man-desiring-1-mid>.
BitMidi does not credit an arranger or sequencer for that file and states no
licence for it.

```
python3 reduce6.py Jesu-Joy-Of-Man-Desiring-1.mid jesu-joy-6voice.mid \
    "4:0:73,2:1:68,3:2:48,5:3:19,1:4:48" \
    "Jesu, Joy of Man's Desiring (Bach) - 6 voices for midi.prg"
```

**Hymns**, made from MIDI files of the [Mutopia Project](https://www.mutopiaproject.org/),
which lists each of them as public domain:

| File | Music | Mutopia source |
|---|---|---|
| `sheep-may-safely-graze-6voice.mid` | *Sheep May Safely Graze*, J. S. Bach (BWV 208) | [Sheep.mid](https://www.mutopiaproject.org/ftp/BachJS/BWV208/Sheep/Sheep.mid) |
| `o-holy-night-6voice.mid` | *O Holy Night* (*Minuit, chrétiens*), Adolphe Adam | [minuit_chretiens.mid](https://www.mutopiaproject.org/ftp/AdamA/minuit_chretiens/minuit_chretiens.mid) |
| `holy-holy-holy-6voice.mid` | *Holy, Holy, Holy* (Nicaea), J. B. Dykes | [nicaea.mid](https://www.mutopiaproject.org/ftp/DykesJB/nicaea/nicaea.mid) |
| `silent-night-6voice.mid` | *Silent Night*, F. X. Gruber | [stille_nacht.mid](https://www.mutopiaproject.org/ftp/GruberFX/stille_nacht/stille_nacht.mid) |
| `abide-with-me-6voice.mid` | *Abide With Me* (Eventide), W. H. Monk | [eventide.mid](https://www.mutopiaproject.org/ftp/MonkWH/eventide/eventide.mid) |
| `amazing-grace-6voice.mid` | *Amazing Grace* (New Britain), anonymous | [new_britain.mid](https://www.mutopiaproject.org/ftp/Anonymous/new_britain/new_britain.mid) |

The four-part hymns have the melody doubled an octave up and the bass an octave
down; no harmony is added. Tempos and instruments were chosen for this project.

```
python3 fill6.py nicaea.mid holy-holy-holy-6voice.mid \
    "2t:19:105,2b:48:75,3t:48:75,3b:19:95,2t:73:70:12,3b:19:75:-12" \
    "Holy, Holy, Holy (Dykes) - 6 voices for midi.prg" 88
python3 fill6.py stille_nacht.mid silent-night-6voice.mid \
    "2t:73:105,2b:48:75,3t:48:75,3b:19:95,2t:73:70:12,3b:19:75:-12" \
    "Silent Night (Gruber) - 6 voices for midi.prg" 54
python3 fill6.py eventide.mid abide-with-me-6voice.mid \
    "2t:68:105,2b:48:75,3t:48:75,3b:19:95,2t:73:70:12,3b:19:75:-12" \
    "Abide With Me (Monk) - 6 voices for midi.prg" 66
python3 fill6.py new_britain.mid amazing-grace-6voice.mid \
    "2t:73:105,2b:48:75,3t:48:75,3b:19:95,2t:48:70:12,3b:19:75:-12" \
    "Amazing Grace (New Britain) - 6 voices for midi.prg" 72
python3 fill6.py Sheep.mid sheep-may-safely-graze-6voice.mid \
    "1:73:90,2:73:85,3:68:110,4:19:95,3:48:75:-12,4:48:65:12" \
    "Sheep May Safely Graze (Bach) - 6 voices for midi.prg" 60
python3 reduce6.py minuit_chretiens.mid minuit6.mid "2:0:0,4:1:0,3:2:0"
python3 fill6.py minuit6.mid o-holy-night-6voice.mid "2:73:115,4:0:85,3:48:80" \
    "O Holy Night (Adam) - 6 voices for midi.prg" 60
```

The `fill6.py` spec is a list of `source:program:velocity[:octave]`, described
at the top of the script; ` / ` separates verses.

**`christmas-bells-6voice.mid`** — *I Heard the Bells on Christmas Day*, words
by Henry W. Longfellow (1864), tune "Waltham" by John Baptiste Calkin (1872).
Made from the MIDI file at
[Timeless Truths](https://library.timelesstruths.org/music/I_Heard_the_Bells_on_Christmas_Day/),
which marks words and music as public domain. The tune is played three times,
as three verses with different instruments:

```
python3 fill6.py I_Heard_the_Bells_on_Christmas_Day.mid christmas-bells-6voice.mid \
    "1t:14:100,1b:48:65,4t:48:65,4b:19:80,1t:14:60:12,4b:48:60:-12 / 1t:73:110,1b:48:75,4t:48:75,4b:19:95,1t:14:65:12,4b:19:70:-12 / 1t:56:115,1b:19:90,4t:19:90,4b:19:105,1t:73:85:12,4b:19:90:-12" \
    "I Heard the Bells on Christmas Day (Calkin) - 6 voices for midi.prg"
```

**`russian-lullaby-6voice.mid`** — *Russian Lullaby* by Irving Berlin (1927),
transcribed for this project from the original sheet music (ukulele
arrangement by May Singhi Breen), scanned by
[Arizona State University](https://prism.lib.asu.edu/items/109021). It is in the
public domain in the United States, but still under copyright in many other
countries, including Canada and the EU. The notes are written out bar by bar in
`russian-lullaby.py`, which makes the file:

```
python3 russian-lullaby.py russian-lullaby-6voice.mid
```

**`penny-lane-6voice.mid`** (not included in this repository) — *Penny Lane*
by John Lennon and Paul McCartney (The Beatles, 1967). The song is under
copyright, so the reduction is not distributed here; recreate it for personal
use with the command below. Reduced to 6 voices plus drums from the MIDI file
`14_Magical_Mystery_Tour__Penny_Lane.mid` (download source not recorded; its
sequencer is not credited in the file).

```
python3 reduce6.py 14_Magical_Mystery_Tour__Penny_Lane.mid penny-lane-6voice.mid \
    "1:0:16,9:1:56,7:2:33,10:3:0,4:4:73,5:5:61,2:6:52,3:7:52,6:8:1" \
    "Penny Lane - 6 voices + drums for midi.prg"
```

The `reduce6.py` spec is a list of `channel:priority:program`: channels not
listed (doubled parts) are dropped, priority 0 is kept first when more than
6 notes would sound, and the program picks the player's instrument
(General MIDI program number; families of 8 map to the 8 SID patches).

## Acknowledgements

The sources the program relies on (C64List, VICE, the KERNAL, SID and ACIA
documentation, the MIDI specifications and C64 programming techniques) are
credited in the comment block at the top of the assembly in `midi.bas`.

Thanks also to [STATION64](https://ultradaw.com/station64/) by DJ Indikator,
a C64 MIDI synth whose manual pointed the way on MIDI interfaces and the SID
hard restart.
