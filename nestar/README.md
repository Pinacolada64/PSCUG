This directory contains the option ROM for the Nestar Systems Cluster/One networking hardware.

The option ROM lives in the $9000 block of ROM. Initialize it by typing `sys 37376` ($9200).

![A PET screen showing SYS37376 and the message NESTAR SYSTEMS CLUSTER/ONE (TM)](./vice-screen-20261230-sign-on.png)

*The Cluster/One startup message on a PET with BASIC 2.0, in the VICE emulator.*

Clients are called "drones," while the server is called the "Queen."

More information here: https://archive.org/details/nestar-systems


## Python server

The [server](./server) folder has a file server written in Python. It lets a PET with this ROM, running in the VICE emulator, load and save programs in a folder on your computer.

![A PET screen showing the @DIR and @RUN"HELLO" commands, the program's output and its listing](./vice-screen-2026123014405165.png)

*A program loaded from the Python server with `@RUN"HELLO"`, then listed.*

![A PET screen showing a short program being typed in, run and saved with @SAVE"SAVE FROM PET", then listed by @DIR](./vice-screen-2026123015092468.png)

*A program typed on the PET and saved to the server with `@SAVE"SAVE FROM PET"`. `@DIR` then shows it next to `HELLO`.*

[USAGE.md](./USAGE.md) explains the `@` commands you can type on the PET.

[PROTOCOL.md](./PROTOCOL.md) describes how the PET and the server talk to each other.

## Disassembly

[nestar-pet-rom.asm](./nestar-pet-rom.asm) is a commented disassembly of the ROM. To build it and check that the result is identical to the original, install [64tass](https://tass64.sourceforge.net/) and type `make` in this directory.

The ROM is written for BASIC 2.0 (the "upgrade" ROMs). It jumps to addresses inside BASIC 2.0, so its `@` commands cannot work on a PET with BASIC 4.0.

Other sources:

* [LenShustek/NestarSystems](https://github.com/LenShustek/NestarSystems) has the 1979 Cluster/One user manual, listings of the Queen's file system, and the source of the BASIC Programmer's Toolkit, which names many BASIC 2.0 ROM addresses.
* [US patent 4,253,087](https://patents.google.com/patent/US4253087A/en) describes how each drone gets its own address.
