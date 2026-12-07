/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_clint.h"

#include <rv32_clint_platform.h>

static volatile uint32_t* ClintReg(Rv32Clint clint, uintptr_t offset) {
    return (volatile uint32_t*)(clint.base + offset);
}

Rv32Clint Rv32ClintNew(uintptr_t base) {
    Rv32Clint clint = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 0xbffc) {
        clint.base = base;
    }

    return clint;
}

bool Rv32ClintValid(Rv32Clint clint) { return clint.base != 0; }

uint64_t Rv32ClintTime(Rv32Clint clint) {
    if (!Rv32ClintValid(clint)) {
        return 0;
    }

    uint32_t high;
    uint32_t low;
    uint32_t check;

    do {
        high = *ClintReg(clint, 0xbffc);
        low = *ClintReg(clint, 0xbff8);
        check = *ClintReg(clint, 0xbffc);
    } while (high != check);

    return ((uint64_t)high << 32) | low;
}

void Rv32ClintSetDeadline(Rv32Clint clint, uint64_t deadline) {
    if (!Rv32ClintValid(clint)) {
        return;
    }

    *ClintReg(clint, 0x4000) = UINT32_MAX;
    *ClintReg(clint, 0x4004) = (uint32_t)(deadline >> 32);
    *ClintReg(clint, 0x4000) = (uint32_t)deadline;
}

void Rv32ClintSoftwareIrq(Rv32Clint clint, bool pending) {
    if (Rv32ClintValid(clint)) {
        *ClintReg(clint, 0x0000) = pending ? 1 : 0;
    }
}

bool Rv32ClintSoftwareIrqPending(Rv32Clint clint) {
    return Rv32ClintValid(clint) && (*ClintReg(clint, 0x0000) & 1) != 0;
}

Rv32Clint Rv32ClintPlatformNew(void) {
    return Rv32ClintNew(RV32_CLINT_DEFAULT_BASE);
}
