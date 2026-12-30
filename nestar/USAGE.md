# Using the `@` commands

These commands let a PET list, load and save programs on the [Python server](./server). To start the server and the PET, see the [server's README](./server/README.md).

First, type this on the PET to turn the Nestar commands on:

```
SYS37376
```

## Quick reference

| Command | What it does |
|---|---|
| `@DIR` | List the programs |
| `@LOAD"NAME"` | Load a program |
| `@RUN"NAME"` | Load a program and run it |
| `@SAVE"NAME"` | Save the program in the PET under a new name |
| `@REPLACE"NAME"` | Save the program in the PET, replacing any program with that name |
| `@LOSE"NAME"` | Delete a program |
| `@OFF` | Use tape and disk drives connected to the PET |
| `@IEEE` | Turn the Nestar commands off completely |

## Names and disks

* A name has 1 to 16 characters. It can contain spaces, but not `:`, `?` or `*`.
* The name must be typed in quotes. A variable, as in `@LOAD N$`, does not work.
* Add `,2` for disk 2, as in `@LOAD"HELLO",2` or `@DIR,2`. Without it, you get disk 1. Disk 2 only exists if you gave the server a second folder.

When you list, load, run or delete, you can leave part of a name out:

* `?` stands for any one character. `@LOAD"?ELLO"` loads HELLO.
* `*` stands for the rest of the name. `@DIR"H*"` lists every name that starts with H.

If several programs match, `@LOAD`, `@RUN` and `@LOSE` use the first one.

## The commands

**`@DIR`** shows each program's size in blocks of 256 bytes.

**`@LOAD`** replaces the program in the PET, so save your work first.

**`@RUN`** without a name runs the first program on disk 1.

**`@SAVE`** will not overwrite a program. If the name is taken, you see ALREADY THERE. Use `@REPLACE` if you do want to overwrite it.

**`@LOSE`** deletes the file from the computer running the server, and it does not ask first. Be careful with `*`: `@LOSE"H*"` deletes the first program that starts with H.

**`@OFF`** is needed before the PET's own `LOAD`, `SAVE` and `VERIFY`, which give ?SYNTAX ERROR while the network is on. The next `@` command turns the network on again.

**`@IEEE`** also makes `OPEN` work again, so you can use printers and data files. Type `SYS37376` to bring the `@` commands back.

## In a BASIC program

The commands also work inside a program:

```
10 PRINT "HERE ARE THE GAMES:"
20 @DIR"GAME*"
30 @RUN"MENU"
```

After `@DIR` or `@SAVE`, the program carries on. `@LOAD` stops it, because it replaces the program. `@RUN` switches to the other program.

## Messages

| Message | Meaning |
|---|---|
| NOT FOUND | No program matches that name |
| ALREADY THERE | The name is taken. Use `@REPLACE` or another name. |
| INVALID FILE NAME | The name is too long, or has a character that is not allowed |
| PROGRAM TOO LARGE | The program does not fit in the PET's memory |
| DISK NOT READY | The server has no second folder for disk 2 |
| DISK ERROR | The server could not read or write the file. Its window shows why. |
| ?SYNTAX ERROR | The command was mistyped, or needs a name |

If nothing happens after a command, check that the server is running. To get the READY prompt back without it, press `@` six or more times.
