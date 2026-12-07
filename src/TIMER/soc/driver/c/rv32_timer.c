/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_timer.h"

#include <rv32_timer_platform.h>

static volatile uint32_t* TimerReg(Rv32Timer timer, uintptr_t offset) {
    return (volatile uint32_t*)(timer.base + offset);
}

Rv32Timer Rv32TimerNew(uintptr_t base) {
    Rv32Timer timer = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 28) {
        timer.base = base;
    }

    return timer;
}

bool Rv32TimerValid(Rv32Timer timer) { return timer.base != 0; }

static void ConfigureBit(Rv32Timer timer, uint32_t bit, bool enabled) {
    if (!Rv32TimerValid(timer)) {
        return;
    }

    uint32_t value = *TimerReg(timer, 0x00);

    *TimerReg(timer, 0x00) = enabled ? value | bit : value & ~bit;
}

void Rv32TimerStart(Rv32Timer timer) { ConfigureBit(timer, 1, true); }

void Rv32TimerStop(Rv32Timer timer) { ConfigureBit(timer, 1, false); }

void Rv32TimerOneShot(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 2, enabled);
}

void Rv32TimerIrqEnable(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 8, enabled);
}

void Rv32TimerPwmEnable(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 4, enabled);
}

void Rv32TimerSetTop(Rv32Timer timer, uint32_t top) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x0c) = top;
    }
}

void Rv32TimerSetDuty(Rv32Timer timer, uint32_t duty) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x10) = duty;
    }
}

bool Rv32TimerSetDivider(Rv32Timer timer, uint32_t cycles) {
    if (!Rv32TimerValid(timer) || cycles == 0) {
        return false;
    }

    *TimerReg(timer, 0x1c) = cycles - 1;

    return true;
}

void Rv32TimerLoad(Rv32Timer timer, uint32_t ticks) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x04) = ticks;
    }
}

void Rv32TimerReset(Rv32Timer timer) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x08) = 0;
    }
}

uint32_t Rv32TimerCount(Rv32Timer timer) {
    return Rv32TimerValid(timer) ? *TimerReg(timer, 0x04) : 0;
}

bool Rv32TimerOverflowReadClear(Rv32Timer timer) {
    return Rv32TimerValid(timer) && (*TimerReg(timer, 0x14) & 1) != 0;
}

bool Rv32TimerPwmRead(Rv32Timer timer) {
    return Rv32TimerValid(timer) && (*TimerReg(timer, 0x18) & 1) != 0;
}

Rv32Timer Rv32TimerPlatformNew(void) {
    return Rv32TimerNew(RV32_TIMER_DEFAULT_BASE);
}
