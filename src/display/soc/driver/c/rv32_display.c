/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_display.h"

#include <rv32_display_platform.h>

static volatile uint32_t* DisplayReg(Rv32Display display) {
    return (volatile uint32_t*)display.base;
}

Rv32Display Rv32DisplayNew(uintptr_t base, size_t digit_count) {
    Rv32Display display = {0};

    if (base != 0 && base % 4 == 0 && digit_count > 0 && digit_count <= 8) {
        display.base = base;
        display.digit_count = digit_count;
    }

    return display;
}

Rv32Display Rv32DisplayGroupNew(uintptr_t base, size_t group,
                                size_t digit_count) {
    if (base == 0 || group > (UINTPTR_MAX - base) / RV32_DISPLAY_GROUP_BYTES) {
        return Rv32DisplayNew(0, 0);
    }

    return Rv32DisplayNew(base + group * RV32_DISPLAY_GROUP_BYTES, digit_count);
}

bool Rv32DisplayValid(Rv32Display display) {
    return display.base != 0 && display.digit_count > 0;
}

void Rv32DisplayWrite(Rv32Display display, uint32_t value) {
    if (Rv32DisplayValid(display)) {
        uint32_t mask = UINT32_MAX >> (32 - 4 * display.digit_count);

        *DisplayReg(display) = value & mask;
    }
}

uint32_t Rv32DisplayRead(Rv32Display display) {
    return Rv32DisplayValid(display) ? *DisplayReg(display) : 0;
}

bool Rv32DisplayWriteDigit(Rv32Display display, size_t digit, uint8_t value) {
    if (!Rv32DisplayValid(display) || digit >= display.digit_count ||
        value > 15) {
        return false;
    }

    size_t shift = 4 * digit;
    uint32_t word = Rv32DisplayRead(display);
    uint32_t mask = UINT32_C(15) << shift;

    Rv32DisplayWrite(display, (word & ~mask) | ((uint32_t)value << shift));

    return true;
}

bool Rv32DisplayReadDigit(Rv32Display display, size_t digit, uint8_t* value) {
    if (!Rv32DisplayValid(display) || digit >= display.digit_count ||
        value == NULL) {
        return false;
    }

    *value = (uint8_t)((Rv32DisplayRead(display) >> (4 * digit)) & 15);

    return true;
}

Rv32Display Rv32DisplayPlatformNew(void) {
    return Rv32DisplayNew(RV32_DISPLAY_DEFAULT_BASE,
                          RV32_DISPLAY_DEFAULT_DIGIT_COUNT);
}
