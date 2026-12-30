#!/usr/bin/env python3
"""A Cluster/One file server ("Queen") for a PET with the Nestar ROM.

    python3 queen.py FOLDER [FOLDER2]

FOLDER holds .prg files and appears on the PET as disk 1. FOLDER2, if you
give one, is disk 2. See README.md for how to start VICE.
"""

import argparse
import fnmatch
import re

import protocol
from storage import FolderStorage, is_valid_name
from vice import ViceClosed, connect

BLOCK_SIZE = 256             # @DIR shows sizes in blocks of 256 bytes

# BASIC turns its own keywords into one-byte tokens before we see them.
TOKENS = {0x93: "LOAD", 0x94: "SAVE", 0x8A: "RUN"}

# @IEEE removes the Nestar ROM's hook from CHRGET, BASIC's routine to fetch the
# next character. The ROM also keeps its own variables on top of that routine,
# including the address where the PET should continue. So we cannot repair it
# from here. Instead we give the PET this small program to do it.
CHRGET_REPAIR_ADDRESS = 0x0360       # in the second cassette buffer
CHRGET_REPAIR = bytes([
    0xA2, 0x0E,                      #       ldx #14
    0xBD, 0x6D, 0x03,                # loop  lda original,x
    0x95, 0x79,                      #       sta $79,x
    0xCA,                            #       dex
    0x10, 0xF8,                      #       bpl loop
    0x4C])                           #       jmp (address added in do_ieee)
CHRGET_ORIGINAL = bytes([            # original, at $036D
    0xC9, 0x3A, 0xB0, 0x0A, 0xC9, 0x20, 0xF0, 0xEF,
    0x38, 0xE9, 0x30, 0x38, 0xE9, 0xD0, 0x60])


class CommandError(Exception):
    """Something to tell the person at the PET, such as NOT FOUND."""


class SyntaxProblem(Exception):
    """The PET should show ?SYNTAX ERROR."""


class Hello:
    """What the PET told us about itself at the start of a command."""

    def __init__(self, data):
        def address(offset):
            return int.from_bytes(data[offset:offset + 2], "little")

        self.run = address(0)               # continue here to RUN
        self.ready = address(2)             # ...to print READY
        self.syntax_error = address(4)      # ...to print ?SYNTAX ERROR
        self.network_off = address(6)       # ...to turn the network off
        self.memory_top = address(8)
        self.end_pointer = address(10)      # holds the end of the program
        self.program_start = address(12) + 1
        self.carry_on = address(14)         # ...to continue the program


def parse_command(data):
    """Split command text into (command, name, disk).

    For example, b'\\x93"HELLO",2\\0' becomes ("LOAD", "HELLO", 2).
    The name is None if there isn't one. The disk is 1 if not given.
    """
    text = "".join(TOKENS.get(byte, chr(byte)) for byte in data[:-1])
    match = re.fullmatch(
        r' *([A-Z]+) *(?:"([^"]*)(?:"|$))? *(?:, *([0-9]+))? *', text)
    if not match:
        raise SyntaxProblem(text)
    command, name, disk = match.groups()
    return command, name, int(disk or 1)


def relink(program, start):
    """Fix a BASIC program that was saved from a different address.

    Each BASIC line starts with the address of the next line, so those
    addresses must change when the program moves.
    """
    program = bytearray(program)
    position = 0
    while program[position:position + 2] not in (b"", b"\0", b"\0\0"):
        end_of_line = program.find(0, position + 4)
        if end_of_line < 0:
            break
        next_line = end_of_line + 1
        program[position:position + 2] = protocol.word(start + next_line)
        position = next_line
    return bytes(program)


class Queen:
    def __init__(self, link, disks):
        self.link = link
        self.disks = disks                  # {1: storage, 2: storage}
        self.commands = {
            "DIR": self.do_dir,
            "LOAD": self.do_load,
            "RUN": self.do_run,
            "SAVE": self.do_save,
            "REPLACE": self.do_replace,
            "LOSE": self.do_lose,
            "OFF": self.do_off,
            "IEEE": self.do_ieee,
        }

    # ---- Waiting for commands and answering them ---------------------

    def wait_for_command(self):
        """Poll the PET until it has sent a whole command."""
        hello = None
        text = b""
        while True:
            for message_type, data in protocol.talk(self.link):
                if message_type == protocol.HELLO:
                    hello = Hello(data)
                    text = b""              # a new command has started
                elif message_type == protocol.COMMAND:
                    text += data
            if hello and text.endswith((b"\0", b":")):
                return hello, text

    def answer_command(self):
        """Wait for one command, carry it out and answer it."""
        hello, text = self.wait_for_command()
        try:
            command, name, disk = parse_command(text)
            if command not in self.commands:
                raise SyntaxProblem(command)
            print(f"@{command} {name or ''} (disk {disk})")
            answer = self.commands[command](hello, name, disk)
        except SyntaxProblem:
            print("  syntax error")
            answer = protocol.resume_at(hello.syntax_error)
        except CommandError as error:
            print(f"  {error}")
            answer = (protocol.print_text(f"\n{error}\n")
                      + protocol.resume_at(hello.ready))
        except OSError as error:            # a problem with a file here
            print(f"  {error}")
            answer = (protocol.print_text("\nDISK ERROR\n")
                      + protocol.resume_at(hello.ready))
        protocol.talk(self.link, answer)

    def serve_forever(self):
        while True:
            try:
                self.answer_command()
            except protocol.ProtocolError as error:
                print(f"Conversation failed: {error}")

    # ---- Finding programs --------------------------------------------

    def get_disk(self, disk):
        if disk not in (1, 2):
            raise SyntaxProblem(f"disk {disk}")
        if disk not in self.disks:
            raise CommandError("DISK NOT READY")
        return self.disks[disk]

    def find(self, storage, pattern):
        """Return the (name, size) pairs that match a name.

        "?" stands for any one character, and "*" for the rest of a name.
        """
        pattern = pattern.replace("[", "[[]")   # "[" is special in fnmatch
        return [(name, size) for name, size in storage.list_programs()
                if fnmatch.fnmatchcase(name, pattern)]

    def find_first(self, storage, pattern):
        matches = self.find(storage, pattern)
        if not matches:
            raise CommandError("NOT FOUND")
        return matches[0][0]

    # ---- The commands ------------------------------------------------
    # Each one returns the messages that answer the PET.

    def do_dir(self, hello, name, disk):
        storage = self.get_disk(disk)
        lines = [f"DISK {disk}"]
        for program, size in self.find(storage, name or "*"):
            blocks = (size + BLOCK_SIZE - 1) // BLOCK_SIZE
            lines.append(f"{program:<16} {blocks:>5}")
        return (protocol.print_text("\n" + "\n".join(lines) + "\n")
                + protocol.resume_at(hello.carry_on))

    def load(self, hello, name, disk):
        """Messages that put a program into the PET's memory."""
        storage = self.get_disk(disk)
        program_name = self.find_first(storage, name)
        contents = storage.read(program_name)
        load_address = int.from_bytes(contents[:2], "little")
        program = contents[2:]

        end = hello.program_start + len(program)
        if end > hello.memory_top:
            raise CommandError("PROGRAM TOO LARGE")
        if load_address != hello.program_start:
            program = relink(program, hello.program_start)

        # BASIC keeps three pointers in a row: the end of the program, of
        # its variables, and of its arrays. With no variables yet, all three
        # are the same.
        return (protocol.store_memory(hello.program_start, program)
                + protocol.store_zero_page(hello.end_pointer,
                                           protocol.word(end) * 3)
                + protocol.print_text(f"\nLOADED {program_name}\n"))

    def do_load(self, hello, name, disk):
        if not name:
            raise SyntaxProblem("LOAD needs a name")
        return self.load(hello, name, disk) + protocol.resume_at(hello.ready)

    def do_run(self, hello, name, disk):
        # @RUN without a name runs the first program on the disk.
        return (self.load(hello, name or "*", disk)
                + protocol.resume_at(hello.run))

    def read_pet_memory(self, address, length):
        messages = protocol.talk(self.link,
                                 protocol.ask_for_memory(address, length))
        data = b"".join(data for message_type, data in messages
                        if message_type == protocol.UPLOAD)
        if len(data) != length:
            raise protocol.ProtocolError("the PET sent the wrong amount "
                                         "of data")
        return data

    def save(self, hello, name, disk, replace):
        storage = self.get_disk(disk)
        if not name:
            raise SyntaxProblem("a name is needed")
        if not is_valid_name(name):
            raise CommandError("INVALID FILE NAME")
        exists = name in dict(storage.list_programs())
        if exists and not replace:
            raise CommandError("ALREADY THERE")

        start = hello.program_start
        end = int.from_bytes(self.read_pet_memory(hello.end_pointer, 2),
                             "little")
        program = self.read_pet_memory(start, end - start)
        storage.write(name, protocol.word(start) + program)
        return (protocol.print_text(f"\nSAVED {name}\n")
                + protocol.resume_at(hello.carry_on))

    def do_save(self, hello, name, disk):
        return self.save(hello, name, disk, replace=False)

    def do_replace(self, hello, name, disk):
        return self.save(hello, name, disk, replace=True)

    def do_lose(self, hello, name, disk):
        """Delete a program. This deletes the file on this computer!"""
        if not name:
            raise SyntaxProblem("LOSE needs a name")
        storage = self.get_disk(disk)
        program_name = self.find_first(storage, name)
        storage.delete(program_name)
        return (protocol.print_text(f"\nERASED {program_name}\n")
                + protocol.resume_at(hello.carry_on))

    def do_off(self, hello, name, disk):
        return protocol.resume_at(hello.network_off)

    def do_ieee(self, hello, name, disk):
        program = (CHRGET_REPAIR + protocol.word(hello.network_off)
                   + CHRGET_ORIGINAL)
        return (protocol.store_memory(CHRGET_REPAIR_ADDRESS, program)
                + protocol.resume_at(CHRGET_REPAIR_ADDRESS))


def main():
    parser = argparse.ArgumentParser(
        description="Cluster/One file server for a PET running in VICE.")
    parser.add_argument("folder", help="folder of .prg files (disk 1)")
    parser.add_argument("folder2", nargs="?", help="second folder (disk 2)")
    parser.add_argument("--port", type=int, default=6502,
                        help="VICE's binary monitor port (default 6502)")
    options = parser.parse_args()

    try:
        disks = {1: FolderStorage(options.folder)}
        if options.folder2:
            disks[2] = FolderStorage(options.folder2)
    except NotADirectoryError as error:
        parser.error(str(error))

    link = None
    try:
        link = connect(port=options.port)
        print("Connected to VICE. On the PET, type SYS37376 and then @DIR.")
        print("Press Ctrl+C here to stop.")
        Queen(link, disks).serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    except ViceClosed as error:
        print(error)
    finally:
        if link:
            link.close()


if __name__ == "__main__":
    main()
