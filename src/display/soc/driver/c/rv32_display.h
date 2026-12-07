/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_DISPLAY_H
#define RV32_DISPLAY_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
    size_t digit_count;
} Rv32Display;

Rv32Display Rv32DisplayNew(uintptr_t base, size_t digit_count);

/* Bytes of the register file of one group of the display. */
#define RV32_DISPLAY_GROUP_BYTES 64U

/* Handle for group `group` of a display whose first group starts at `base`;
 * digit_count is the number of digits of the group.
 */
Rv32Display Rv32DisplayGroupNew(uintptr_t base, size_t group,
                                size_t digit_count);
bool Rv32DisplayValid(Rv32Display display);
/* Digit zero is the least-significant nibble; values are 0..15.
 * Digit update uses RMW and must be serialized against other writers/host.
 */
bool Rv32DisplayWriteDigit(Rv32Display display, size_t digit, uint8_t value);
bool Rv32DisplayReadDigit(Rv32Display display, size_t digit, uint8_t* value);
void Rv32DisplayWrite(Rv32Display display, uint32_t value);
uint32_t Rv32DisplayRead(Rv32Display display);

/* Generated platform constructor: no application addresses or widths. */
Rv32Display Rv32DisplayPlatformNew(void);

#endif
