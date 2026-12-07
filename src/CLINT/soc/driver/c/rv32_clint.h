/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_CLINT_H
#define RV32_CLINT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
} Rv32Clint;

Rv32Clint Rv32ClintNew(uintptr_t base);
bool Rv32ClintValid(Rv32Clint clint);
/* Coherent RV32 high/low/high read of the live 64-bit counter. */
uint64_t Rv32ClintTime(Rv32Clint clint);
/* Safe RV32 low=all-ones/high/low update, without spurious deadlines. */
void Rv32ClintSetDeadline(Rv32Clint clint, uint64_t deadline);
void Rv32ClintSoftwareIrq(Rv32Clint clint, bool pending);
bool Rv32ClintSoftwareIrqPending(Rv32Clint clint);

/* Generated platform constructor: no application addresses or widths. */
Rv32Clint Rv32ClintPlatformNew(void);

#endif
