/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_KEYBOARD_H
#define RV32_KEYBOARD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32KeyboardNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Keyboard;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Keyboard Rv32KeyboardNew(size_t instance);
bool Rv32KeyboardValid(Rv32Keyboard device);
size_t Rv32KeyboardInstanceCount(void);

/* Pop one set-2 scan-code byte; None means no queued byte. */
bool Rv32KeyboardTryRead(Rv32Keyboard device, uint8_t* value);

/* Send a keyboard command only when the transmitter is ready. */
bool Rv32KeyboardTryCommand(Rv32Keyboard device, uint8_t value);

/* Queued scan-code bytes. */
uint8_t Rv32KeyboardQueueLevel(Rv32Keyboard device);

/* Whether a scan-code byte is available. */
bool Rv32KeyboardReady(Rv32Keyboard device);

/* Enable scan-code receive interrupts. */
void Rv32KeyboardReceiveInterrupt(Rv32Keyboard device, bool enabled);

/* Enable framing and overflow interrupts. */
void Rv32KeyboardErrorInterrupt(Rv32Keyboard device, bool enabled);

/* Clear only receive overflow, receive error and dropped command. */
void Rv32KeyboardClearErrors(Rv32Keyboard device);

#endif
