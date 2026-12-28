import ctypes as C
import re
from collections import namedtuple

from .fields import *
from .mnemonics import SUMMARIES, describeMemory
from .native import lib, Insn, PRE_INDEX, POST_INDEX, REG_OFFSET

Part = namedtuple("Part", "kind name title detail bits span")
Explanation = namedtuple("Explanation", "text syntax summary formula parts")

WORD = re.compile(r"#?-?\w+|[!?]")
SHIFTS = {"lsl": "<<", "lsr": ">>", "asr": ">>", "ror": "ror"}


def describeRegister(n, name):
    if name in ("sp", "wsp"):
        return "31 is sp here, the stack pointer."
    if name in ("xzr", "wzr"):
        return "31 is the zero register here. It reads as 0, and anything written to it is dropped."
    if name[0] not in "xw":
        return f"{name}, a floating-point register."

    # Usual roles, from the AArch64 calling convention
    if n < 8:
        usage = "used for function arguments and return values."
    elif n < 16:
        usage = "a scratch register, any call can overwrite it."
    elif n < 19:
        usage = "kept for the linker and the OS."
    elif n < 29:
        usage = "callee-saved: a function that uses it has to restore it."
    elif n == 29:
        usage = "the frame pointer."
    else:
        usage = "the link register, where bl puts the return address."
    if name[0] == "w":
        usage += " The w is its low 32 bits."
    return f"{name}, {usage}"


def describeTransfer(mnemonic):
    if mnemonic.startswith("ld"):
        return "register to load"
    if mnemonic.startswith("st"):
        return "register to store"
    if mnemonic[0] in "ct":
        return "tested register"
    return "register read or written"


def describeImms(iclass, n):
    if iclass == "extract":
        return f"The result starts at bit {n} of the pair."
    return f"Last bit taken from the source: bit {n}."


def readOperands(insn):
    """Text of insn with 0, 1, 2... operands."""
    buffer = C.create_string_buffer(256)
    count = insn.operand_count
    lines = []
    # fmt_write_insn has no text per operand, so it is called with one more each time
    for n in range(count + 1):
        insn.operand_count = n
        lib.fmt_write_insn(insn, buffer, len(buffer))
        lines.append(buffer.value.decode().replace("\t", " "))
    return lines


def fieldsOf(insn, name):
    """Fields of an operand, addressing mode included."""
    iclass = insn.op.contents.iclass.decode()
    if name == "Rn" and iclass == "branch_reg":
        return [RN._replace(role="register holding the address")]
    if name == "ADDR_SIMM9" and iclass == "ldst_imm9":
        return FIELDS[name] + [Field("option", "mode", "addressing mode", [(11, 10)], 2, UNSCALED_MODE)]
    if name == "ADDR_SIMM7" and iclass.startswith("ldstpair"):
        return FIELDS[name] + [Field("option", "mode", "addressing mode", [(24, 23)], 2, PAIR_MODE)]
    return FIELDS[name]


def sizeFields(op):
    flags = op.flags.decode().split(",")
    fields = []
    for flag, field in (("F_SF", SF), ("F_GPRSIZE_IN_Q", Q), ("F_LDS_SIZE", LDS), ("F_N", N)):
        if flag in flags:
            fields.append(field)
    if op.operands.startswith(b"Ft"):
        pair = b"pair" in op.iclass or op.iclass == b"loadlit"
        fields.append(FP_PAIR_SIZE if pair else FP_SIZE)
    return fields


def findSpan(text, start, token):
    """Position of a word of the operand."""
    if token is None:
        return None
    first, last = token if isinstance(token, tuple) else (token, token)
    words = list(WORD.finditer(text, start))
    if first >= len(words):
        return None
    return words[first].start(), words[min(last, len(words) - 1)].end()


def makePart(field, insn, operand, text, start):
    """Fill the texts of field with its bits."""
    bits = [bit for high, low in field.ranges for bit in range(high, low - 1, -1)]
    digits = "".join(str(insn.raw >> bit & 1) for bit in bits)
    n = int(digits, 2)
    signed = n - (1 << len(bits)) if digits[0] == "1" else n

    span = findSpan(text, start, field.token)
    word = text[slice(*span)] if span else ""
    if field.kind == "register" and not word:
        # Not written in the text, like the x30 of ret
        word = "sp" if field is BASE and n == 31 else f"x{n}"

    op = insn.op.contents
    blanks = {
        "n": n,
        "bits": digits,
        "signed": signed,
        "distance": signed * 4,
        "text": word,
        "value": operand.imm if operand else 0,
        "width": insn.operands[0].width,
        "register": describeRegister(n, word) if field.kind == "register" else "",
        "condition": CONDITIONS[n] if field.name == "cond" else "",
        "imms": describeImms(op.iclass.decode(), n),
        "transfer": describeTransfer(op.mnemonic.decode()),
    }
    title = f"{field.name}: {field.role.format(**blanks)}"
    return Part(field.kind, field.name, title, field.note.format(**blanks), bits, span)


def syntaxOf(insn, names):
    words = []
    for name, operand in zip(names, insn.operands):
        field = FIELDS[name][0]
        if name in ("ADDR_SIMM9", "ADDR_SIMM7"):
            words.append(INDEXED[operand.mode].format(FIELDS[name][1].name))
        elif name in SYNTAX:
            words.append(SYNTAX[name])
        elif field.kind == "immediate":
            words.append(f"#{field.name}")
        else:
            words.append(field.name)
    mnemonic = insn.op.contents.mnemonic.decode().replace("b.c", "b.cond")
    return f"{mnemonic} {', '.join(words)}".strip()


def expression(operand):
    """Turn "x1, lsl #2" into "(x1 << 2)"."""
    value, _, change = operand.replace("#", "").partition(", ")
    if not change:
        return value
    name, _, amount = change.partition(" ")
    if name in SHIFTS:
        return f"({value} {SHIFTS[name]} {amount})"
    if amount:
        return f"({name}({value}) << {amount})"
    return f"{name}({value})"


def memoryFormula(mnemonic, names, insn, operands):
    registers = ", ".join(operand for name, operand in zip(names, operands) if name in ("Rt", "Rt2", "Ft", "Ft2"))
    if names[-1] == "ADDR_PCREL19":
        return f"{registers} = memory[{operands[-1]}]"

    address = insn.operands[insn.operand_count - 1]
    base, _, offset = operands[-1].strip("[]!").replace("]", "").partition(", ")
    moved = f"{base} {'-' if address.imm < 0 else '+'} {abs(address.imm)}"
    if address.mode in (PRE_INDEX, POST_INDEX):
        place = base
    elif address.mode == REG_OFFSET:
        place = f"{base} + {expression(offset)}"
    else:
        place = moved if address.imm else base

    if mnemonic.startswith("ld"):
        access = f"{registers} = memory[{place}]"
    else:
        access = f"memory[{place}] = {registers}"

    if address.mode == PRE_INDEX:
        return f"{base} = {moved}, then {access}"
    if address.mode == POST_INDEX:
        return f"{access}, then {base} = {moved}"
    return access


def describe(insn, names, operands):
    """Summary and formula of insn."""
    mnemonic = insn.op.contents.mnemonic.decode()
    if mnemonic not in SUMMARIES:
        width = next(operand.width for name, operand in zip(names, insn.operands) if name in ("Rt", "Ft"))
        return describeMemory(mnemonic, width), memoryFormula(mnemonic, names, insn, operands)

    summary, formula = SUMMARIES[mnemonic]
    if formula:
        condition = CONDITIONS[insn.cond].partition(":")[0] if insn.cond >= 0 else ""
        formula = formula.format(*map(expression, operands), cond=condition, next=f"{insn.address + 4:x}")
    return summary, formula


def explainUnknown(raw):
    summary = "Not an instruction Unarm knows. Could be data between two functions."
    part = Part("opcode", "unknown", "Unknown instruction", summary, list(range(31, -1, -1)), (0, 5))
    return Explanation(f".inst 0x{raw:08x}", ".inst #word", summary, None, [part])


def explain(row):
    """Everything the panel shows about an instruction."""
    insn = Insn()
    if lib.a64_decode_insn(row.raw, row.address, insn):
        return explainUnknown(row.raw)

    op = insn.op.contents
    names = [name for name in op.operands.decode().split(",") if name]
    lines = readOperands(insn)
    text = lines[-1]
    operands = [after[len(before):].lstrip(", ") for before, after in zip(lines, lines[1:])]
    if op.mnemonic == b"ret":
        # x30 is not written, but the formula needs it
        operands = [f"x{insn.operands[0].reg}"]
    summary, formula = describe(insn, names, operands)

    parts = [makePart(field, insn, None, text, len(text)) for field in sizeFields(op)]
    if insn.cond >= 0:
        parts.append(makePart(CONDITION, insn, None, text, 2))
    for name, operand, before in zip(names, insn.operands, lines):
        for field in fieldsOf(insn, name):
            parts.append(makePart(field, insn, operand, text, len(before)))

    used = {bit for part in parts for bit in part.bits}
    free = [bit for bit in range(31, -1, -1) if bit not in used]
    fixed = [bit for bit in free if op.mask >> bit & 1]
    unused = [bit for bit in free if not op.mask >> bit & 1]

    # b.eq: the opcode part is only "b", eq has its own part
    end = 2 if insn.cond >= 0 else len(lines[0])
    mnemonic = text[:end].strip(".")
    parts.insert(0, Part("opcode", "opcode", f"{mnemonic}: the instruction itself",
                         f"Fixed bits. The CPU recognizes {mnemonic} by them.", fixed, (0, end)))
    if unused:
        parts.append(Part("unused", "unused", "Unused bits", f"{mnemonic} ignores these.", unused, None))
    return Explanation(text, syntaxOf(insn, names), summary, formula, parts)
