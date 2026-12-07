/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_adc.h"

#include <rv32_adc_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_ADC_BASES;
static const size_t kInstanceCount = RV32_ADC_INSTANCE_COUNT;
static constexpr uint32_t kBackendValues[] = RV32_ADC_BACKEND;
static constexpr uint32_t kChannelsValues[] = RV32_ADC_CHANNELS;

bool Rv32AdcValid(Rv32Adc device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 43 &&
           (device.backend <= 1 && device.channels > 0 &&
            device.channels <= (device.backend == 1 ? 18u : 8u) &&
            device.base <= UINTPTR_MAX - (device.backend == 1 ? 103u : 43u));
}

size_t Rv32AdcInstanceCount(void) { return kInstanceCount; }

Rv32Adc Rv32AdcNew(size_t instance) {
    Rv32Adc device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.backend = kBackendValues[instance];
        device.channels = kChannelsValues[instance];
    }

    if (!Rv32AdcValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Adc device, size_t word) {
    return Rv32AdcValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Adc device, size_t word, uint32_t value) {
    if (Rv32AdcValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Adc device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

size_t Rv32AdcChannelCount(Rv32Adc device) {
    return Rv32AdcValid(device) ? device.channels : 0;
}

bool Rv32AdcBusy(Rv32Adc device) {
    return (ReadReg(device, device.backend == 1 ? 3 : 9) & 1u) != 0;
}

bool Rv32AdcDone(Rv32Adc device) {
    return (ReadReg(device, device.backend == 1 ? 3 : 9) & 2u) != 0;
}

void Rv32AdcContinuous(Rv32Adc device, bool enabled) {
    UpdateReg(device, device.backend == 1 ? 0 : 8, device.backend == 1 ? 3 : 1,
              enabled ? (device.backend == 1 ? 3 : 1) : 0);
}

void Rv32AdcEnableInterrupt(Rv32Adc device, bool enabled) {
    uint32_t bit = device.backend == 1 ? 4u : 2u;

    UpdateReg(device, device.backend == 1 ? 0 : 8, bit, enabled ? bit : 0);
}

bool Rv32AdcStart(Rv32Adc device) {
    if (!Rv32AdcValid(device) || Rv32AdcBusy(device)) {
        return false;
    }

    size_t control = device.backend == 1 ? 0u : 8u;
    uint32_t value = ReadReg(device, control);

    WriteReg(device, control, device.backend == 1 ? value | 9u : value | 4u);

    return true;
}

void Rv32AdcClearEvents(Rv32Adc device) {
    WriteReg(device, device.backend == 1 ? 3 : 9, device.backend == 1 ? 6 : 2);
}

uint32_t Rv32AdcReadChannel(Rv32Adc device, size_t index) {
    if (!Rv32AdcValid(device) || index >= device.channels) {
        return 0;
    }

    uint32_t value = ReadReg(device, device.backend == 1 ? 8u + index : index);

    if (device.backend == 0 && (ReadReg(device, 9) & 4u) != 0) {
        value |= 1u << 12;
    }

    return value & 0x3FFFu;
}

bool Rv32AdcSetMask(Rv32Adc device, uint32_t mask) {
    if (!Rv32AdcValid(device) || device.backend != 1 || mask > 0x3FFFFu ||
        Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 1, mask);

    return true;
}

bool Rv32AdcSetPeriod(Rv32Adc device, uint32_t cycles) {
    if (!Rv32AdcValid(device) || device.backend != 1 || cycles == 0 ||
        Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 2, cycles);

    return true;
}

bool Rv32AdcSetSerialDivider(Rv32Adc device, uint16_t divider) {
    if (!Rv32AdcValid(device) || device.backend != 0 || Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 10, divider);

    return true;
}
