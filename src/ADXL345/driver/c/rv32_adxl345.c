/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_adxl345.h"

#include <rv32_adxl345_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_ADXL345_BASES;
static const size_t kInstanceCount = RV32_ADXL345_INSTANCE_COUNT;

bool Rv32Adxl345Valid(Rv32Adxl345 device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 31;
}

size_t Rv32Adxl345InstanceCount(void) { return kInstanceCount; }

Rv32Adxl345 Rv32Adxl345New(size_t instance) {
    Rv32Adxl345 device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32Adxl345Valid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Adxl345 device, size_t word) {
    return Rv32Adxl345Valid(device) ? Rv32MmioRead32(device.base + word * 4u)
                                    : 0;
}

static void WriteReg(Rv32Adxl345 device, size_t word, uint32_t value) {
    if (Rv32Adxl345Valid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Adxl345 device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

int32_t Rv32Adxl345X(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 0); }

int32_t Rv32Adxl345Y(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 1); }

int32_t Rv32Adxl345Z(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 2); }

bool Rv32Adxl345Busy(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32Adxl345SampleReady(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32Adxl345ValidSample(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 2)) != 0;
}

bool Rv32Adxl345Configured(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 3)) != 0;
}

void Rv32Adxl345ClearEvents(Rv32Adxl345 device) {
    WriteReg(device, 3, UINT32_C(50));
}

void Rv32Adxl345Enable(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32Adxl345EnableInterrupt(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32Adxl345FullResolution(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

void Rv32Adxl345InterruptTriggered(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(32), enabled ? UINT32_C(32) : 0);
}

uint8_t Rv32Adxl345DeviceId(Rv32Adxl345 device) {
    return (uint8_t)(ReadReg(device, 6) & UINT32_C(255));
}

void Rv32Adxl345SetDivider(Rv32Adxl345 device, uint16_t value) {
    WriteReg(device, 7, value);
}

bool Rv32Adxl345SetRange(Rv32Adxl345 device, uint8_t value) {
    if (!Rv32Adxl345Valid(device) || value > 3u) {
        return false;
    }

    UpdateReg(device, 4, UINT32_C(12), (uint32_t)value << 2);

    return true;
}

bool Rv32Adxl345SetRate(Rv32Adxl345 device, uint8_t value) {
    if (!Rv32Adxl345Valid(device) || value > 15u) {
        return false;
    }

    UpdateReg(device, 4, UINT32_C(3840), (uint32_t)value << 8);

    return true;
}

bool Rv32Adxl345SetPeriod(Rv32Adxl345 device, uint32_t value) {
    if (!Rv32Adxl345Valid(device) || value > 16777215u || value == 0) {
        return false;
    }

    UpdateReg(device, 5, UINT32_C(16777215), (uint32_t)value << 0);

    return true;
}
