/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_TIMER_H
#define RV32_TIMER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
} Rv32Timer;

Rv32Timer Rv32TimerNew(uintptr_t base);
bool Rv32TimerValid(Rv32Timer timer);
/* Configuration must be serialized against other writers. */
void Rv32TimerStart(Rv32Timer timer);
void Rv32TimerStop(Rv32Timer timer);
void Rv32TimerOneShot(Rv32Timer timer, bool enabled);
void Rv32TimerIrqEnable(Rv32Timer timer, bool enabled);
void Rv32TimerPwmEnable(Rv32Timer timer, bool enabled);
void Rv32TimerSetTop(Rv32Timer timer, uint32_t top);
void Rv32TimerSetDuty(Rv32Timer timer, uint32_t duty);
/* The hardware divider is prescaler + 1; zero cycles is rejected. */
bool Rv32TimerSetDivider(Rv32Timer timer, uint32_t cycles);
void Rv32TimerLoad(Rv32Timer timer, uint32_t ticks);
void Rv32TimerReset(Rv32Timer timer);
uint32_t Rv32TimerCount(Rv32Timer timer);
/* Read-to-clear: consumes the overflow event. */
bool Rv32TimerOverflowReadClear(Rv32Timer timer);
bool Rv32TimerPwmRead(Rv32Timer timer);

/* Generated platform constructor: no application addresses or widths. */
Rv32Timer Rv32TimerPlatformNew(void);

#endif
