This directory contains the option ROM for the Nestar Systems Cluster/One networking hardware.

The option ROM lives in the $9000 block of ROM. Initialize it by typing `sys 37376` ($9200).

![Screenshot of Cluster/One startup message](./vice-screen-2025040621324544.png)

Clients are called "drones," while the server is called the "Queen."

More information here: https://archive.org/details/nestar-systems


## Python server

The [server](./server) folder has a file server written in Python. It lets a PET with this ROM, running in the VICE emulator, load and save programs in a folder on your computer.

[PROTOCOL.md](./PROTOCOL.md) describes how the PET and the server talk to each other.

## Disassembly

[nestar-pet-rom.asm](./nestar-pet-rom.asm) is a commented disassembly of the ROM. To build it and check that the result is identical to the original, install [64tass](https://tass64.sourceforge.net/) and type `make` in this directory.

The ROM is written for BASIC 2.0 (the "upgrade" ROMs). It jumps to addresses inside BASIC 2.0, so its `@` commands cannot work on a PET with BASIC 4.0, such as the one in the screenshot above.

Other sources:

* [LenShustek/NestarSystems](https://github.com/LenShustek/NestarSystems) has the 1979 Cluster/One user manual, listings of the Queen's file system, and the source of the BASIC Programmer's Toolkit, which names many BASIC 2.0 ROM addresses.
* [US patent 4,253,087](https://patents.google.com/patent/US4253087A/en) describes how each drone gets its own address.
