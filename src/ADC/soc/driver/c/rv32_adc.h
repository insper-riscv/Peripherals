/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_ADC_H
#define RV32_ADC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32AdcNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
    uint32_t backend;
    uint32_t channels;
} Rv32Adc;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Adc Rv32AdcNew(size_t instance);
bool Rv32AdcValid(Rv32Adc device);
size_t Rv32AdcInstanceCount(void);

/* Number of channels of this converter backend. */
size_t Rv32AdcChannelCount(Rv32Adc device);

/* Whether a conversion sweep is active. */
bool Rv32AdcBusy(Rv32Adc device);

/* Whether a sweep completed since acknowledgement. */
bool Rv32AdcDone(Rv32Adc device);

/* Enable or stop continuous sweeps; an active conversion completes normally. */
void Rv32AdcContinuous(Rv32Adc device, bool enabled);

/* Enable the backend-specific sweep-done interrupt. */
void Rv32AdcEnableInterrupt(Rv32Adc device, bool enabled);

/* Start one sweep without waiting; busy hardware can block the request. */
bool Rv32AdcStart(Rv32Adc device);

/* Acknowledge only backend-defined W1C completion/error flags. */
void Rv32AdcClearEvents(Rv32Adc device);

/* Read a numbered channel; MAX10 VALID/OVERRUN are consumed by this read. */
uint32_t Rv32AdcReadChannel(Rv32Adc device, size_t index);

/* Select MAX10 scan channels while idle; external converters always scan all
 * eight. */
bool Rv32AdcSetMask(Rv32Adc device, uint32_t mask);

/* Set the MAX10 continuous-scan period while idle. */
bool Rv32AdcSetPeriod(Rv32Adc device, uint32_t cycles);

/* Set the external ADC serial divider while idle; unavailable on MAX10. */
bool Rv32AdcSetSerialDivider(Rv32Adc device, uint16_t divider);

#endif
