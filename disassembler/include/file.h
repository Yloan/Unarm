#ifndef FILE_H
#define FILE_H

#include "aarch64.h"

file_buffer *file_read(const char *obj_file);
void file_destroy(file_buffer *d);

#endif
