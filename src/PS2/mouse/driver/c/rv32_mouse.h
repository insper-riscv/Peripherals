/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_MOUSE_H
#define RV32_MOUSE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32MouseNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Mouse;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Mouse Rv32MouseNew(size_t instance);
bool Rv32MouseValid(Rv32Mouse device);
size_t Rv32MouseInstanceCount(void);

/* Read mouse status once; clears NEW, OVERFLOW and ERROR flags. */
uint32_t Rv32MouseReadStatusClear(Rv32Mouse device);

/* Consume the accumulated signed X displacement. */
int32_t Rv32MouseTakeDx(Rv32Mouse device);

/* Consume the accumulated signed Y displacement. */
int32_t Rv32MouseTakeDy(Rv32Mouse device);

/* Read left/right/middle button bits without clearing motion. */
uint8_t Rv32MouseButtons(Rv32Mouse device);

/* Enable new-packet interrupts; reading status clears the cause. */
void Rv32MouseEnableInterrupt(Rv32Mouse device, bool enabled);

/* Restart initialization while preserving the interrupt enable. */
void Rv32MouseReinitialize(Rv32Mouse device);

#endif
