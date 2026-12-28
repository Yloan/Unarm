#include "aarch64.h"
#include "file.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Return 0 if `obj_file` is not an ELF, 1 if it is */
int elf_check_magic(const uint8_t *obj_file, size_t size) {
    return obj_file && size >= 4 &&
           (obj_file[0] == 0x7f && obj_file[1] == 'E' && obj_file[2] == 'L' && obj_file[3] == 'F');
}

/* Return a structure with the octets */
elf_header *elf_read_header(const uint8_t *obj_file, size_t size) {
    if (!obj_file || size < ELF_HEADER_SIZE || !elf_check_magic(obj_file, size))
        return NULL;
    if (obj_file[EI_CLASS] != ELF_CLASS_64 || obj_file[EI_DATA] != ELF_DATA_LSB)
        return NULL;

    elf_header *header = malloc(sizeof(elf_header));
    if (!header)
        return NULL;

    memcpy(header, obj_file, sizeof(elf_header));

    if (header->e_machine != EM_AARCH64) {
        free(header);
        return NULL;
    }

    return header;
}

void elf_print_header(elf_header *header) {
    if (!header)
        return;

    printf("e_indent : ");
    for (uint8_t n = 0; n < 16; n++)
        printf("%04x ", header->e_ident[n]);
    printf("\n");

    printf("e_type : %04x\n", header->e_type);
    printf("e_machine : %04x\n", header->e_machine);
    printf("e_version : %04x\n", header->e_version);

    printf("e_entry : %04" PRIx64 "\n", header->e_entry);
    printf("e_phoff : %04" PRIx64 "\n", header->e_phoff);
    printf("e_shoff : %04" PRIx64 "\n", header->e_shoff);
    printf("e_flags : %04x\n", header->e_flags);

    printf("e_ehsize : %04x\n", header->e_ehsize);
    printf("e_phentsize : %04x\n", header->e_phentsize);
    printf("e_phnum : %04x\n", header->e_phnum);
    printf("e_shentsize : %04x\n", header->e_shentsize);
    printf("e_shnum : %04x\n", header->e_shnum);
    printf("e_shstrndx : %04x\n", header->e_shstrndx);
}

void elf_destroy_header(elf_header *header) {
    free(header);
}

/* read the programs table */
elf_program_header *elf_read_program_headers(elf_header *h, const uint8_t *obj, size_t size) {
    if (!h || !obj || h->e_phnum == 0)
        return NULL;
    if (h->e_phentsize != sizeof(elf_program_header))
        return NULL;
    if (h->e_phoff > size || (size_t)h->e_phnum * h->e_phentsize > size - h->e_phoff)
        return NULL;

    uint16_t phnum = h->e_phnum;
    elf_program_header *tables_header = malloc(sizeof(elf_program_header) * phnum);
    if (!tables_header)
        return NULL;

    for (uint16_t n = 0; n < phnum; n++) {
        size_t off = h->e_phoff + (size_t)n * h->e_phentsize;
        memcpy(&tables_header[n], obj + off, sizeof(elf_program_header));
    }
    return tables_header;
}

void elf_destroy_program_headers(elf_program_header *tables_header) {
    free(tables_header);
}

/* read the sections header table */
elf_section_header *elf_read_section_headers(elf_header *h, const uint8_t *obj, size_t size) {
    if (!h || !obj || h->e_shnum == 0)
        return NULL;
    if (h->e_shentsize != sizeof(elf_section_header))
        return NULL;
    if (h->e_shoff > size || (size_t)h->e_shnum * h->e_shentsize > size - h->e_shoff)
        return NULL;
    if (h->e_shstrndx >= h->e_shnum)
        return NULL;

    uint16_t shnum = h->e_shnum;
    elf_section_header *tables_header = malloc(sizeof(elf_section_header) * shnum);
    if (!tables_header)
        return NULL;

    for (uint16_t n = 0; n < shnum; n++) {
        size_t off = h->e_shoff + (size_t)n * h->e_shentsize;
        memcpy(&tables_header[n], obj + off, sizeof(elf_section_header));
    }
    return tables_header;
}

void elf_destroy_section_headers(elf_section_header *tables_header) {
    free(tables_header);
}

/* Free elf and everything it owns. */
void elf_destroy(elf_file *elf) {
    if (!elf)
        return;

    elf_destroy_section_headers(elf->sections);
    elf_destroy_header(elf->header);
    file_destroy(elf->buf);
    free(elf);
}

/* Load `path`, NULL if not an AArch64 ELF64. */
elf_file *elf_load(const char *path) {
    if (!path)
        return NULL;

    elf_file *elf = calloc(1, sizeof(elf_file));
    if (!elf)
        return NULL;

    elf->buf = file_read(path);
    if (!elf->buf)
        goto fail;

    elf->header = elf_read_header(elf->buf->mem, elf->buf->size);
    if (!elf->header)
        goto fail;

    elf->sections = elf_read_section_headers(elf->header, elf->buf->mem, elf->buf->size);
    if (!elf->sections)
        goto fail;

    return elf;

fail:
    elf_destroy(elf);
    return NULL;
}

/* String at `offset` in strtab, NULL if invalid. */
const char *elf_get_string(const elf_file *elf, const elf_section_header *strtab, uint32_t offset) {
    if (!elf || !strtab || strtab->sh_type != SHT_STRTAB)
        return NULL;
    if (strtab->sh_offset > elf->buf->size || strtab->sh_size > elf->buf->size - strtab->sh_offset)
        return NULL;
    if (offset >= strtab->sh_size)
        return NULL;

    /* points inside elf->buf: never free it, dead after elf_destroy */
    const char *name = (const char *)(elf->buf->mem + strtab->sh_offset + offset);
    if (!memchr(name, '\0', strtab->sh_size - offset))
        return NULL;

    return name;
}

/* Name of `section`, NULL if unreadable. */
const char *elf_section_name(const elf_file *elf, const elf_section_header *section) {
    if (!elf || !section)
        return NULL;

    return elf_get_string(elf, &elf->sections[elf->header->e_shstrndx], section->sh_name);
}

/* First section called `name`, or NULL. */
const elf_section_header *elf_find_section(const elf_file *elf, const char *name) {
    if (!elf || !name)
        return NULL;

    const elf_section_header *section = NULL;
    for (uint16_t n = 0; n < elf->header->e_shnum; n++) {
        const char *section_name = elf_section_name(elf, &elf->sections[n]);
        if (section_name && strcmp(section_name, name) == 0) {
            section = &elf->sections[n];
            break;
        }
    }

    return section;
}

/* One line per section, like readelf -S. */
void elf_print_sections(const elf_file *elf) {
    if (!elf)
        return;

    for (uint16_t n = 0; n < elf->header->e_shnum; n++) {
        const elf_section_header *section = &elf->sections[n];
        const char *name = elf_section_name(elf, section);

        printf("[%2u] %-10s type=%-2u addr=0x%08" PRIx64 " off=0x%06" PRIx64 " size=0x%06" PRIx64
               " flags=0x%" PRIx64 "\n",
               n, name ? name : "?", section->sh_type, section->sh_addr, section->sh_offset,
               section->sh_size, section->sh_flags);
    }
}
