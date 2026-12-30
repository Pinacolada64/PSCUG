"""Where programs are kept.

FolderStorage uses an ordinary folder of .prg files. To support something
else, such as .d64 disk images, write a new class with the same methods:

    list_programs()        return a list of (name, size in bytes)
    read(name)             return the contents of a program
    write(name, data)      store a program, replacing an old one
    delete(name)           delete a program

The contents are always a whole .prg file: a 2-byte load address, then the
program. Names are what the PET shows: up to 16 characters, in capitals.
"""

import os
from pathlib import Path

NAME_LENGTH = 16
RESERVED = ":?*"             # not allowed in a Cluster/One name
UNSAFE = '/\\"<>|%'          # fine on a PET, but not in a file name here


def is_valid_name(name):
    """Is this a name that Cluster/One allows?"""
    return (1 <= len(name) <= NAME_LENGTH
            and all(" " <= c <= "_" and c not in RESERVED for c in name))


def name_to_filename(name):
    """Make a safe file name. Unsafe characters become % and two digits."""
    safe = "".join(f"%{ord(c):02X}" if c in UNSAFE else c for c in name)
    return safe + ".prg"


def filename_to_name(filename):
    """Turn a file name back into the name that the PET sees."""
    name = Path(filename).stem
    for c in UNSAFE:
        if c != "%":
            name = name.replace(f"%{ord(c):02X}", c)
    return name.replace("%25", "%").upper()


class FolderStorage:
    """Programs stored as .prg files in a folder."""

    def __init__(self, folder):
        self.folder = Path(folder)
        if not self.folder.is_dir():
            raise NotADirectoryError(f"{folder} is not a folder")

    def _files(self):
        """Return {PET name: path} for every usable .prg file."""
        files = {}
        for path in sorted(self.folder.iterdir()):
            if path.is_file() and path.suffix.lower() == ".prg":
                name = filename_to_name(path.name)
                if is_valid_name(name):
                    files.setdefault(name, path)
        return files

    def list_programs(self):
        return [(name, path.stat().st_size)
                for name, path in self._files().items()]

    def read(self, name):
        return self._files()[name].read_bytes()

    def write(self, name, data):
        path = self._files().get(name, self.folder / name_to_filename(name))
        # Write a new file first, so a failure cannot damage the old one.
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, path)

    def delete(self, name):
        self._files()[name].unlink()
