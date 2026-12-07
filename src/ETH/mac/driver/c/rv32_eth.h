/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_ETH_H
#define RV32_ETH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32EthNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
    uint32_t tx_words;
    uint32_t rx_words;
} Rv32Eth;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Eth Rv32EthNew(size_t instance);
bool Rv32EthValid(Rv32Eth device);
size_t Rv32EthInstanceCount(void);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthEnableReceive(Rv32Eth device, bool enabled);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthPromiscuous(Rv32Eth device, bool enabled);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthBroadcast(Rv32Eth device, bool enabled);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthMulticast(Rv32Eth device, bool enabled);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthAcceptErrors(Rv32Eth device, bool enabled);

/* Control this MAC option while serializing configuration changes. */
void Rv32EthHoldPhyReset(Rv32Eth device, bool enabled);

/* Request a MAC reset; hardware clears registers and queues. */
void Rv32EthReset(Rv32Eth device);

/* Read the current hardware state without clearing events. */
bool Rv32EthTxBusy(Rv32Eth device);

/* Read the current hardware state without clearing events. */
bool Rv32EthRxReady(Rv32Eth device);

/* Read the current hardware state without clearing events. */
bool Rv32EthMdioBusy(Rv32Eth device);

/* Read the current hardware state without clearing events. */
bool Rv32EthPhyInterrupt(Rv32Eth device);

/* Read the current hardware state without clearing events. */
bool Rv32EthMdioNoAck(Rv32Eth device);

/* Acknowledge RX/TX/error/MDIO events; PHY level is not W1C. */
void Rv32EthClearEvents(Rv32Eth device);

/* Enable this Ethernet interrupt source. */
void Rv32EthReceiveInterrupt(Rv32Eth device, bool enabled);

/* Enable this Ethernet interrupt source. */
void Rv32EthTransmitInterrupt(Rv32Eth device, bool enabled);

/* Enable this Ethernet interrupt source. */
void Rv32EthErrorInterrupt(Rv32Eth device, bool enabled);

/* Enable this Ethernet interrupt source. */
void Rv32EthMdioInterrupt(Rv32Eth device, bool enabled);

/* Enable this Ethernet interrupt source. */
void Rv32EthPhyIrqEnable(Rv32Eth device, bool enabled);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthTransmittedFrames(Rv32Eth device);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthReceivedFrames(Rv32Eth device);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthCrcErrors(Rv32Eth device);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthPhyErrors(Rv32Eth device);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthDroppedFrames(Rv32Eth device);

/* Read this hardware frame counter without clearing it. */
uint32_t Rv32EthFilteredFrames(Rv32Eth device);

/* Length of the ready frame, excluding FCS. */
uint32_t Rv32EthReceiveLength(Rv32Eth device);

/* Result of the last completed MDIO read. */
uint16_t Rv32EthMdioData(Rv32Eth device);

/* Set the six octets in wire order, without host-endian casts. */
void Rv32EthSetMac(Rv32Eth device, const uint8_t address[6]);

/* Queue one frame; hardware supplies padding/FCS and does not wait for
 * completion. */
bool Rv32EthSend(Rv32Eth device, const uint8_t* frame, size_t length);

/* Copy and release a ready frame; a short destination leaves it pending. */
bool Rv32EthReceive(Rv32Eth device, uint8_t* frame, size_t capacity,
                    size_t* length);

/* Start one Clause-22 MDIO transaction without polling indefinitely. */
bool Rv32EthMdioStart(Rv32Eth device, uint8_t phy, uint8_t reg, bool writing,
                      uint16_t value);

#endif
