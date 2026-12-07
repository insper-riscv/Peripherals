/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_SD_H
#define RV32_SD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32SdNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Sd;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Sd Rv32SdNew(size_t instance);
bool Rv32SdValid(Rv32Sd device);
size_t Rv32SdInstanceCount(void);

/* Read the current command/data engine state. */
bool Rv32SdCommandBusy(Rv32Sd device);

/* Read the current command/data engine state. */
bool Rv32SdDataBusy(Rv32Sd device);

/* Read the current command/data engine state. */
bool Rv32SdCommandDone(Rv32Sd device);

/* Read the current command/data engine state. */
bool Rv32SdDataDone(Rv32Sd device);

/* Read the current command/data engine state. */
bool Rv32SdCardBusy(Rv32Sd device);

/* Read sticky command and data error flags. */
uint32_t Rv32SdErrors(Rv32Sd device);

/* Clear only CMD_DONE and DATA_DONE flags (W1C). */
void Rv32SdClearEvents(Rv32Sd device);

/* Clear only defined command/data error flags (W1C). */
void Rv32SdClearErrors(Rv32Sd device);

/* Configure this SD controller option; card negotiation is separate. */
void Rv32SdClockEnable(Rv32Sd device, bool enabled);

/* Configure this SD controller option; card negotiation is separate. */
void Rv32SdWideBus(Rv32Sd device, bool enabled);

/* Configure this SD controller option; card negotiation is separate. */
void Rv32SdCommandInterrupt(Rv32Sd device, bool enabled);

/* Configure this SD controller option; card negotiation is separate. */
void Rv32SdDataInterrupt(Rv32Sd device, bool enabled);

/* Configure this SD controller option; card negotiation is separate. */
void Rv32SdErrorInterrupt(Rv32Sd device, bool enabled);

/* Abort the command/data engine and release the lines. */
void Rv32SdAbort(Rv32Sd device);

/* Set the SD clock divider for the current negotiation stage. */
void Rv32SdSetDivider(Rv32Sd device, uint16_t value);

/* Set a validated hardware wait limit in SD clocks. */
bool Rv32SdSetTimeout(Rv32Sd device, uint32_t clocks);

/* Submit one typed command; no filesystem/card-protocol assumptions are hidden.
 */
bool Rv32SdCommand(Rv32Sd device, uint8_t index, uint32_t argument,
                   uint8_t response, bool wait_busy, uint8_t data_direction);

/* Read this word of the last response. */
uint32_t Rv32SdResponse0(Rv32Sd device);

/* Read this word of the last response. */
uint32_t Rv32SdResponse1(Rv32Sd device);

/* Read this word of the last response. */
uint32_t Rv32SdResponse2(Rv32Sd device);

/* Read this word of the last response. */
uint32_t Rv32SdResponse3(Rv32Sd device);

/* Access a bounded range of the 128-word block buffer while the engine is idle.
 */
bool Rv32SdReadBuffer(Rv32Sd device, size_t first, uint32_t* words,
                      size_t count);

/* Access a bounded range of the 128-word block buffer while the engine is idle.
 */
bool Rv32SdWriteBuffer(Rv32Sd device, size_t first, const uint32_t* words,
                       size_t count);

#endif
