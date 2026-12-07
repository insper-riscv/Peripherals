/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_SD_SPI_H
#define RV32_SD_SPI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32SdSpiNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32SdSpi;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32SdSpi Rv32SdSpiNew(size_t instance);
bool Rv32SdSpiValid(Rv32SdSpi device);
size_t Rv32SdSpiInstanceCount(void);

/* Whether queued or active transfers are still pending. */
bool Rv32SdSpiBusy(Rv32SdSpi device);

/* Whether the transmit queue accepts another word. */
bool Rv32SdSpiTxReady(Rv32SdSpi device);

/* Whether the receive queue contains data. */
bool Rv32SdSpiRxReady(Rv32SdSpi device);

/* Receive queue occupancy. */
uint8_t Rv32SdSpiReceiveLevel(Rv32SdSpi device);

/* Transmit queue occupancy. */
uint8_t Rv32SdSpiTransmitLevel(Rv32SdSpi device);

/* Pop one received word, or return no data. */
bool Rv32SdSpiTryRead(Rv32SdSpi device, uint8_t* value);

/* Queue one word without waiting. */
bool Rv32SdSpiTryWrite(Rv32SdSpi device, uint8_t value);

/* Clear only DONE, RX_OVERRUN and TX_DROPPED (W1C). */
void Rv32SdSpiClearEvents(Rv32SdSpi device);

/* Set the hardware half-clock divider. */
void Rv32SdSpiSetDivider(Rv32SdSpi device, uint16_t value);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SdSpiReceiveInterrupt(Rv32SdSpi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SdSpiEmptyInterrupt(Rv32SdSpi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SdSpiDoneInterrupt(Rv32SdSpi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SdSpiErrorInterrupt(Rv32SdSpi device, bool enabled);

/* Assert the SD chip-select line; wait for idle before changing it. */
bool Rv32SdSpiSelect(Rv32SdSpi device, bool enabled);

#endif
