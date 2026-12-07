/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_TV_H
#define RV32_TV_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32TvNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Tv;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Tv Rv32TvNew(size_t instance);
bool Rv32TvValid(Rv32Tv device);
size_t Rv32TvInstanceCount(void);

/* Release the external receiver reset and enable its clock domain. */
void Rv32TvEnable(Rv32Tv device, bool enabled);

/* Enable frame-ready interrupts. */
void Rv32TvFrameInterrupt(Rv32Tv device, bool enabled);

/* Enable receiver-error interrupts. */
void Rv32TvErrorInterrupt(Rv32Tv device, bool enabled);

/* Whether a capture is in progress. */
bool Rv32TvBusy(Rv32Tv device);

/* Whether a completed frame is available. */
bool Rv32TvReady(Rv32Tv device);

/* Whether a capture error is pending. */
bool Rv32TvHasError(Rv32Tv device);

/* Acknowledge frame-ready and error flags with W1C writes. */
void Rv32TvClearEvents(Rv32Tv device);

/* Number of completed frames. */
uint32_t Rv32TvFrameCount(Rv32Tv device);

/* Frame width (TV pixels or MIPI bytes per line). */
uint16_t Rv32TvWidth(Rv32Tv device);

/* Frame height in lines. */
uint16_t Rv32TvHeight(Rv32Tv device);

/* Request one capture; disabled/busy receiver state can block it. */
bool Rv32TvStart(Rv32Tv device);

/* Read the immutable frame-memory capacity in 32-bit words. */
size_t Rv32TvWordCount(Rv32Tv device);

/* Read a bounded frame range while capture is idle; no invented settle delay.
 */
bool Rv32TvReadWords(Rv32Tv device, size_t first, uint32_t* words,
                     size_t count);

/* Set nonzero X/Y decimation factors while idle. */
bool Rv32TvSetDecimation(Rv32Tv device, uint8_t x, uint8_t y);

#endif
