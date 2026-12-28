#include "aarch64.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

file_buffer *file_read(const char *obj_file) {
    if (!obj_file)
        return NULL;

    FILE *obj = fopen(obj_file, "rb");
    if (!obj)
        return NULL;

    file_buffer *d = malloc(sizeof(file_buffer));
    if (!d) {
        fclose(obj);
        return NULL;
    }
    d->mem = NULL;
    size_t size_text = 0;

    size_t size_buffer = 128;
    char buffer[size_buffer];
    size_t m;

    while ((m = fread(buffer, sizeof(char), size_buffer, obj)) != 0) {
        uint8_t *tmp = realloc(d->mem, size_text + m);
        if (!tmp) {
            free(d->mem);
            free(d);
            fclose(obj);
            return NULL;
        }
        d->mem = tmp;
        memcpy(d->mem + size_text, buffer, m);
        size_text += m;
    }

    if (ferror(obj)) {
        free(d->mem);
        free(d);
        fclose(obj);
        return NULL;
    }

    fclose(obj);
    d->size = size_text;
    return d;
}

void file_destroy(file_buffer *d) {
    if (!d)
        return;
    free(d->mem);
    free(d);
}
