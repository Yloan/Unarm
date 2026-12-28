#include "aarch64.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *const condition_names[] = {"eq", "ne", "cs", "cc", "mi", "pl", "vs", "vc",
                                              "hi", "ls", "ge", "lt", "gt", "le", "al", "nv"};

static const char *const shift_names[] = {"lsl",  "lsr",  "asr",  "ror",  "uxtb", "uxth",
                                          "uxtw", "uxtx", "sxtb", "sxth", "sxtw", "sxtx"};

static int fmt_gpr(char *out, size_t size, uint8_t reg, uint8_t width, bool is_sp) {
    if (reg == 31 && is_sp)
        return snprintf(out, size, width == 64 ? "sp" : "wsp");
    if (reg == 31)
        return snprintf(out, size, width == 64 ? "xzr" : "wzr");
    return snprintf(out, size, "%c%u", width == 64 ? 'x' : 'w', reg);
}

static char fp_prefix(uint8_t width) {
    switch (width) {
        case 8:
            return 'b';
        case 16:
            return 'h';
        case 32:
            return 's';
        case 64:
            return 'd';
        default:
            return 'q';
    }
}

static int fmt_mem(char *out, size_t size, const a64_operand *operand) {
    char base[8];
    char index[8];
    fmt_gpr(base, sizeof(base), operand->reg, 64, true);

    switch (operand->mode) {
        case A64_ADDR_PRE_INDEX:
            return snprintf(out, size, "[%s, #%" PRId64 "]!", base, operand->imm);
        case A64_ADDR_POST_INDEX:
            return snprintf(out, size, "[%s], #%" PRId64, base, operand->imm);
        case A64_ADDR_REG_OFFSET:
            fmt_gpr(index, sizeof(index), operand->index, operand->width, false);
            if (operand->shift == A64_SHIFT_LSL && operand->shift_amount == 0)
                return snprintf(out, size, "[%s, %s]", base, index);
            if (operand->shift_amount == 0)
                return snprintf(out, size, "[%s, %s, %s]", base, index,
                                shift_names[operand->shift]);

            return snprintf(out, size, "[%s, %s, %s #%u]", base, index, shift_names[operand->shift],
                            operand->shift_amount);
        default:
            if (operand->imm == 0)
                return snprintf(out, size, "[%s]", base);
            return snprintf(out, size, "[%s, #%" PRId64 "]", base, operand->imm);
    }
}

/* objdump prints these immediates in decimal. */
static bool is_decimal_imm(const a64_insn *insn) {
    const char *iclass = insn->op->iclass;
    return strcmp(iclass, "bitfield") == 0 || strcmp(iclass, "extract") == 0 ||
           strcmp(iclass, "testbranch") == 0 || strcmp(insn->op->mnemonic, "udf") == 0;
}

static int fmt_operand(char *out, size_t size, const a64_insn *insn, size_t n) {
    const a64_operand *operand = &insn->operands[n];
    char reg[8];

    switch (operand->kind) {
        case A64_OP_REG:
            return fmt_gpr(out, size, operand->reg, operand->width, operand->is_sp);
        case A64_OP_FPREG:
            return snprintf(out, size, "%c%u", fp_prefix(operand->width), operand->reg);
        case A64_OP_IMM:
            if (is_decimal_imm(insn))
                return snprintf(out, size, "#%" PRId64, operand->imm);
            if (operand->shift_amount)
                return snprintf(out, size, "#0x%" PRIx64 ", lsl #%u", operand->imm,
                                operand->shift_amount);
            return snprintf(out, size, "#0x%" PRIx64, operand->imm);
        case A64_OP_TARGET:
            return snprintf(out, size, "%" PRIx64, (uint64_t)operand->imm);
        case A64_OP_MEM:
            return fmt_mem(out, size, operand);
        case A64_OP_SHIFTED_REG:
            fmt_gpr(reg, sizeof(reg), operand->reg, operand->width, false);
            if (operand->shift == A64_SHIFT_LSL && operand->shift_amount == 0)
                return snprintf(out, size, "%s", reg);
            return snprintf(out, size, "%s, %s #%u", reg, shift_names[operand->shift],
                            operand->shift_amount);
        case A64_OP_EXTENDED_REG:
            fmt_gpr(reg, sizeof(reg), operand->reg, operand->width, false);
            if (operand->shift_amount == 0)
                return snprintf(out, size, "%s, %s", reg, shift_names[operand->shift]);
            return snprintf(out, size, "%s, %s #%u", reg, shift_names[operand->shift],
                            operand->shift_amount);
        case A64_OP_COND:
            return snprintf(out, size, "%s", condition_names[operand->imm & 0xf]);
        default:
            return snprintf(out, size, "?");
    }
}

/* "ret x30" is written "ret". */
static bool is_default_operand(const a64_insn *insn) {
    const char *flag = strstr(insn->op->flags, "F_DEFAULT,(");
    if (!flag || insn->operand_count != 1)
        return false;

    long omitted = strtol(flag + strlen("F_DEFAULT,("), NULL, 10);
    const a64_operand *operand = &insn->operands[0];
    return (operand->kind == A64_OP_REG && operand->reg == omitted) ||
           (operand->kind == A64_OP_IMM && operand->imm == omitted);
}

/* Write "mnemonic\toperands" in out. */
void fmt_write_insn(const a64_insn *insn, char *out, size_t size) {
    if (!insn->op) {
        snprintf(out, size, ".inst\t0x%08" PRIx32 " ; undefined", insn->raw);
        return;
    }

    int len;
    if (insn->cond >= 0)
        len = snprintf(out, size, "b.%s", condition_names[insn->cond]);
    else
        len = snprintf(out, size, "%s", insn->op->mnemonic);

    if (is_default_operand(insn))
        return;

    for (size_t n = 0; n < insn->operand_count && (size_t)len < size; n++) {
        char operand[64];
        fmt_operand(operand, sizeof(operand), insn, n);
        len += snprintf(out + len, size - len, "%s%s", n == 0 ? "\t" : ", ", operand);
    }
}

void fmt_print_insn(const a64_insn *insn) {
    char line[256];
    fmt_write_insn(insn, line, sizeof(line));
    printf("%8" PRIx64 ":\t%08" PRIx32 " \t%s\n", insn->address, insn->raw, line);
}
