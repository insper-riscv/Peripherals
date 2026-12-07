/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_I2C_H
#define RV32_I2C_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32I2cNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32I2c;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32I2c Rv32I2cNew(size_t instance);
bool Rv32I2cValid(Rv32I2c device);
size_t Rv32I2cInstanceCount(void);

/* Enable the I2C controller. */
void Rv32I2cEnable(Rv32I2c device, bool enabled);

/* Enable command completion interrupts. */
void Rv32I2cDoneInterrupt(Rv32I2c device, bool enabled);

/* Enable NACK/arbitration/rejection interrupts. */
void Rv32I2cErrorInterrupt(Rv32I2c device, bool enabled);

/* Abort and release the bus; preserve interrupt enables. */
void Rv32I2cAbort(Rv32I2c device);

/* Whether a command is executing. */
bool Rv32I2cBusy(Rv32I2c device);

/* Whether a transaction remains open. */
bool Rv32I2cBusActive(Rv32I2c device);

/* Whether the last command completed. */
bool Rv32I2cDone(Rv32I2c device);

/* Whether the slave failed to acknowledge. */
bool Rv32I2cNack(Rv32I2c device);

/* Whether arbitration was lost. */
bool Rv32I2cArbitrationLost(Rv32I2c device);

/* Whether hardware rejected a command. */
bool Rv32I2cRejected(Rv32I2c device);

/* Clear only sticky completion/error flags (W1C). */
void Rv32I2cClearEvents(Rv32I2c device);

/* Configure a validated I2C clock divider. */
bool Rv32I2cSetDivider(Rv32I2c device, uint16_t divider);

/* Submit one valid bus action without waiting. */
bool Rv32I2cCommand(Rv32I2c device, uint8_t actions, uint8_t value);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cStartWrite(Rv32I2c device, uint8_t value);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cWriteByte(Rv32I2c device, uint8_t value);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cWriteStop(Rv32I2c device, uint8_t value);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cReadAck(Rv32I2c device);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cReadStop(Rv32I2c device);

/* Queue this I2C bus action; disabled/busy/closed-bus state can block it. */
bool Rv32I2cStop(Rv32I2c device);

/* Read the byte from the last completed read command. */
uint8_t Rv32I2cReceivedByte(Rv32I2c device);

#endif
