#ifndef BITS_H
#define BITS_H

#include <stdint.h>

/* Bits hi..lo of insn, shifted to bit 0. */
uint32_t bits(uint32_t insn, unsigned hi, unsigned lo);

/* Sign-extend the low `width` bits of value. */
int64_t sign_extend(uint64_t value, unsigned width);

#endif /* BITS_H */
