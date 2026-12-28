#include "aarch64.h"
#include <stdio.h>

int main(int argc, const char *argv[]) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s <file>\n", argv[0]);
        return 1;
    }

    elf_file *elf = elf_load(argv[1]);
    if (!elf) {
        fprintf(stderr, "%s: not a valid AArch64 ELF64 file\n", argv[1]);
        return 1;
    }

    size_t count;
    a64_insn *insns = a64_decode_section(elf, elf_find_section(elf, ".text"), &count);
    if (!insns) {
        fprintf(stderr, "%s: cannot decode .text\n", argv[1]);
        elf_destroy(elf);
        return 1;
    }

    for (size_t n = 0; n < count; n++)
        fmt_print_insn(&insns[n]);

    a64_destroy_section(insns);
    elf_destroy(elf);
    return 0;
}
