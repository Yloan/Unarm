import re

SUMMARIES = {
    "adc": ("Add with carry: both registers plus the C flag.", "{0} = {1} + {2} + C"),
    "adcs": ("Add with carry (both registers plus the C flag). Also sets the flags.", "{0} = {1} + {2} + C"),
    "sbc": ("Subtract with carry. Takes off 1 more if C is 0.", "{0} = {1} - {2} - (1 - C)"),
    "sbcs": ("Subtract with carry, so 1 more is taken off if C is 0. Also sets the flags.", "{0} = {1} - {2} - (1 - C)"),
    "add": ("Plain addition.", "{0} = {1} + {2}"),
    "adds": ("Addition that also sets the flags (N, Z, C, V).", "{0} = {1} + {2}"),
    "sub": ("Plain subtraction.", "{0} = {1} - {2}"),
    "subs": ("Subtraction that also sets the flags (N, Z, C, V). When the result goes to the zero register, it's a cmp.", "{0} = {1} - {2}"),

    "and": ("Bitwise AND. Mostly used to mask bits.", "{0} = {1} & {2}"),
    "ands": ("Bitwise AND that also sets the flags. With the zero register as destination, it's a tst.", "{0} = {1} & {2}"),
    "bic": ("Bit clear: every bit set in the second value is cleared in the first.", "{0} = {1} & ~{2}"),
    "bics": ("Bit clear (the bits set in the second value are cleared in the first), and sets the flags.", "{0} = {1} & ~{2}"),
    "orr": ("Bitwise OR. If the first source is the zero register, it's just a mov.", "{0} = {1} | {2}"),
    "orn": ("OR with the second value inverted.", "{0} = {1} | ~{2}"),
    "eor": ("Exclusive OR: a bit is 1 when the two sources differ.", "{0} = {1} ^ {2}"),
    "eon": ("Exclusive OR with the second value inverted.", "{0} = {1} ^ ~{2}"),

    "movz": ("Loads a 16-bit value. The rest of the register goes to 0.", "{0} = {1}"),
    "movn": ("Loads a 16-bit value, inverted. Handy for small negative numbers.", "{0} = ~({1})"),
    "movk": ("Overwrites 16 bits of the register, the others stay. Often comes after a movz to build a bigger constant.", "16 bits of {0} = {1}"),
    "adr": ("Gets the address of something nearby (1 MB away at most).", "{0} = {1}"),
    "adrp": ("Gets the address of a 4 KB page. The offset inside the page usually comes from the add or ldr right after.", "{0} = {1}"),

    "sbfm": ("Signed bitfield move. You rarely see it under this name: asr, sxtb, sxth and sxtw are all sbfm.", None),
    "ubfm": ("Unsigned bitfield move, the rest is filled with 0. This is what lsl, lsr, uxtb and ubfx really are.", None),
    "bfm": ("Copies a few bits into a register without touching the others.", None),
    "extr": ("Puts two registers end to end and takes one register's worth of bits out of the middle.", "{0} = ({1}:{2}) >> {3}"),
    "lslv": ("Left shift, by the amount in a register.", "{0} = {1} << {2}"),
    "lsrv": ("Right shift by a register. Zeros come in on the left.", "{0} = {1} >> {2}"),
    "asrv": ("Right shift by a register, but the sign is kept.", "{0} = {1} >> {2}, signed"),
    "rorv": ("Rotates right. Bits that fall off one end come back at the other.", "{0} = {1} ror {2}"),
    "rbit": ("Flips the bit order, last bit first.", None),
    "rev": ("Flips the byte order. That's the little/big endian swap.", None),
    "rev16": ("Swaps the two bytes in every 16-bit half.", None),
    "rev32": ("Flips the byte order inside each 32-bit word.", None),
    "clz": ("Count leading zeros: how many 0s before the first 1.", None),
    "cls": ("Count leading sign bits, i.e. how many bits after the sign bit are the same as it.", None),

    "udiv": ("Unsigned division. Dividing by 0 gives 0, there's no exception.", "{0} = {1} / {2}"),
    "sdiv": ("Signed division, rounded toward 0. Dividing by 0 just gives 0.", "{0} = {1} / {2}"),
    "madd": ("Multiply, then add. A plain mul is a madd with the zero register.", "{0} = {1} * {2} + {3}"),
    "msub": ("Multiplies, then subtracts that from the third register. After a division, this is how you get the remainder.", "{0} = {3} - {1} * {2}"),
    "smaddl": ("Multiply-add, from two signed 32-bit registers to a 64-bit result.", "{0} = {1} * {2} + {3}"),
    "smsubl": ("Multiply-subtract: two signed 32-bit registers, 64-bit result.", "{0} = {3} - {1} * {2}"),
    "umaddl": ("Multiply-add, from two unsigned 32-bit registers to a 64-bit result.", "{0} = {1} * {2} + {3}"),
    "umsubl": ("Multiply-subtract: two unsigned 32-bit registers, 64-bit result.", "{0} = {3} - {1} * {2}"),
    "smulh": ("Top half of a signed 64 x 64 multiplication.", "{0} = ({1} * {2}) >> 64"),
    "umulh": ("Top half of an unsigned 64 x 64 multiplication.", "{0} = ({1} * {2}) >> 64"),

    "b": ("Jump, no condition.", "go to {0}"),
    "b.c": ("Jumps if the condition holds. If not, execution falls through to the next instruction.", "if {cond}, go to {0}"),
    "bl": ("Function call. The return address goes in x30.", "x30 = {next}, go to {0}"),
    "br": ("Jumps to the address in a register. Typical of switch tables.", "go to {0}"),
    "blr": ("Calls a function through a pointer: the address is in a register.", "x30 = {next}, go to {0}"),
    "ret": ("Return. Goes back to the address in x30 unless another register is given.", "go to {0}"),
    "eret": ("Return from an exception. Kernel code only.", None),
    "drps": ("Leaves debug state. You won't see this one outside of a debugger.", None),
    "cbz": ("Jumps if the register is 0. The flags aren't used.", "if {0} == 0, go to {1}"),
    "cbnz": ("Jumps if the register isn't 0, without using the flags.", "if {0} != 0, go to {1}"),
    "tbz": ("Tests one bit, jumps if it's 0.", "if bit {1} of {0} == 0, go to {2}"),
    "tbnz": ("Tests one bit, jumps if it's 1.", "if bit {1} of {0} == 1, go to {2}"),

    "ccmp": ("Conditional compare. If the condition is false nothing is compared, and the flags take the value given in the instruction. Compilers use it for && and ||.", "if {3}, flags of {0} - {1}, else flags = {2}"),
    "ccmn": ("Conditional compare with the second value negated. If the condition is false, the flags take the value given in the instruction.", "if {3}, flags of {0} + {1}, else flags = {2}"),
    "csel": ("Picks one of two registers. It's the ?: of C, without a jump.", "{0} = {1} if {3}, else {2}"),
    "csinc": ("Picks the first register, or the second one plus 1. cset is made with it.", "{0} = {1} if {3}, else {2} + 1"),
    "csinv": ("Picks the first register, or the second one inverted.", "{0} = {1} if {3}, else ~{2}"),
    "csneg": ("Picks the first register or the negated second one. Useful for an absolute value.", "{0} = {1} if {3}, else -{2}"),

    "svc": ("System call.", None),
    "hvc": ("Call to the hypervisor.", None),
    "smc": ("Call to the secure monitor.", None),
    "brk": ("Software breakpoint. Also what compilers put where the code should never go.", None),
    "hlt": ("Stops the core for an external debugger.", None),
    "udf": ("Permanently undefined. Running it always faults.", None),
    "dcps1": ("Debug state only: switch to EL1.", None),
    "dcps2": ("Debug state only: switch to EL2.", None),
    "dcps3": ("Debug state only: switch to EL3.", None),

    "msr": ("Write to a system register.", None),
    "mrs": ("Read from a system register.", None),
    "sys": ("System operation, for example on the caches or on address translation.", None),
    "sysl": ("System operation that returns a result.", None),
    "ic": ("Throws away instruction cache entries.", None),
    "tlbi": ("Throws away cached address translations (the TLB).", None),
    "hint": ("Hint for the CPU. If it doesn't know the number it does nothing, and 0 is nop.", None),
    "bti": ("Landing pad for indirect jumps. With BTI on, an indirect jump that lands anywhere else faults.", None),
    "dgh": ("Asks the CPU not to merge the memory accesses before it with the ones after.", None),
    "clrex": ("Drops the exclusive access taken by a ldxr.", None),
    "dsb": ("Barrier: waits for the earlier memory accesses to finish.", None),
    "dmb": ("Memory barrier. Accesses before it stay before, accesses after it stay after. Doesn't wait like dsb.", None),
    "isb": ("Flushes the pipeline, so what follows is fetched again. Needed after changing some system registers.", None),
    "prfm": ("Prefetch: this memory will be needed soon.", None),
    "prfum": ("Prefetch, with an offset in bytes.", None),
    "rprfm": ("Prefetch for a whole range of memory.", None),
}

# ld/st, access, register or pair, signed, size: "ldursb" = ld u r s b
MEMORY = re.compile(r"(ld|st)(ax|lx|x|a|l|u|t|n)?([rp])(s?)([bhw]?)")

ACCESS = {
    None: "",
    "u": " The offset is in bytes, so it doesn't need to be a multiple of the size.",
    "t": " Checked with user rights, even from the kernel.",
    "n": " Non-temporal: tells the cache not to bother keeping it.",
    "x": " Exclusive, this is how locks and atomics are built.",
    "a": " Acquire: later accesses can't move before it.",
    "l": " Release: earlier accesses can't move after it.",
    "ax": " Exclusive, with acquire: later accesses can't move before it.",
    "lx": " Exclusive, with release: earlier accesses can't move after it.",
}


def describeMemory(mnemonic, width):
    way, access, count, signed, size = MEMORY.fullmatch(mnemonic).groups()
    octets = {"b": 1, "h": 2, "w": 4}.get(size, width // 8)
    moved = f"{octets} bytes" if octets > 1 else f"{octets} byte"
    if count == "p":
        moved = f"two registers of {moved}"

    if way == "st":
        return f"Stores {moved} in memory.{ACCESS[access]}"
    if signed:
        moved += " from memory, sign-extended"
    else:
        moved += " from memory"
    return f"Loads {moved}.{ACCESS[access]}"
