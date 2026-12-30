"""The Nestar message format: checksums, messages and conversations.

This file knows nothing about VICE or about files on disk. It only needs a
"link" object that can move single bytes to and from the PET:

    link.wait_for_poll()   wait until the PET is ready for a conversation
    link.send(byte)        send one byte to the PET
    link.receive()         return one byte from the PET

See ../PROTOCOL.md for the full description.
"""

# Message types
END = 0               # both ways: no more messages
HELLO = 3             # from the PET: facts about this computer
STORE_MEMORY = 4      # to the PET: store data at the address in STORE_POINTER
STORE_ZERO_PAGE = 5   # to the PET: store data in zero page
PRINT = 6             # to the PET: print text
COMMAND = 7           # from the PET: the text after "@"
UPLOAD = 8            # from the PET: contents of its memory

# Zero page addresses the ROM uses
UPLOAD_POINTER = 0x80
STORE_POINTER = 0x84
RESUME_POINTER = 0x86

MAX_DATA = 63         # most data bytes in one message
MAX_TRIES = 4         # one try and three retries
OK = 0
BAD_CHECKSUM = 1
PRINT_FINISHED = 0xFF


class ProtocolError(Exception):
    """The conversation with the PET went wrong."""


def checksum(data):
    """Return the 16-bit checksum of some bytes (a CRC, polynomial $800A)."""
    value = 0
    for byte in bytes(data) + bytes([0, 0]):     # two zero bytes finish it
        for bit in range(7, -1, -1):
            top_bit = value & 0x8000
            value = ((value << 1) | ((byte >> bit) & 1)) & 0xFFFF
            if top_bit:
                value ^= 0x800A
    return value


def word(number):
    """Turn a number into 2 bytes, low byte first, as the 6502 stores it."""
    return (number & 0xFFFF).to_bytes(2, "little")


def split(data, size=MAX_DATA):
    """Cut data into pieces that fit in one message."""
    return [data[i:i + size] for i in range(0, len(data), size)]


# ----------------------------------------------------------------------
# Building messages. A message is a (type, data) pair.

def print_text(text):
    """Messages that print text. "\\n" becomes the PET's RETURN character."""
    data = text.replace("\n", "\r").encode("ascii")
    return [(PRINT, piece) for piece in split(data)]


def store_zero_page(address, data):
    """Messages that store data in zero page."""
    return [(STORE_ZERO_PAGE, bytes([(address - 0x80) & 0xFF]) + data)]


def store_memory(address, data):
    """Messages that store data anywhere in memory."""
    messages = store_zero_page(STORE_POINTER, word(address))
    return messages + [(STORE_MEMORY, piece) for piece in split(data)]


def ask_for_memory(address, length):
    """Messages that ask the PET to send us part of its memory."""
    return store_zero_page(UPLOAD_POINTER, word(address) + word(-length))


def resume_at(address):
    """Messages that finish a command. Always send this last."""
    return store_zero_page(RESUME_POINTER, word(address))


# ----------------------------------------------------------------------
# Conversations

def send_half(link, data):
    """Send a header or a data block, again if the PET did not get it."""
    for _ in range(MAX_TRIES):
        for byte in data:
            link.send(byte)
        for byte in checksum(data).to_bytes(2, "big"):
            link.send(byte)
        if link.receive() == OK:
            return
    raise ProtocolError("the PET keeps reporting a bad checksum")


def receive_half(link, length):
    """Receive a header or a data block, asking again if it was damaged."""
    for _ in range(MAX_TRIES):
        data = bytes(link.receive() for _ in range(length))
        received = link.receive() * 256 + link.receive()
        if received == checksum(data):
            link.send(OK)
            return data
        link.send(BAD_CHECKSUM)
    raise ProtocolError("the data from the PET keeps arriving damaged")


def send_message(link, message_type, data):
    send_half(link, bytes([message_type, len(data) + 2]))
    send_half(link, data[::-1])                  # the last byte goes first
    if message_type == PRINT:
        while link.receive() != PRINT_FINISHED:  # 0 means "still printing"
            pass


def receive_messages(link):
    """Receive messages from the PET until it has no more."""
    messages = []
    tries = 0
    while tries < MAX_TRIES:
        message_type = link.receive()
        if message_type == END:
            return messages
        header = bytes([message_type, link.receive()])
        received = link.receive() * 256 + link.receive()
        if received != checksum(header):
            link.send(BAD_CHECKSUM)              # the PET will start again
            tries += 1
            continue
        tries = 0
        link.send(OK)
        data = receive_half(link, header[1] - 2)
        messages.append((message_type, data[::-1]))
    raise ProtocolError("the data from the PET keeps arriving damaged")


def talk(link, messages=()):
    """Have one conversation: send our messages, then return the PET's."""
    link.wait_for_poll()
    link.send(0)                                 # the PET ignores this byte
    for message_type, data in messages:
        send_message(link, message_type, data)
    link.send(END)
    return receive_messages(link)
