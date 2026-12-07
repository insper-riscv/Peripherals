/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_LCD_H
#define RV32_LCD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32LcdNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Lcd;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Lcd Rv32LcdNew(size_t instance);
bool Rv32LcdValid(Rv32Lcd device);
size_t Rv32LcdInstanceCount(void);

/* Whether initialization or a queued LCD operation is active. */
bool Rv32LcdBusy(Rv32Lcd device);

/* Whether the hardware initialization is active. */
bool Rv32LcdInitializing(Rv32Lcd device);

/* Queued commands and data bytes. */
uint8_t Rv32LcdQueueLevel(Rv32Lcd device);

/* Enable queue-empty interrupts. */
void Rv32LcdEmptyInterrupt(Rv32Lcd device, bool enabled);

/* Use the LCD busy line when this backend provides it. */
void Rv32LcdBusyPolling(Rv32Lcd device, bool enabled);

/* Control the LCD power output. */
void Rv32LcdPower(Rv32Lcd device, bool enabled);

/* Control the LCD backlight output. */
void Rv32LcdBacklight(Rv32Lcd device, bool enabled);

/* Clear only dropped-write and timeout flags (W1C). */
void Rv32LcdClearErrors(Rv32Lcd device);

/* Queue a controller command without waiting. */
bool Rv32LcdTryCommand(Rv32Lcd device, uint8_t value);

/* Queue one character without waiting. */
bool Rv32LcdTryWrite(Rv32Lcd device, uint8_t value);

/* Queue clear-display; hardware supplies the required execution delay. */
bool Rv32LcdClear(Rv32Lcd device);

/* Queue a position validated for the 16-by-2 display. */
bool Rv32LcdCursor(Rv32Lcd device, size_t row, size_t column);

#endif
