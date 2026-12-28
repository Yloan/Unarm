import ctypes as C
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
EXTENSION = "dylib" if sys.platform == "darwin" else "so"
lib = C.CDLL(str(RACINE / f"disassembler/build/libaarch64.{EXTENSION}"))

# a64_addr_mode
OFFSET, PRE_INDEX, POST_INDEX, REG_OFFSET = range(4)


# Same fields in the same order as aarch64.h and a64_table.h
class Operand(C.Structure):
    _fields_ = [
        ("kind", C.c_int), ("reg", C.c_uint8), ("width", C.c_uint8), ("is_sp", C.c_bool),
        ("imm", C.c_int64), ("shift", C.c_int), ("shift_amount", C.c_uint8),
        ("mode", C.c_int), ("index", C.c_uint8)
    ]


class Opcode(C.Structure):
    _fields_ = [
        ("mnemonic", C.c_char_p), ("opcode", C.c_uint32), ("mask", C.c_uint32),
        ("iclass", C.c_char_p), ("operands", C.c_char_p), ("flags", C.c_char_p)
    ]


class Insn(C.Structure):
    _fields_ = [
        ("address", C.c_uint64), ("raw", C.c_uint32), ("op", C.POINTER(Opcode)),
        ("cond", C.c_int8), ("operand_count", C.c_uint8), ("operands", Operand * 5)
    ]


lib.elf_load.argtypes = [C.c_char_p]
lib.elf_load.restype = C.c_void_p

lib.elf_destroy.argtypes = [C.c_void_p]
lib.elf_destroy.restype = None

lib.elf_find_section.argtypes = [C.c_void_p, C.c_char_p]
lib.elf_find_section.restype = C.c_void_p

lib.a64_decode_section.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(C.c_size_t)]
lib.a64_decode_section.restype = C.POINTER(Insn)

lib.a64_decode_insn.argtypes = [C.c_uint32, C.c_uint64, C.POINTER(Insn)]
lib.a64_decode_insn.restype = C.c_int

lib.a64_destroy_section.argtypes = [C.POINTER(Insn)]
lib.a64_destroy_section.restype = None

lib.fmt_write_insn.argtypes = [C.POINTER(Insn), C.c_char_p, C.c_size_t]
lib.fmt_write_insn.restype = None
