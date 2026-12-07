/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_SPI_H
#define RV32_SPI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32SpiNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
    uint32_t select_count;
    uint32_t word_bits;
} Rv32Spi;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Spi Rv32SpiNew(size_t instance);
bool Rv32SpiValid(Rv32Spi device);
size_t Rv32SpiInstanceCount(void);

/* Whether queued or active transfers are still pending. */
bool Rv32SpiBusy(Rv32Spi device);

/* Whether the transmit queue accepts another word. */
bool Rv32SpiTxReady(Rv32Spi device);

/* Whether the receive queue contains data. */
bool Rv32SpiRxReady(Rv32Spi device);

/* Receive queue occupancy. */
uint8_t Rv32SpiReceiveLevel(Rv32Spi device);

/* Transmit queue occupancy. */
uint8_t Rv32SpiTransmitLevel(Rv32Spi device);

/* Pop one received word, or return no data. */
bool Rv32SpiTryRead(Rv32Spi device, uint32_t* value);

/* Queue one word without waiting. */
bool Rv32SpiTryWrite(Rv32Spi device, uint32_t value);

/* Clock a word while releasing MOSI. */
bool Rv32SpiTryListen(Rv32Spi device, uint32_t value);

/* Clear only DONE, RX_OVERRUN and TX_DROPPED (W1C). */
void Rv32SpiClearEvents(Rv32Spi device);

/* Set the hardware half-clock divider. */
void Rv32SpiSetDivider(Rv32Spi device, uint16_t value);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SpiReceiveInterrupt(Rv32Spi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SpiEmptyInterrupt(Rv32Spi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SpiDoneInterrupt(Rv32Spi device, bool enabled);

/* Enable this interrupt source; CPU interrupt routing is separate. */
void Rv32SpiErrorInterrupt(Rv32Spi device, bool enabled);

/* Configure mode and width while idle; preserve chip select and IRQ masks. */
bool Rv32SpiConfigure(Rv32Spi device, uint8_t mode, uint8_t bits,
                      bool lsb_first);

/* Select a numbered chip-select line while idle. */
bool Rv32SpiSelect(Rv32Spi device, size_t index, bool asserted);

#endif
