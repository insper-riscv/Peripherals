/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_MIPI_H
#define RV32_MIPI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32MipiNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Mipi;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Mipi Rv32MipiNew(size_t instance);
bool Rv32MipiValid(Rv32Mipi device);
size_t Rv32MipiInstanceCount(void);

/* Release the external receiver reset and enable its clock domain. */
void Rv32MipiEnable(Rv32Mipi device, bool enabled);

/* Enable frame-ready interrupts. */
void Rv32MipiFrameInterrupt(Rv32Mipi device, bool enabled);

/* Enable receiver-error interrupts. */
void Rv32MipiErrorInterrupt(Rv32Mipi device, bool enabled);

/* Whether a capture is in progress. */
bool Rv32MipiBusy(Rv32Mipi device);

/* Whether a completed frame is available. */
bool Rv32MipiReady(Rv32Mipi device);

/* Whether a capture error is pending. */
bool Rv32MipiHasError(Rv32Mipi device);

/* Acknowledge frame-ready and error flags with W1C writes. */
void Rv32MipiClearEvents(Rv32Mipi device);

/* Number of completed frames. */
uint32_t Rv32MipiFrameCount(Rv32Mipi device);

/* Frame width (TV pixels or MIPI bytes per line). */
uint16_t Rv32MipiWidth(Rv32Mipi device);

/* Frame height in lines. */
uint16_t Rv32MipiHeight(Rv32Mipi device);

/* Request one capture; disabled/busy receiver state can block it. */
bool Rv32MipiStart(Rv32Mipi device);

/* Read the immutable frame-memory capacity in 32-bit words. */
size_t Rv32MipiWordCount(Rv32Mipi device);

/* Read a bounded frame range while capture is idle; no invented settle delay.
 */
bool Rv32MipiReadWords(Rv32Mipi device, size_t first, uint32_t* words,
                       size_t count);

/* Choose a validated long-packet data type and a nonzero line step while idle.
 */
bool Rv32MipiConfigure(Rv32Mipi device, uint8_t data_type, uint8_t line_step);

/* Clear saturating ECC/CRC/drop counters with a zero write. */
void Rv32MipiClearErrorCounts(Rv32Mipi device);

#endif
