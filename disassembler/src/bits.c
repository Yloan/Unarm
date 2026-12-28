#include "bits.h"

uint32_t bits(uint32_t insn, unsigned hi, unsigned lo) {
    return (insn >> lo) & (uint32_t)((1ULL << (hi - lo + 1)) - 1);
}

int64_t sign_extend(uint64_t value, unsigned width) {
    uint64_t sign = 1ULL << (width - 1);
    value &= sign | (sign - 1);
    return (int64_t)((value ^ sign) - sign);
}
