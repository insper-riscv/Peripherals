/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_PLIC_H
#define RV32_PLIC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
    size_t source_count;
    uint32_t max_priority;
} Rv32Plic;

/* Source IDs are 1..source_count; zero is reserved. Priority bits are 1..32. */
Rv32Plic Rv32PlicNew(uintptr_t base, size_t source_count, size_t priority_bits);
bool Rv32PlicValid(Rv32Plic plic);
bool Rv32PlicSetPriority(Rv32Plic plic, size_t source, uint32_t priority);
bool Rv32PlicSetThreshold(Rv32Plic plic, uint32_t threshold);
/* Enable is RMW; serialize against concurrent configuration. */
bool Rv32PlicEnable(Rv32Plic plic, size_t source, bool enabled);
bool Rv32PlicPending(Rv32Plic plic, size_t source);
/* Claim consumes the winning pending request; zero means no candidate. */
size_t Rv32PlicClaim(Rv32Plic plic);
bool Rv32PlicComplete(Rv32Plic plic, size_t source);

/* Generated platform constructor: no application addresses or widths. */
Rv32Plic Rv32PlicPlatformNew(void);

#endif
