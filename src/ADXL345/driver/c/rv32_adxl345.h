/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_ADXL345_H
#define RV32_ADXL345_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32Adxl345New; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
} Rv32Adxl345;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Adxl345 Rv32Adxl345New(size_t instance);
bool Rv32Adxl345Valid(Rv32Adxl345 device);
size_t Rv32Adxl345InstanceCount(void);

/* Read the signed raw axis sample; scaling depends on range/resolution. */
int32_t Rv32Adxl345X(Rv32Adxl345 device);

/* Read the signed raw axis sample; scaling depends on range/resolution. */
int32_t Rv32Adxl345Y(Rv32Adxl345 device);

/* Read the signed raw axis sample; scaling depends on range/resolution. */
int32_t Rv32Adxl345Z(Rv32Adxl345 device);

/* Whether a transaction is active or pending. */
bool Rv32Adxl345Busy(Rv32Adxl345 device);

/* Whether a new sample arrived since acknowledgement. */
bool Rv32Adxl345SampleReady(Rv32Adxl345 device);

/* Whether any sample has arrived since reset. */
bool Rv32Adxl345ValidSample(Rv32Adxl345 device);

/* Whether device configuration has completed. */
bool Rv32Adxl345Configured(Rv32Adxl345 device);

/* Clear SAMPLE and I2C NACK/arbitration flags without read-modify-write. */
void Rv32Adxl345ClearEvents(Rv32Adxl345 device);

/* Enable automatic device configuration and sampling. */
void Rv32Adxl345Enable(Rv32Adxl345 device, bool enabled);

/* Enable sample-available interrupts. */
void Rv32Adxl345EnableInterrupt(Rv32Adxl345 device, bool enabled);

/* Select full-resolution operation on the next configuration. */
void Rv32Adxl345FullResolution(Rv32Adxl345 device, bool enabled);

/* Use the external data-ready line instead of periodic sampling. */
void Rv32Adxl345InterruptTriggered(Rv32Adxl345 device, bool enabled);

/* Read the identifier returned by the chip. */
uint8_t Rv32Adxl345DeviceId(Rv32Adxl345 device);

/* Set the serial clock divider; I2C hardware clamps values below two. */
void Rv32Adxl345SetDivider(Rv32Adxl345 device, uint16_t value);

/* Apply a validated accelerometer configuration value. */
bool Rv32Adxl345SetRange(Rv32Adxl345 device, uint8_t value);

/* Apply a validated accelerometer configuration value. */
bool Rv32Adxl345SetRate(Rv32Adxl345 device, uint8_t value);

/* Apply a validated accelerometer configuration value. */
bool Rv32Adxl345SetPeriod(Rv32Adxl345 device, uint32_t value);

#endif
