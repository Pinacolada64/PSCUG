# The Nestar Cluster/One protocol, as the PET sees it

The PET is a **Drone**. The file server is the **Queen**. The Queen polls each Drone in turn, and a Drone only talks when it is polled.

Where each fact comes from:

* **ROM**: read from [nestar-pet-rom.asm](./nestar-pet-rom.asm). The message exchange was also tested with real BASIC 2.0 ROMs in VICE.
* **Manual**: the [1979 user manual](https://github.com/LenShustek/NestarSystems/tree/master/Cluster_One/documentation).
* **Guess**: not proven. The Queen's own network code has not been found.

Numbers starting with `$` are hexadecimal.

## One conversation

1. The Queen selects a Drone and sends one byte. The Drone ignores its value.
2. The Queen sends any number of messages, then a single `0`.
3. The Drone sends any number of messages, then a single `0`.

If the Drone has nothing to say, step 3 is just the `0`. (ROM)

## One message

Every message has two halves. The receiver answers each half with one byte: `0` means it arrived correctly, and anything else means "send that half again".

| Half | Bytes, in order |
|---|---|
| Header | type, data length + 2, checksum high, checksum low |
| Data | the data, **last byte first**, checksum high, checksum low |

A message holds at most 63 bytes of data in everything the PET sends. Its receive buffer has room for 64. (ROM)

The checksum is a 16-bit CRC with polynomial `$800A`. It starts at 0 for each half, and the top bit is handled first. In Python:

```python
def crc(data):
    value = 0
    for byte in data + bytes([0, 0]):      # two zero bytes finish it
        for bit in range(7, -1, -1):
            top = value & 0x8000
            value = ((value << 1) | ((byte >> bit) & 1)) & 0xFFFF
            if top:
                value ^= 0x800A
    return value
```

For the data half, work it out over the bytes in the order they are sent, which is reversed.

## Message types

| Type | From | Meaning |
|---|---|---|
| 0 | both | No more messages. Sent alone, with no length or checksum. |
| 3 | PET | Hello. Sent at the start of every `@` command. |
| 4 | Queen | Store the data in memory at the address in `$84`-`$85`. That address moves forward, so the next type 4 carries on from there. |
| 5 | Queen | Store in zero page. The first byte is the address minus `$80` (keep the low 8 bits). The rest is the data. |
| 6 | Queen | Print the data. The PET sends extra `0` bytes while it is busy, then `$FF` when it has finished. |
| 7 | PET | Text of the command, without the `@`. |
| 8 | PET | Contents of memory, when the Queen asked for it. |

## The hello message

17 bytes. Each address is stored low byte first.

| Offset | Value on a PET | Meaning |
|---|---|---|
| 0 | `$92A0` | Continue here to RUN the program |
| 2 | `$C389` | Continue here to print READY |
| 4 | `$CE03` | Continue here for ?SYNTAX ERROR |
| 6 | `$937A` | Continue here to turn the network off |
| 8 | varies | Top of memory |
| 10 | `$002A` | Where BASIC keeps its end-of-program pointer |
| 12 | usually `$0400` | Start of the program, minus 1 |
| 14 | `$9394` | Continue here to carry on with the current program |
| 16 | `$B0` | File type of a PET BASIC program |

## How the Queen carries out a command

The PET waits until the Queen changes the "continue here" address in `$86`-`$87`. This must be the last thing the Queen does.

| To do this | The Queen sends |
|---|---|
| Print a line | type 6 |
| Load a program | type 5 to set `$84`-`$85`, then type 4 as often as needed, then type 5 to set the end-of-program pointer |
| Read the PET's memory | type 5 to set `$80`-`$81` to the start address and `$82`-`$83` to minus the length. The PET replies with type 8 messages in the same conversation. |
| Finish | type 5 to set `$86`-`$87` to an address from the hello message |

`@OFF` only needs the "turn the network off" address. `@IEEE` must also repair BASIC's `CHRGET` routine, because the ROM keeps its variables (even `$86`-`$87`) on top of it. [queen.py](./server/queen.py) does that by sending the PET a tiny machine code program. How the original Queen did it is not known.

These steps were enough for all eight `@` commands in VICE. The exact messages and wording the original Queen used are a **guess**.

## Command text

The text ends with `$00` (end of line) or `:`, and that byte is included. Text longer than 63 bytes is split over several type 7 messages.

BASIC has already shortened its own keywords, so some commands do not arrive as words:

| Typed | Arrives as |
|---|---|
| `@DIR` | `DIR`, `$00` |
| `@LOAD"HELLO"` | `$93`, `"HELLO"`, `$00` |
| `@SAVE"COPY",2` | `$94`, `"COPY",2`, `$00` |
| `@RUN"HELLO"` | `$8A`, `"HELLO"`, `$00` |

`@LOSE`, `@OFF`, `@IEEE` and `@REPLACE` contain no BASIC keywords, so they arrive as plain text. What each command should do is in section IV of the manual.

## Timing

During a conversation the PET counts its 60-per-second interrupts. If a half-message does not finish within 4 of them (about 1/15 second), it gives up and waits to be polled again. (ROM) The manual says the Queen waits about 1/3 second and tries up to 3 more times.

## The wires

Only needed for real hardware. The PET uses its IEEE-488 port, but not the IEEE-488 protocol.

* 8 data lines, a clock from the Queen, and an acknowledge from the PET.
* **Queen to PET:** the Queen puts out a byte and clocks once. The PET reads it and acknowledges.
* **PET to Queen:** the PET puts out a byte. The Queen clocks, waits for the acknowledge, and reads the byte. It clocks again, and the PET lets go of the data lines and acknowledges.
* **Choosing a PET:** the patent describes 8 select lines in groups of 3 and 5, so that 15 stations each get their own pair. The PET answers when two input bits are both low. That those are the two select lines is a **guess**.

## Connecting Python to VICE

VICE has a "binary monitor", which lets another program pause the emulated PET and change it over a network socket. Start it like this:

```
xpet -model 3032 -rom9 "pet 9000-9fff.rom" -binarymonitor
```

[vice.py](./server/vice.py) does this. It does not imitate the wires. Instead, it pauses the PET at three routines in the unmodified ROM:

| Pause at | Python does | Then continue at |
|---|---|---|
| `$948A` check_selected | decides to poll this PET | `$9491` |
| `$94B5` receive_byte | puts the byte to send in A | `$94C3` |
| `$94CF` send_byte | reads the PET's byte from A | `$94FB` |

The PET's clock stops while it is paused, so Python cannot be too slow and cause a timeout.

Do not change the processor flags from the monitor. In VICE 3.7.1, turning interrupts back on that way made the ROM return to the wrong address. The "continue at" addresses above avoid that by letting the ROM do it.

A real PET would need different code to move the bytes, plus an interface between the computer and the PET. Everything above the byte level would stay the same.
