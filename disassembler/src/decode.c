#include "aarch64.h"
#include "bits.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool has_flag(const a64_opcode *op, const char *flag) {
    size_t len_flag = strlen(flag);
    const char *flags = op->flags;

    while (*flags) {
        size_t len = strcspn(flags, ",");
        bool same_len = len == len_flag;
        if (same_len && strncmp(flags, flag, len) == 0)
            return true;
        flags += len;
        if (*flags)
            flags++;
    }
    return false;
}

static bool start_with(const char *s, const char *start) {
    return strncmp(s, start, strlen(start)) == 0;
}

static bool is_pair(const a64_opcode *op) {
    return start_with(op->iclass, "ldstpair") || strcmp(op->iclass, "ldstnapair_offs") == 0;
}

static bool is_long_multiply(const a64_opcode *op) {
    size_t len_mne = strlen(op->mnemonic);
    return strcmp(op->iclass, "dp_3src") == 0 && op->mnemonic[len_mne - 1] == 'l';
}

/* 32 or 64, for the operand `name`. */
static uint8_t gpr_width(const char *name, const a64_opcode *op, uint32_t raw) {
    size_t len_mne = strlen(op->mnemonic);
    char last = len_mne ? op->mnemonic[len_mne - 1] : '\0';

    if (strcmp(name, "Rs") == 0 && strcmp(op->iclass, "ldstexcl") == 0)
        return 32;

    if (is_long_multiply(op) && (strcmp(name, "Rn") == 0 || strcmp(name, "Rm") == 0))
        return 32;

    if (has_flag(op, "F_SF"))
        return bits(raw, 31, 31) ? 64 : 32;

    if (has_flag(op, "F_GPRSIZE_IN_Q"))
        return bits(raw, 30, 30) ? 64 : 32;

    if (has_flag(op, "F_LDS_SIZE"))
        return bits(raw, 22, 22) ? 32 : 64;

    if (strcmp(op->iclass, "testbranch") == 0 || strcmp(op->iclass, "dp_1src") == 0)
        return bits(raw, 31, 31) ? 64 : 32;

    if (start_with(op->iclass, "ldst") && (last == 'b' || last == 'h'))
        return 32;

    return 64;
}

/* Width of Ft / Ft2, 0 if reserved. */
static uint8_t fp_width(const a64_opcode *op, uint32_t raw) {
    uint32_t size = bits(raw, 31, 30);

    if (is_pair(op) || strcmp(op->iclass, "loadlit") == 0)
        return size == 3 ? 0 : (uint8_t)(32u << size);

    if (size == 0 && bits(raw, 23, 23))
        return 128;

    return (uint8_t)(8u << size);
}

/* log2 of the number of bytes accessed. */
static unsigned access_scale(const a64_opcode *op, uint32_t raw) {
    if (start_with(op->operands, "Ft")) {
        unsigned scale = 0;
        for (uint8_t bytes = fp_width(op, raw) / 8; bytes > 1; bytes /= 2)
            scale++;
        return scale;
    }

    if (is_pair(op))
        return 2 + bits(raw, 31, 31);

    return bits(raw, 31, 30);
}

static uint64_t low_ones(unsigned count) {
    return count >= 64 ? UINT64_MAX : (1ULL << count) - 1;
}

static uint64_t rotate_right(uint64_t elem, unsigned r, unsigned esize) {
    if (r == 0)
        return elem;
    return ((elem >> r) | (elem << (esize - r))) & low_ones(esize);
}

/* Expand N:immr:imms, return false if reserved. */
static bool decode_bit_masks(uint32_t n, uint32_t immr, uint32_t imms, unsigned regsize,
                             uint64_t *out) {
    uint32_t size_bits = (n << 6) | (~imms & 0x3f);
    if (size_bits == 0)
        return false;

    unsigned len = 0;
    while (size_bits >>= 1)
        len++;

    unsigned esize = 1u << len;
    if (esize > regsize)
        return false;

    uint32_t levels = esize - 1;
    uint32_t s = imms & levels;
    uint32_t r = immr & levels;
    if (s == levels)
        return false;

    uint64_t elem = rotate_right(low_ones(s + 1), r, esize);

    *out = 0;
    for (unsigned shift = 0; shift < regsize; shift += esize)
        *out |= elem << shift;

    return true;
}

/* decode_*: return false if `name` is not theirs. */

static bool decode_register(const char *name, const a64_opcode *op, uint32_t raw,
                            a64_operand *out) {
    if (strcmp(name, "Ft") == 0 || strcmp(name, "Ft2") == 0) {
        out->kind = A64_OP_FPREG;
        out->reg = strcmp(name, "Ft") == 0 ? bits(raw, 4, 0) : bits(raw, 14, 10);
        out->width = fp_width(op, raw);
        return out->width != 0;
    }

    if (strcmp(name, "Rd") == 0 || strcmp(name, "Rt") == 0 || strcmp(name, "Rd_SP") == 0)
        out->reg = bits(raw, 4, 0);
    else if (strcmp(name, "Rn") == 0 || strcmp(name, "Rn_SP") == 0)
        out->reg = bits(raw, 9, 5);
    else if (strcmp(name, "Rm") == 0 || strcmp(name, "Rs") == 0)
        out->reg = bits(raw, 20, 16);
    else if (strcmp(name, "Ra") == 0 || strcmp(name, "Rt2") == 0)
        out->reg = bits(raw, 14, 10);
    else
        return false;

    out->kind = A64_OP_REG;
    out->width = gpr_width(name, op, raw);
    out->is_sp = strcmp(name, "Rd_SP") == 0 || strcmp(name, "Rn_SP") == 0;
    return true;
}

static bool decode_modified_register(const char *name, const a64_opcode *op, uint32_t raw,
                                     a64_operand *out) {
    if (strcmp(name, "Rm_SFT") == 0) {
        out->kind = A64_OP_SHIFTED_REG;
        out->width = gpr_width(name, op, raw);
        out->shift = (a64_shift)(A64_SHIFT_LSL + bits(raw, 23, 22));
        out->shift_amount = bits(raw, 15, 10);
    } else if (strcmp(name, "Rm_EXT") == 0) {
        uint32_t option = bits(raw, 15, 13);
        out->kind = A64_OP_EXTENDED_REG;
        out->width = (option & 3) == 3 && bits(raw, 31, 31) ? 64 : 32;
        out->shift = (a64_shift)(A64_EXTEND_UXTB + option);
        out->shift_amount = bits(raw, 12, 10);
    } else {
        return false;
    }

    out->reg = bits(raw, 20, 16);
    return true;
}

static bool decode_immediate(const char *name, uint32_t raw, a64_operand *out) {
    if (strcmp(name, "AIMM") == 0) {
        out->imm = bits(raw, 21, 10);
        out->shift_amount = bits(raw, 22, 22) ? 12 : 0;
    } else if (strcmp(name, "HALF") == 0) {
        out->imm = bits(raw, 20, 5);
        out->shift_amount = bits(raw, 22, 21) * 16;
    } else if (strcmp(name, "LIMM") == 0) {
        uint64_t value;
        if (!decode_bit_masks(bits(raw, 22, 22), bits(raw, 21, 16), bits(raw, 15, 10),
                              bits(raw, 31, 31) ? 64 : 32, &value))
            return false;
        out->imm = (int64_t)value;
    } else if (strcmp(name, "IMMR") == 0) {
        out->imm = bits(raw, 21, 16);
    } else if (strcmp(name, "IMMS") == 0) {
        out->imm = bits(raw, 15, 10);
    } else if (strcmp(name, "EXCEPTION") == 0) {
        out->imm = bits(raw, 20, 5);
    } else if (strcmp(name, "UNDEFINED") == 0) {
        out->imm = bits(raw, 15, 0);
    } else if (strcmp(name, "UIMM7") == 0) {
        out->imm = bits(raw, 11, 5);
    } else if (strcmp(name, "CCMP_IMM") == 0) {
        out->imm = bits(raw, 20, 16);
    } else if (strcmp(name, "NZCV") == 0) {
        out->imm = bits(raw, 3, 0);
    } else if (strcmp(name, "BIT_NUM") == 0) {
        out->imm = (bits(raw, 31, 31) << 5) | bits(raw, 23, 19);
    } else {
        return false;
    }

    out->kind = A64_OP_IMM;
    return true;
}

static bool decode_target(const char *name, uint32_t raw, uint64_t address, a64_operand *out) {
    uint32_t imm21 = (bits(raw, 23, 5) << 2) | bits(raw, 30, 29);
    int64_t offset;

    if (strcmp(name, "ADDR_PCREL26") == 0) {
        offset = sign_extend(bits(raw, 25, 0), 26) * 4;
    } else if (strcmp(name, "ADDR_PCREL19") == 0) {
        offset = sign_extend(bits(raw, 23, 5), 19) * 4;
    } else if (strcmp(name, "ADDR_PCREL14") == 0) {
        offset = sign_extend(bits(raw, 18, 5), 14) * 4;
    } else if (strcmp(name, "ADDR_PCREL21") == 0) {
        offset = sign_extend(imm21, 21);
    } else if (strcmp(name, "ADDR_ADRP") == 0) {
        address &= ~0xfffULL;
        offset = sign_extend(imm21, 21) * 4096;
    } else {
        return false;
    }

    out->kind = A64_OP_TARGET;
    out->imm = (int64_t)(address + (uint64_t)offset);
    return true;
}

static a64_addr_mode index_mode(uint32_t field) {
    if (field == 1)
        return A64_ADDR_POST_INDEX;
    if (field == 3)
        return A64_ADDR_PRE_INDEX;
    return A64_ADDR_OFFSET;
}

static bool decode_memory(const char *name, const a64_opcode *op, uint32_t raw, a64_operand *out) {
    if (strcmp(name, "ADDR_SIMPLE") == 0) {
        out->mode = A64_ADDR_OFFSET;
    } else if (strcmp(name, "ADDR_UIMM12") == 0) {
        out->mode = A64_ADDR_OFFSET;
        out->imm = (int64_t)bits(raw, 21, 10) << access_scale(op, raw);
    } else if (strcmp(name, "ADDR_SIMM9") == 0) {
        out->mode = index_mode(bits(raw, 11, 10));
        out->imm = sign_extend(bits(raw, 20, 12), 9);
    } else if (strcmp(name, "ADDR_SIMM7") == 0) {
        out->mode = index_mode(bits(raw, 24, 23));
        out->imm = sign_extend(bits(raw, 21, 15), 7) * (1 << access_scale(op, raw));
    } else if (strcmp(name, "ADDR_REGOFF") == 0) {
        uint32_t option = bits(raw, 15, 13);
        out->mode = A64_ADDR_REG_OFFSET;
        out->index = bits(raw, 20, 16);
        out->width = (option & 1) ? 64 : 32;
        out->shift = option == 3 ? A64_SHIFT_LSL : (a64_shift)(A64_EXTEND_UXTB + option);
        out->shift_amount = bits(raw, 12, 12) ? access_scale(op, raw) : 0;
    } else {
        return false;
    }

    out->kind = A64_OP_MEM;
    out->reg = bits(raw, 9, 5);
    out->is_sp = true;
    return true;
}

/* Fill *out, return -1 if `name` is unknown. */
int a64_decode_operand(const char *name, const a64_opcode *op, uint32_t raw, uint64_t address,
                       a64_operand *out) {
    if (!out)
        return -1;
    memset(out, 0, sizeof(*out));

    out->kind = A64_OP_RAW;
    if (!name || !op)
        return -1;

    if (strcmp(name, "COND") == 0) {
        out->kind = A64_OP_COND;
        out->imm = bits(raw, 15, 12);
        return 0;
    }

    if (decode_register(name, op, raw, out) || decode_modified_register(name, op, raw, out) ||
        decode_immediate(name, raw, out) || decode_target(name, raw, address, out) ||
        decode_memory(name, op, raw, out))
        return 0;

    out->kind = A64_OP_RAW;
    return -1;
}

const a64_opcode *a64_find_opcode(uint32_t insn) {
    for (size_t i = 0; i < a64_table_len; i++)
        if ((insn & a64_table[i].mask) == a64_table[i].opcode)
            return &a64_table[i];
    return NULL;
}

/* Fill *out, return -1 if unknown. */
int a64_decode_insn(uint32_t raw, uint64_t address, a64_insn *out) {
    if (!out)
        return -1;

    memset(out, 0, sizeof(*out));
    out->address = address;
    out->raw = raw;
    out->cond = -1;

    const a64_opcode *op = a64_find_opcode(raw);
    if (!op)
        return -1;
    out->op = op;

    if (has_flag(op, "F_COND"))
        out->cond = (int8_t)bits(raw, 3, 0);

    const char *names = op->operands;
    while (*names && out->operand_count < A64_MAX_OPERANDS) {
        char name[24];
        int len = (int)strcspn(names, ",");
        snprintf(name, sizeof(name), "%.*s", len, names);
        a64_decode_operand(name, op, raw, address, &out->operands[out->operand_count++]);

        names += len;
        if (*names)
            names++;
    }
    return 0;
}

static uint32_t read_unaligned_insn(const uint8_t *code) {
    uint32_t raw;
    memcpy(&raw, code, sizeof(raw));
    return raw;
}

/* Decode an executable section, NULL if invalid. */
a64_insn *a64_decode_section(const elf_file *elf, const elf_section_header *section,
                             size_t *count) {
    if (!count)
        return NULL;
    *count = 0;

    if (!elf || !section || !(section->sh_flags & SHF_EXECINSTR))
        return NULL;
    if (section->sh_type == SHT_NOBITS)
        return NULL;

    size_t size = elf->buf->size;
    if (section->sh_offset > size || section->sh_size > size - section->sh_offset)
        return NULL;

    size_t n_insn = section->sh_size / 4;
    if (n_insn == 0)
        return NULL;

    a64_insn *insns = calloc(n_insn, sizeof(a64_insn));
    if (!insns)
        return NULL;

    const uint8_t *code = elf->buf->mem + section->sh_offset;
    for (size_t n = 0; n < n_insn; n++) {
        uint32_t raw = read_unaligned_insn(code + n * 4);
        a64_decode_insn(raw, section->sh_addr + n * 4, &insns[n]);
    }

    *count = n_insn;
    return insns;
}

void a64_destroy_section(a64_insn *insns) {
    free(insns);
}
