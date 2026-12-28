#ifndef AARCH64_H
#define AARCH64_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "a64_table.h"

#define ELF_HEADER_SIZE 64
#define ELF_CLASS_64    2   /* e_ident[4] */
#define ELF_DATA_LSB    1   /* e_ident[5] : little endian */
#define EM_AARCH64      183 /* e_machine */
#define SHF_EXECINSTR   0x4 /* sh_flags */
#define SHT_NOBITS      8   /* sh_type : no data in the file (.bss) */
#define SHT_STRTAB      3

#define A64_MAX_OPERANDS 5

typedef enum {
    EI_MAG0 = 0,
    EI_MAG1 = 1,
    EI_MAG2 = 2,
    EI_MAG3 = 3,
    EI_CLASS = 4,
    EI_DATA = 5,
    EI_VERSION = 6,
    EI_OSABI = 7,
    EI_ABIVERSION = 8,
    EI_PAD = 9,
    EI_NIDENT = 16
} elf_ident_index;

typedef struct {
    uint8_t e_ident[16];
    uint16_t e_type;
    uint16_t e_machine;
    uint32_t e_version;

    uint64_t e_entry;
    uint64_t e_phoff;
    uint64_t e_shoff;
    uint32_t e_flags;

    uint16_t e_ehsize;
    uint16_t e_phentsize;
    uint16_t e_phnum;
    uint16_t e_shentsize;
    uint16_t e_shnum;
    uint16_t e_shstrndx;
} elf_header;

typedef struct {
    uint32_t p_type;
    uint32_t p_flags;
    uint64_t p_offset;
    uint64_t p_vaddr;
    uint64_t p_paddr;
    uint64_t p_filesz;
    uint64_t p_memsz;
    uint64_t p_align;
} elf_program_header;

typedef struct {
    uint32_t sh_name;
    uint32_t sh_type;
    uint64_t sh_flags;
    uint64_t sh_addr;
    uint64_t sh_offset;
    uint64_t sh_size;
    uint32_t sh_link;
    uint32_t sh_info;
    uint64_t sh_addralign;
    uint64_t sh_entsize;
} elf_section_header;

typedef struct {
    uint8_t *mem;
    size_t size;
} file_buffer;

typedef struct {
    file_buffer *buf;
    elf_header *header;
    elf_section_header *sections;
} elf_file;

typedef enum {
    A64_OP_NONE,
    A64_OP_REG,          /* x0, w3, sp, xzr */
    A64_OP_FPREG,        /* b0, h1, s2, d3, q4 */
    A64_OP_IMM,          /* #0x10, #0xbeef, lsl #16 */
    A64_OP_TARGET,       /* absolute address of a branch / adr / adrp / ldr literal */
    A64_OP_MEM,          /* [x1, #8]!, [sp], #16, [x4, x5, lsl #3] */
    A64_OP_SHIFTED_REG,  /* x8, lsr #4 */
    A64_OP_EXTENDED_REG, /* w2, uxtb #2 */
    A64_OP_COND,         /* eq, ne, ge... */
    A64_OP_RAW           /* operand type not handled yet: printed "?" */
} a64_operand_kind;

typedef enum {
    A64_SHIFT_LSL,
    A64_SHIFT_LSR,
    A64_SHIFT_ASR,
    A64_SHIFT_ROR,
    A64_EXTEND_UXTB,
    A64_EXTEND_UXTH,
    A64_EXTEND_UXTW,
    A64_EXTEND_UXTX,
    A64_EXTEND_SXTB,
    A64_EXTEND_SXTH,
    A64_EXTEND_SXTW,
    A64_EXTEND_SXTX
} a64_shift;

typedef enum {
    A64_ADDR_OFFSET,     /* [x1, #8]   */
    A64_ADDR_PRE_INDEX,  /* [x1, #8]!  */
    A64_ADDR_POST_INDEX, /* [x1], #8   */
    A64_ADDR_REG_OFFSET  /* [x1, x2, lsl #3] */
} a64_addr_mode;

typedef struct {
    a64_operand_kind kind;
    uint8_t reg;          /* MEM: base register */
    uint8_t width;        /* REG: 32/64; FPREG: 8/16/32/64/128; MEM REG_OFFSET: width of index */
    bool is_sp;           /* register 31 is sp (true) or zr (false) */
    int64_t imm;          /* IMM: value; TARGET: address; MEM: offset; COND: condition code */
    a64_shift shift;      /* SHIFTED_REG, EXTENDED_REG, MEM REG_OFFSET */
    uint8_t shift_amount; /* also IMM: "lsl #12" of AIMM, "lsl #16" of HALF */
    a64_addr_mode mode;   /* MEM */
    uint8_t index;        /* MEM REG_OFFSET: index register */
} a64_operand;

typedef struct {
    uint64_t address;
    uint32_t raw;
    const a64_opcode *op; /* NULL if unknown */
    int8_t cond;          /* b.cond only, -1 otherwise */
    uint8_t operand_count;
    a64_operand operands[A64_MAX_OPERANDS];
} a64_insn;

/* file.c */
file_buffer *file_read(const char *obj_file);
void file_destroy(file_buffer *d);

/* elf.c */
int elf_check_magic(const uint8_t *obj_file, size_t size);
elf_header *elf_read_header(const uint8_t *obj_file, size_t size);
void elf_print_header(elf_header *header);
void elf_destroy_header(elf_header *header);
elf_program_header *elf_read_program_headers(elf_header *h, const uint8_t *obj, size_t size);
void elf_destroy_program_headers(elf_program_header *tables_header);
elf_section_header *elf_read_section_headers(elf_header *h, const uint8_t *obj, size_t size);
void elf_destroy_section_headers(elf_section_header *tables_header);
void elf_destroy(elf_file *elf);
elf_file *elf_load(const char *path);
const char *elf_get_string(const elf_file *elf, const elf_section_header *strtab, uint32_t offset);
const char *elf_section_name(const elf_file *elf, const elf_section_header *section);
const elf_section_header *elf_find_section(const elf_file *elf, const char *name);
void elf_print_sections(const elf_file *elf);

/* decode.c */
const a64_opcode *a64_find_opcode(uint32_t insn);
int a64_decode_operand(const char *name, const a64_opcode *op, uint32_t raw, uint64_t address,
                       a64_operand *out);
int a64_decode_insn(uint32_t raw, uint64_t address, a64_insn *out);
a64_insn *a64_decode_section(const elf_file *elf, const elf_section_header *section, size_t *count);
void a64_destroy_section(a64_insn *insns);

/* format.c */
void fmt_write_insn(const a64_insn *insn, char *out, size_t size);
void fmt_print_insn(const a64_insn *insn);

#endif /* AARCH64_H */
