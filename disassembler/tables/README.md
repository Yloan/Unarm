# Opcode tables

Both CSV files were extracted from GNU binutils 2.42 (`opcodes/aarch64-tbl.h`, `aarch64-opc.c` and `aarch64-opc-2.c`). They are derived from GPL code, so they are GPL-3.0-or-later too: Copyright (C) 2012-2024 Free Software Foundation, Inc., full text in `LICENSE-binutils-GPL3`.

`a64_opcodes.csv` has one line per encoding, so `add` or `ldr` appear several times. `opcode` and `mask` identify the instruction, `class` and `flags` keep the binutils names, and `operands` are listed in assembly order. `feature` is the extension the encoding belongs to. Unarm only uses the `CORE` lines for now, without the aliases (`F_ALIAS`).

`a64_operands.csv` gives the bits of each operand, for example `immhi[23:5] immlo[30:29]` for `ADDR_ADRP`. `fields` is empty when binutils computes the operand in code.

Some opcodes in the CSV have bits set outside of their mask (`umulh` does, with Ra = 31). `tools/gen_table.py` clears them, so compare with `opcode & mask` if you read the CSV directly.
