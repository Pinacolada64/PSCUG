"""Tests for the server, using a simulated PET instead of VICE.

Run them in this folder with:  python3 -m unittest
"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import protocol
from protocol import checksum, word
from queen import Queen, parse_command, relink, SyntaxProblem
from storage import FolderStorage, filename_to_name, name_to_filename

RUN, READY, SYNTAX, OFF, CARRY_ON = 0x92A0, 0xC389, 0xCE03, 0x937A, 0x9394
START = 0x0401

# 10 PRINT"HI"  and  20 END, saved from address $0401
PROGRAM = (b"\x0b\x04\x0a\x00\x99\"HI\"\x00" + b"\x11\x04\x14\x00\x80\x00"
           + b"\x00\x00")
PRG = word(START) + PROGRAM


class FakePet:
    """Behaves like the Nestar ROM, following nestar-pet-rom.asm.

    _conversation is a generator. "yield None" means that it wants a byte
    from the Queen, and "yield number" means that it sends one.
    """

    def __init__(self):
        self.memory = bytearray(65536)
        self.screen = b""
        self.waiting = []            # messages to send at the next poll
        self.damage = 0              # damage this many halves on the way
        self.memory[0x2A:0x2C] = word(START + 2)

    def type_command(self, text, memory_top=0x8000):
        hello = b"".join(word(n) for n in (
            RUN, READY, SYNTAX, OFF, memory_top, 0x2A, START - 1, CARRY_ON))
        self.waiting = [(3, hello + b"\xb0")]
        self.waiting += [(7, piece) for piece in protocol.split(text)]
        self.screen = b""
        self.memory[0x86:0x88] = b"\0\0"

    @property
    def resumed_at(self):
        return int.from_bytes(self.memory[0x86:0x88], "little")

    # The link that protocol.py uses
    def wait_for_poll(self):
        self.talking = self._conversation()
        self.output = next(self.talking)

    def send(self, byte):
        assert self.output is None, "the PET wants to send, not receive"
        self.output = self.talking.send(byte)

    def receive(self):
        assert self.output is not None, "the PET wants to receive, not send"
        byte = self.output
        self.output = next(self.talking, None)
        return byte

    # The PET's side of a conversation
    def _conversation(self):
        yield None                                       # ignored byte
        while True:
            message_type = yield None
            if message_type == 0:
                break
            header = yield from self._receive_half(2, bytes([message_type]))
            if header is None:
                continue
            data = None
            while data is None:
                data = yield from self._receive_half(header[1] - 2)
            yield from self._act(message_type, data[::-1])
        pointer = int.from_bytes(self.memory[0x80:0x82], "little")
        count = -int.from_bytes(self.memory[0x82:0x84], "little") & 0xFFFF
        self.memory[0x82:0x84] = b"\0\0"
        for piece in protocol.split(self.memory[pointer:pointer + count]):
            yield from self._send(8, bytes(piece))
        while self.waiting:
            yield from self._send(*self.waiting.pop(0))
        yield 0

    def _damaged(self):
        self.damage -= 1
        return self.damage >= 0

    def _receive_half(self, length, data=b""):
        while len(data) < length:
            data += bytes([(yield None)])
        received = (yield None) * 256 + (yield None)
        good = received == checksum(data) and not self._damaged()
        yield 0 if good else 0x55
        return data if good else None

    def _send_half(self, data):
        status = 1
        while status:
            check = checksum(data) ^ (1 if self._damaged() else 0)
            yield from data
            yield from check.to_bytes(2, "big")
            status = yield None

    def _send(self, message_type, data):
        yield from self._send_half(bytes([message_type, len(data) + 2]))
        yield from self._send_half(data[::-1])

    def _act(self, message_type, data):
        assert len(data) <= 63
        if message_type == 4:
            address = int.from_bytes(self.memory[0x84:0x86], "little")
            self.memory[address:address + len(data)] = data
            self.memory[0x84:0x86] = word(address + len(data))
        elif message_type == 5:
            for i, byte in enumerate(data[1:]):
                self.memory[(0x80 + data[0] + i) & 0xFF] = byte
        elif message_type == 6:
            self.screen += data
            yield 0                                      # "still printing"
            yield 0xFF


class ServerTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        (self.folder / "hello.prg").write_bytes(PRG)
        (self.folder / "HELP ME.PRG").write_bytes(PRG)
        (self.folder / "notes.txt").write_text("not a program")
        self.pet = FakePet()
        self.queen = Queen(self.pet, {1: FolderStorage(self.folder)})

    def type(self, text, **options):
        self.pet.type_command(text + b"\0", **options)
        with contextlib.redirect_stdout(io.StringIO()):
            self.queen.answer_command()
        return self.pet.screen.decode("ascii")

    def put_program_in_pet(self, program):
        self.pet.memory[START:START + len(program)] = program
        self.pet.memory[0x2A:0x2C] = word(START + len(program))

    def test_dir(self):
        screen = self.type(b"DIR")
        self.assertIn("HELLO                1\r", screen)
        self.assertIn("HELP ME", screen)
        self.assertNotIn("NOTES", screen)
        self.assertEqual(self.pet.resumed_at, CARRY_ON)

    def test_dir_with_pattern(self):
        self.assertNotIn("HELP", self.type(b'DIR"HELL*"'))
        self.assertIn("HELP", self.type(b'DIR "?ELP*",1'))

    def test_long_dir(self):
        for i in range(100):
            (self.folder / f"program{i}.prg").write_bytes(PRG)
        self.assertIn("PROGRAM99", self.type(b"DIR"))

    def test_load(self):
        self.assertIn("LOADED HELLO", self.type(b'\x93"HELLO"'))
        end = START + len(PROGRAM)
        self.assertEqual(self.pet.memory[START:end], PROGRAM)
        self.assertEqual(self.pet.memory[0x2A:0x30], word(end) * 3)
        self.assertEqual(self.pet.resumed_at, READY)

    def test_load_from_another_address(self):
        moved = relink(PROGRAM, 0x0801)
        self.assertNotEqual(moved, PROGRAM)
        (self.folder / "c64.prg").write_bytes(word(0x0801) + moved)
        self.type(b'\x93"C64"')
        self.assertEqual(self.pet.memory[START:START + len(PROGRAM)], PROGRAM)

    def test_run(self):
        self.type(b"\x8a")
        self.assertEqual(self.pet.resumed_at, RUN)

    def test_errors(self):
        self.assertIn("NOT FOUND", self.type(b'\x93"NOPE"'))
        self.assertIn("DISK NOT READY", self.type(b'\x93"HELLO",2'))
        self.assertIn("INVALID FILE NAME", self.type(b'\x94"A*"'))
        self.assertIn("PROGRAM TOO LARGE",
                      self.type(b'\x93"HELLO"', memory_top=START + 5))

    def test_syntax_errors(self):
        for text in (b"", b"WHAT", b"DIR,5", b"\x93", b"\x94", b"LOSE",
                     b'DIR"A"B', b"\xff"):
            self.type(text)
            self.assertEqual(self.pet.resumed_at, SYNTAX, text)

    def test_save(self):
        long_program = PROGRAM[:-2] + bytes(1000)
        self.put_program_in_pet(long_program)
        self.assertIn("SAVED NEW", self.type(b'\x94"NEW"'))
        self.assertEqual((self.folder / "NEW.prg").read_bytes(),
                         word(START) + long_program)

    def test_save_does_not_replace(self):
        self.put_program_in_pet(b"\0\0")
        self.assertIn("ALREADY THERE", self.type(b'\x94"HELLO"'))
        self.assertEqual((self.folder / "hello.prg").read_bytes(), PRG)

    def test_replace(self):
        self.put_program_in_pet(b"\0\0")
        self.type(b'REPLACE"HELLO"')
        self.assertEqual((self.folder / "hello.prg").read_bytes(),
                         word(START) + b"\0\0")
        self.assertEqual(len(list(self.folder.iterdir())), 3)

    def test_save_stays_in_the_folder(self):
        self.put_program_in_pet(b"\0\0")
        self.type(b'\x94"../EVIL"')
        self.assertTrue((self.folder / "..%2FEVIL.prg").exists())
        self.assertIn("../EVIL", self.type(b"DIR"))

    def test_lose(self):
        self.assertIn("ERASED HELLO", self.type(b'LOSE"HELLO"'))
        self.assertFalse((self.folder / "hello.prg").exists())

    def test_off_and_ieee(self):
        self.type(b"OFF")
        self.assertEqual(self.pet.resumed_at, OFF)
        self.type(b"IEEE")
        self.assertEqual(self.pet.resumed_at, 0x0360)
        self.assertEqual(self.pet.memory[0x036A:0x0370],
                         b"\x4c\x7a\x93\xc9\x3a\xb0")

    def test_damaged_messages_are_sent_again(self):
        self.pet.damage = 3
        self.assertIn("LOADED HELLO", self.type(b'\x93"HELLO"'))
        self.assertLess(self.pet.damage, 0)

    def test_gives_up_when_everything_is_damaged(self):
        self.pet.damage = 1000
        with self.assertRaises(protocol.ProtocolError):
            self.type(b"DIR")


class SmallTests(unittest.TestCase):
    def test_checksum_matches_the_rom(self):
        rom = (Path(__file__).parent.parent / "pet 9000-9fff.rom").read_bytes()
        high_table, low_table = rom[2:258], rom[258:514]
        for data in (b"\x03\x13", b"HELLO", bytes(range(63))):
            high = low = 0
            for byte in data + b"\0\0":
                high, low = low ^ high_table[high], byte ^ low_table[high]
            self.assertEqual(checksum(data), high * 256 + low)

    def test_parse_command(self):
        self.assertEqual(parse_command(b'\x93 "A B",2\0'), ("LOAD", "A B", 2))
        self.assertEqual(parse_command(b'\x93"NO QUOTE\0'),
                         ("LOAD", "NO QUOTE", 1))
        self.assertEqual(parse_command(b"DIR,2:"), ("DIR", None, 2))
        with self.assertRaises(SyntaxProblem):
            parse_command(b"\0")

    def test_file_names(self):
        for name in ("HELLO", "A/B", "50%", "%2F", 'X"<>|\\', "..", "A[1]"):
            self.assertEqual(filename_to_name(name_to_filename(name)), name)


if __name__ == "__main__":
    unittest.main()
