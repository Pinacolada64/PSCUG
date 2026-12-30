"""Connects to a PET running in the VICE emulator.

VICE's "binary monitor" lets us pause the PET and change its registers. We
pause it at three places in the Nestar ROM and pass bytes through the A
register, instead of imitating the wires of the network.

VICE's manual describes the binary monitor:
https://vice-emu.sourceforge.io/vice_13.html
"""

import socket
import struct
import time

from protocol import ProtocolError

# Places in the ROM (see ../nestar-pet-rom.asm)
CHECK_SELECTED = 0x948A      # the PET asks: "does the Queen want me?"
START_TALKING = 0x9491       # ...and this is where it goes for "yes"
RECEIVE_BYTE = 0x94B5
RECEIVE_BYTE_END = 0x94C3    # the end of receive_byte, with the byte in A
SEND_BYTE = 0x94CF
SEND_BYTE_END = 0x94FB       # the end of send_byte

# Binary monitor commands and replies
CHECKPOINT_DELETE = 0x13
CHECKPOINT_SET = 0x12
REGISTERS_GET = 0x31
REGISTERS_SET = 0x32
STOPPED = 0x62
REGISTER_NAMES = 0x83
RESUME = 0xAA


class ViceClosed(Exception):
    """VICE was closed, or the connection was lost."""


class ViceLink:
    def __init__(self, host="127.0.0.1", port=6502):
        self.socket = socket.create_connection((host, port))
        # A short timeout lets Ctrl+C work while we wait for the PET.
        self.socket.settimeout(0.5)
        self.buffer = b""
        self.request_number = 0
        self.stopped_at = None       # where the PET is paused, if it is
        self.register_ids = self._get_register_ids()
        self.checkpoints = [self._set_checkpoint(address) for address in
                            (CHECK_SELECTED, RECEIVE_BYTE, SEND_BYTE)]
        self.stopped_at = None

    # ---- What protocol.py needs --------------------------------------

    def wait_for_poll(self):
        while self._run() != CHECK_SELECTED:
            pass
        self._set_registers(PC=START_TALKING)

    def send(self, byte):
        self._run_until(RECEIVE_BYTE)
        self._set_registers(A=byte, PC=RECEIVE_BYTE_END)

    def receive(self):
        self._run_until(SEND_BYTE)
        byte = self._get_register("A")
        self._set_registers(PC=SEND_BYTE_END)
        return byte

    def close(self):
        """Remove our checkpoints, so that VICE carries on without us."""
        try:
            for number in self.checkpoints:
                self._command(CHECKPOINT_DELETE, struct.pack("<I", number))
            self._command(RESUME)
        except (OSError, ViceClosed):
            pass                     # VICE has already gone
        self.socket.close()

    # ---- Running the PET ---------------------------------------------

    def _run(self):
        """Let the PET run until it pauses. Return the address."""
        self.stopped_at = None
        self._command(RESUME)
        while self.stopped_at is None:
            self._read_reply()
        return self.stopped_at

    def _run_until(self, wanted):
        """Run to one of our places in the middle of a conversation."""
        while True:
            address = self._run()
            if address == wanted:
                return
            if address in (CHECK_SELECTED, RECEIVE_BYTE, SEND_BYTE):
                raise ProtocolError("the PET stopped talking to us")
            # Anything else: someone opened VICE's own monitor. Carry on.

    # ---- Binary monitor commands -------------------------------------

    def _get_register_ids(self):
        """Ask VICE which number it uses for each register."""
        body = self._command(REGISTER_NAMES, b"\0")
        ids = {}
        position = 2
        for _ in range(int.from_bytes(body[:2], "little")):
            size, number, _bits, name_length = body[position:position + 4]
            start = position + 4
            ids[body[start:start + name_length].decode()] = number
            position += size + 1
        return ids

    def _set_checkpoint(self, address):
        """Pause whenever the PET reaches an address."""
        stop, enabled, on_execute, temporary = 1, 1, 4, 0
        body = self._command(CHECKPOINT_SET, struct.pack(
            "<HHBBBB", address, address, stop, enabled, on_execute, temporary))
        return int.from_bytes(body[:4], "little")

    def _get_register(self, name):
        body = self._command(REGISTERS_GET, b"\0")
        for position in range(2, len(body), 4):
            _size, number, value = struct.unpack_from("<BBH", body, position)
            if number == self.register_ids[name]:
                return value
        raise KeyError(name)

    def _set_registers(self, **values):
        body = struct.pack("<BH", 0, len(values))
        for name, value in values.items():
            body += struct.pack("<BBH", 3, self.register_ids[name], value)
        self._command(REGISTERS_SET, body)

    def _command(self, command, body=b""):
        """Send a command to VICE and return the body of its reply."""
        self.request_number += 1
        header = struct.pack("<BBIIB", 2, 2, len(body),
                             self.request_number, command)
        self.socket.sendall(header + body)
        while True:
            number, error, reply = self._read_reply()
            if number == self.request_number:
                if error:
                    raise ViceClosed(f"VICE refused command ${command:02X} "
                                     f"(error ${error:02X})")
                return reply

    def _read_reply(self):
        """Read one reply or event from VICE."""
        header = self._read(12)
        _stx, _version, length, kind, error, number = struct.unpack(
            "<BBIBBI", header)
        body = self._read(length)
        if kind == STOPPED:
            self.stopped_at = int.from_bytes(body[:2], "little")
        return number, error, body

    def _read(self, count):
        """Read exactly count bytes from the socket."""
        while len(self.buffer) < count:
            try:
                data = self.socket.recv(4096)
            except socket.timeout:
                continue
            except ConnectionError:
                data = b""
            if not data:
                raise ViceClosed("VICE was closed")
            self.buffer += data
        result, self.buffer = self.buffer[:count], self.buffer[count:]
        return result


def connect(host="127.0.0.1", port=6502):
    """Connect to VICE, waiting for it to be started if necessary."""
    waiting = False
    while True:
        try:
            return ViceLink(host, port)
        except ConnectionRefusedError:
            if not waiting:
                print("Waiting for VICE. Start it with:")
                print("  xpet -model 3032 -keyboardtype 4 -keymap 0 "
                      '-rom9 "pet 9000-9fff.rom" -binarymonitor')
                waiting = True
            time.sleep(0.5)
