from collections import namedtuple

from .native import OFFSET, PRE_INDEX, POST_INDEX

# token: which word(s) of the operand text the field gives, None if it does not show
Field = namedtuple("Field", "kind name role ranges token note")


def register(name, role, high, low, token=0):
    return Field("register", name, role, [(high, low)], token, "{register}")


def immediate(name, role, high, low, note, token=0):
    return Field("immediate", name, role, [(high, low)], token, note)


BASE = register("Rn", "base register", 9, 5)
LABEL = "Distance from here, in instructions: {signed} x 4 = {distance} bytes, which lands on {text}."
UNNAMED = "{n}. Unarm has no name for it yet, hence the question mark."

RD = register("Rd", "destination register", 4, 0)
RN = register("Rn", "first source register", 9, 5)
RM = register("Rm", "second source register", 20, 16)
CRN = immediate("CRn", "operation number, part 2", 15, 12, UNNAMED)
CRM = immediate("CRm", "operation number, part 3", 11, 8, UNNAMED)
OP1 = immediate("op1", "operation number, part 1", 18, 16, UNNAMED)
OP2 = immediate("op2", "operation number, part 4", 7, 5, UNNAMED)
BARRIER = immediate("CRm", "barrier type", 11, 8, UNNAMED)

SF = Field("option", "sf", "size of the registers", [(31, 31)], None,
           "0 for w registers (32 bits), 1 for x (64 bits). Here {n}.")
Q = Field("option", "size", "size of the register", [(30, 30)], None,
          "0 for a w register (32 bits), 1 for x (64 bits). Here {n}.")
LDS = Field("option", "opc", "size of the register", [(22, 22)], None,
            "1 for a w register (32 bits), 0 for x (64 bits). Here {n}.")
N = Field("option", "N", "size of the bit field", [(22, 22)], None,
          "Always the same as sf. Here {n}.")
CONDITION = Field("option", "cond", "condition", [(3, 0)], 0, "{condition}")
FP_SIZE = Field("option", "size", "size of the register", [(31, 30), (23, 23)], None,
                "b, h, s, d or q register: 8, 16, 32, 64 or 128 bits. Here {width}.")
FP_PAIR_SIZE = FP_SIZE._replace(ranges=[(31, 30)],
                                note="s, d or q registers: 32, 64 or 128 bits. Here {width}.")
UNSCALED_MODE = "01 is post-index: the base moves after the access. 11 is pre-index, written with a !: it moves before."
PAIR_MODE = UNSCALED_MODE + " With 10 it doesn't move."

FIELDS = {
    "Rd": [RD],
    "Rd_SP": [RD],
    "Rn": [RN],
    "Rn_SP": [RN],
    "Rm": [RM],
    "Rt": [register("Rt", "{transfer}", 4, 0)],
    "Rt2": [register("Rt2", "second register", 14, 10)],
    "Rt_SYS": [register("Rt", "{transfer}", 4, 0)],
    "Rs": [Field("register", "Rs", "status register", [(20, 16)], 0,
                 "{register} Gets 0 if the store went through, 1 if it has to be retried.")],
    "Ra": [register("Ra", "third source register", 14, 10)],
    "Ft": [register("Rt", "{transfer}", 4, 0)],
    "Ft2": [register("Rt2", "second register", 14, 10)],

    "Rm_SFT": [
        RM,
        Field("option", "shift", "type of shift", [(23, 22)], 1,
              "How Rm is shifted first: 00 lsl, 01 lsr, 10 asr (keeps the sign), 11 ror."),
        immediate("imm6", "shift amount", 15, 10, "Shifts Rm by {n}.", 2),
    ],
    "Rm_EXT": [
        RM,
        Field("option", "option", "extension of Rm", [(15, 13)], 1,
              "Only the low part of Rm is used, then extended. uxt fills with 0 and sxt copies the sign; the last letter is the size kept (b 8, h 16, w 32, x 64)."),
        immediate("imm3", "shift amount", 12, 10, "Then shifts it left by {n}.", 2),
    ],

    "AIMM": [
        immediate("imm12", "immediate value", 21, 10,
                  "{n}. 12 bits, so 4095 at most."),
        Field("option", "shift", "shift of the value", [(23, 22)], (1, 2),
              "With 01, imm12 is shifted left by 12, i.e. multiplied by 4096. 00 leaves it alone."),
    ],
    "HALF": [
        immediate("imm16", "immediate value", 20, 5,
                  "{n}. 16 bits, so 65535 at most."),
        Field("option", "hw", "position of the value", [(22, 21)], (1, 2),
              "Where imm16 goes in the register: shifted left by {n} x 16."),
    ],
    "LIMM": [
        Field("immediate", "bitmask", "repeated pattern of bits", [(22, 22), (21, 16), (15, 10)], 0,
              "N, immr and imms packed together. They describe a run of 1s, rotated, then repeated across the register. This one gives {text}."),
    ],
    "IMMR": [immediate("immr", "rotation", 21, 16, "Rotates the source right by {n}.")],
    "IMMS": [immediate("imms", "bit position", 15, 10, "{imms}")],
    "EXCEPTION": [immediate("imm16", "number for the handler", 20, 5,
                            "{n}. The CPU does nothing with it, it's for the handler.")],
    "UNDEFINED": [immediate("imm16", "ignored value", 15, 0, "{n}, ignored by the CPU.")],
    "UIMM7": [immediate("imm7", "hint number", 11, 5,
                        "{n}. The usual ones: 0 nop, 1 yield, 2 wfe, 3 wfi, 4 sev, 5 sevl, 25 paciasp, 29 autiasp.")],
    "CCMP_IMM": [immediate("imm5", "value to compare", 20, 16, "{n}, 31 at most.")],
    "NZCV": [immediate("nzcv", "flags if the condition is false", 3, 0,
                       "{bits}, in the order N Z C V.")],
    "BIT_NUM": [Field("immediate", "bit", "number of the tested bit", [(31, 31), (23, 19)], 0,
                      "Bit {n}, counting from the right. The number is split in two in the encoding.")],
    "COND": [CONDITION._replace(ranges=[(15, 12)])],

    "ADDR_PCREL26": [immediate("imm26", "target address", 25, 0, LABEL)],
    "ADDR_PCREL19": [immediate("imm19", "target address", 23, 5, LABEL)],
    "ADDR_PCREL14": [immediate("imm14", "target address", 18, 5, LABEL)],
    "ADDR_PCREL21": [Field("immediate", "imm21", "address", [(23, 5), (30, 29)], 0,
                           "{signed} bytes from here, so {text}. Split in two in the encoding.")],
    "ADDR_ADRP": [Field("immediate", "imm21", "address of a page", [(23, 5), (30, 29)], 0,
                        "{signed} pages of 4 KB from the current one, so {text}. Split in two in the encoding.")],

    "ADDR_SIMPLE": [BASE],
    "ADDR_UIMM12": [
        BASE,
        immediate("imm12", "offset", 21, 10,
                  "{value}, in bytes. The field holds {n} because it counts in units of the access size.", 1),
    ],
    "ADDR_SIMM9": [
        BASE,
        immediate("imm9", "offset", 20, 12, "{value}, in bytes. It can be negative.", 1),
    ],
    "ADDR_SIMM7": [
        BASE,
        immediate("imm7", "offset", 21, 15,
                  "{value}, in bytes. The field holds {signed} because it counts in registers.", 1),
    ],
    "ADDR_REGOFF": [
        BASE,
        register("Rm", "offset register", 20, 16, 1),
        Field("option", "option", "extension of Rm", [(15, 13)], 2,
              "How Rm is read: 011 is the full x register (lsl), 010 uxtw, 110 sxtw, 111 sxtx."),
        Field("option", "S", "scale of Rm", [(12, 12)], 3,
              "If 1, Rm is scaled by the access size, like an array index. If 0, it's in bytes. Here {n}."),
    ],

    "PRFOP": [immediate("prfop", "type of prefetch", 4, 0, UNNAMED)],
    "RPRFMOP": [Field("immediate", "rprfop", "type of prefetch", [(15, 15), (13, 12), (2, 0)], 0, UNNAMED)],
    "SIMD_ADDR_SIMPLE": [BASE._replace(token=None)],
    "SYSREG": [immediate("sysreg", "system register", 20, 5, UNNAMED)],
    "SYSREG_IC": [immediate("op", "cache operation", 18, 5, UNNAMED)],
    "SYSREG_TLBI": [immediate("op", "cache operation", 18, 5, UNNAMED)],
    "BARRIER": [BARRIER],
    "BARRIER_ISB": [BARRIER],
    "BTI_TARGET": [immediate("target", "allowed jumps", 7, 6, UNNAMED)],
    "PSTATEFIELD": [Field("immediate", "field", "processor state field", [(18, 16), (7, 5)], 0, UNNAMED)],
    "UIMM4": [immediate("CRm", "value", 11, 8, UNNAMED)],
    "UIMM3_OP1": [OP1],
    "UIMM3_OP2": [OP2],
    "CRn": [CRN],
    "CRm": [CRM],
}

SYNTAX = {
    "Rm_SFT": "Rm{, shift #imm6}",
    "Rm_EXT": "Rm, option{ #imm3}",
    "AIMM": "#imm12{, shift}",
    "HALF": "#imm16{, hw}",
    "ADDR_SIMPLE": "[Rn]",
    "ADDR_UIMM12": "[Rn{, #imm12}]",
    "ADDR_REGOFF": "[Rn, Rm{, option #S}]",
    "SIMD_ADDR_SIMPLE": "[Rn]",
}

INDEXED = {OFFSET: "[Rn{{, #{0}}}]", PRE_INDEX: "[Rn, #{0}]!", POST_INDEX: "[Rn], #{0}"}

CONDITIONS = (
    "eq: equal (Z = 1).", "ne: not equal (Z = 0).",
    "cs: carry set, unsigned greater or equal (C = 1).", "cc: carry clear, unsigned lower (C = 0).",
    "mi: negative (N = 1).", "pl: positive or zero (N = 0).",
    "vs: signed overflow (V = 1).", "vc: no signed overflow (V = 0).",
    "hi: unsigned greater (C = 1 and Z = 0).", "ls: unsigned lower or equal (C = 0 or Z = 1).",
    "ge: signed greater or equal (N = V).", "lt: signed lower (N != V).",
    "gt: signed greater (Z = 0 and N = V).", "le: signed lower or equal (Z = 1 or N != V).",
    "al: always.", "nv: always.",
)
