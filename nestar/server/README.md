# Python server for the Nestar Cluster/One PET ROM

This program plays the part of the "Queen", the Cluster/One file server. A PET in the VICE emulator can list, load and save programs in an ordinary folder of `.prg` files.

## What you need

* Python 3.8 or newer. There is nothing else to install.
* VICE 3.5 or newer, with the PET ROMs. It was tested with VICE 3.7.1.

## Try it

You need two terminal windows.

1. In the `nestar` folder, start a PET with BASIC 2.0 and the Nestar ROM:

   ```
   xpet -model 3032 -keyboardtype 4 -keymap 0 -rom9 "pet 9000-9fff.rom" -binarymonitor
   ```

2. In the `nestar/server` folder, start the server:

   ```
   python3 queen.py programs
   ```

3. On the PET, type:

   ```
   SYS37376
   @DIR
   @RUN"HELLO"
   ```

Press Ctrl+C in the server's window to stop it. The PET keeps running.

`programs` can be any folder. Give two folders to have a disk 1 and a disk 2.

## Commands on the PET

| Command | What it does |
|---|---|
| `@DIR` | List the programs. `@DIR"H*"` lists only names that start with H. |
| `@LOAD"NAME"` | Load a program |
| `@RUN"NAME"` | Load a program and run it. `@RUN` alone runs the first one. |
| `@SAVE"NAME"` | Save the program that is in the PET |
| `@REPLACE"NAME"` | Save it over an existing program |
| `@LOSE"NAME"` | Delete a program. **This deletes the file from your computer.** |
| `@OFF` | Turn the network off, so that LOAD and SAVE work with local devices |
| `@IEEE` | Remove the Nestar commands completely. `SYS37376` brings them back. |

Add `,2` to use disk 2, as in `@LOAD"NAME",2`. In every command except `@SAVE` and `@REPLACE`, `?` stands for any one character and `*` for the rest of the name.

## Good to know

* If you cannot type `@`, check that VICE was started with `-keyboardtype 4 -keymap 0`. Then Shift+2 types `@` on a US keyboard. With VICE's "positional" keymap (`-keymap 1`), use the backtick key instead.
* It must be BASIC 2.0. With BASIC 4.0, the `@` commands give ?SYNTAX ERROR.
* Names on the PET have up to 16 characters, in capitals. Files with longer names, or with characters that Cluster/One does not allow, are not listed.
* A name such as `A/B` is stored as `A%2FB.prg`, because `/` cannot be part of a file name.
* If the server is not running, an `@` command waits. Start the server, or press `@` six or more times to get ?SYNTAX ERROR and the READY prompt back.
* The 1979 manual describes what the commands do. The exact wording and layout on the screen are made up, because the original server's messages have not been found.

## How the program is organized

| File | Job |
|---|---|
| [queen.py](./queen.py) | Start here. Carries out the `@` commands. |
| [protocol.py](./protocol.py) | Builds, sends and checks messages |
| [vice.py](./vice.py) | Moves single bytes in and out of VICE |
| [storage.py](./storage.py) | Reads and writes the `.prg` files |
| [test_server.py](./test_server.py) | Tests, using a simulated PET |

Run the tests in this folder with `python3 -m unittest`. They do not need VICE.
