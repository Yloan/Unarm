# Unarm

A disassembler for AArch64 ELF files: C for the decoding, Python and PySide6 for the window.

Drop a file in the window and its `.text` section is cut into blocks, with lines for the jumps and the calls. There is also a plain listing, and a split view with both. Clicking an instruction shows what it does and what its 32 bits are for.

## Running it

Needs a C11 compiler, make and Python 3. I use macOS with Python 3.12 and PySide6 6.12.

```sh
python3 -m venv .venv
.venv/bin/pip install PySide6
make -C disassembler lib
.venv/bin/python gui/main.py
```

The library has to be rebuilt (third line) when the C code changes. `samples/loops.elf` is a good first file, it has loops and calls.

Dashed lines in the graph are calls (`bl`), the others are jumps or the next block. Blocks can be dragged around, and a double-click on the bar of the split view puts it back in the middle.

There are no environment variables, only two make settings: `CC`, and `DEBUG=1` to build the tests with ASan and UBSan (`make clean` first, and don't load that library from Python, it won't start).

## Tests

```sh
cd disassembler
make test
./build/test_decode ../samples/operands.elf | diff - ../samples/operands.expected
```

No output from `diff` means it's good. The format is the one of `objdump -d -M no-aliases`.

## If you touch the C structs

`gui/aa64/native.py` has a copy of `a64_operand`, `a64_insn` and `a64_opcode` for ctypes. Change one side and you have to change the other.

`a64_table.c` and `a64_table.h` come from `tools/gen_table.py`, don't edit them. New mnemonics and operands also need a text in `gui/aa64/mnemonics.py` or `fields.py`.

## What's missing

- No Mach-O, only 64-bit little-endian ELF.
- Only `.text` is shown, and there are no symbols yet.
- No aliases: `mov` shows up as `orr`.
- Almost no floating point or SIMD, they come out as `.inst`.
- Some invalid encodings get decoded anyway.
- Big files are slow to open, about a minute for 300,000 instructions.
- `main.c` is empty, so a plain `make` fails. Use `make lib` or `make test`.

The tables in `disassembler/tables/` come from GNU binutils and are under GPL-3.0-or-later, details in [their README](disassembler/tables/README.md).
