/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_IR_H
#define RV32_IR_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32IrNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Ir;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Ir Rv32IrNew(size_t instance);
bool Rv32IrValid(Rv32Ir device);
size_t Rv32IrInstanceCount(void);

/* Enable reception without flushing pending frames. */
void Rv32IrEnable(Rv32Ir device, bool enabled);

/* Enable frame-available interrupts. */
void Rv32IrFrameInterrupt(Rv32Ir device, bool enabled);

/* Enable malformed-frame and overflow interrupts. */
void Rv32IrErrorInterrupt(Rv32Ir device, bool enabled);

/* Accept extended 16-bit NEC addresses. */
void Rv32IrExtendedAddresses(Rv32Ir device, bool enabled);

/* Enable raw timing measurement interrupts. */
void Rv32IrRawInterrupt(Rv32Ir device, bool enabled);

/* Discard queued frames without altering enables. */
void Rv32IrFlush(Rv32Ir device);

/* Whether a complete NEC frame is queued. */
bool Rv32IrReady(Rv32Ir device);

/* Clear frame error, overflow and raw-new flags (W1C). */
void Rv32IrClearEvents(Rv32Ir device);

/* Pop one packed NEC frame; None means the FIFO is empty. */
bool Rv32IrTryRead(Rv32Ir device, uint32_t* value);

/* Duration of the most recent infrared mark. */
uint32_t Rv32IrRawMarkCycles(Rv32Ir device);

/* Duration of the most recent infrared space. */
uint32_t Rv32IrRawSpaceCycles(Rv32Ir device);

#endif
