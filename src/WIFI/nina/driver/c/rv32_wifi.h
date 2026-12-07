/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_WIFI_H
#define RV32_WIFI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32WifiNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Wifi;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Wifi Rv32WifiNew(size_t instance);
bool Rv32WifiValid(Rv32Wifi device);
size_t Rv32WifiInstanceCount(void);

/* Release or hold module reset; firmware startup is asynchronous. */
void Rv32WifiRun(Rv32Wifi device, bool enabled);

/* Drive GPIO0 low for the external firmware bootloader. */
void Rv32WifiBootloaderMode(Rv32Wifi device, bool enabled);

/* Enable rising ACK edge interrupts. */
void Rv32WifiRiseInterrupt(Rv32Wifi device, bool enabled);

/* Enable falling ACK edge interrupts. */
void Rv32WifiFallInterrupt(Rv32Wifi device, bool enabled);

/* Read the synchronized module ACK line. */
bool Rv32WifiAcknowledge(Rv32Wifi device);

/* Whether a timed module reset pulse is active. */
bool Rv32WifiResetting(Rv32Wifi device);

/* Clear ACK rising/falling edge flags with W1C writes. */
void Rv32WifiClearEvents(Rv32Wifi device);

/* Request the hardware-timed reset pulse; no software delay is invented. */
void Rv32WifiResetPulse(Rv32Wifi device);

/* Whether the SPI transport still has pending work. */
bool Rv32WifiSpiBusy(Rv32Wifi device);

/* Pop one SPI transport byte. */
bool Rv32WifiSpiTryRead(Rv32Wifi device, uint8_t* value);

/* Queue one SPI transport byte. */
bool Rv32WifiSpiTryWrite(Rv32Wifi device, uint8_t value);

/* Set the SPI half-clock divider. */
void Rv32WifiSpiSetDivider(Rv32Wifi device, uint16_t value);

/* Change chip select only while the SPI transport is idle. */
bool Rv32WifiSpiSelect(Rv32Wifi device, bool selected);

/* Pop one UART transport byte. */
bool Rv32WifiUartTryRead(Rv32Wifi device, uint8_t* value);

/* Queue one UART transport byte. */
bool Rv32WifiUartTryWrite(Rv32Wifi device, uint8_t value);

/* Clear the SPI transport sticky events (W1C). */
void Rv32WifiSpiClearEvents(Rv32Wifi device);

/* Clear UART receive-overflow and transmit-drop flags (W1C). */
void Rv32WifiUartClearErrors(Rv32Wifi device);

#endif
