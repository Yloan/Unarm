import ctypes as C
import os
from collections import namedtuple

from .native import lib

Row = namedtuple("Row", "address raw mnemonic operands target")
Edge = namedtuple("Edge", "start end kind row")

CONDITIONAL = ("cbz", "cbnz", "tbz", "tbnz")
STOP = ("b", "br", "ret", "eret", "drps")


def isConditional(row):
    return row.mnemonic.startswith("b.") or row.mnemonic in CONDITIONAL


def isBranch(row):
    return isConditional(row) or row.mnemonic in STOP or row.mnemonic in ("bl", "blr")


def readRow(insn, buffer):
    lib.fmt_write_insn(insn, buffer, len(buffer))
    mnemonic, _, operands = buffer.value.decode().partition("\t")
    row = Row(insn.address, insn.raw, mnemonic, operands, None)
    if isConditional(row) or mnemonic in ("b", "bl"):
        # The target is always the last operand
        row = row._replace(target=insn.operands[insn.operand_count - 1].imm)
    return row


def readRows(path):
    """Disassemble .text, ValueError if there is none."""
    elf = lib.elf_load(os.fsencode(path))
    if not elf:
        raise ValueError("Not an AArch64 ELF64 file")

    count = C.c_size_t()
    insns = lib.a64_decode_section(elf, lib.elf_find_section(elf, b".text"), C.byref(count))
    buffer = C.create_string_buffer(256)
    rows = [readRow(insns[n], buffer) for n in range(count.value)]

    lib.a64_destroy_section(insns)
    lib.elf_destroy(elf)
    if not rows:
        raise ValueError("No code in .text")
    return rows


def splitBlocks(rows):
    """Cut after branches and before their targets."""
    targets = {row.target for row in rows}
    blocks = [[]]
    for row in rows:
        if blocks[-1] and row.address in targets:
            blocks.append([])
        blocks[-1].append(row)
        # Not after bl: the code goes on when the function returns
        if isConditional(row) or row.mnemonic in STOP:
            blocks.append([])
    return [block for block in blocks if block]


def linkBlocks(blocks):
    starts = {block[0].address: i for i, block in enumerate(blocks)}
    edges = []
    for i, block in enumerate(blocks):
        for n, row in enumerate(block):
            if row.target in starts:
                kind = "call" if row.mnemonic == "bl" else "jump"
                edges.append(Edge(i, starts[row.target], kind, n))
        if block[-1].mnemonic not in STOP and i + 1 < len(blocks):
            edges.append(Edge(i, i + 1, "next", len(block) - 1))
    return edges
