/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_wifi.h"

#include <rv32_wifi_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_WIFI_BASES;
static const size_t kInstanceCount = RV32_WIFI_INSTANCE_COUNT;

bool Rv32WifiValid(Rv32Wifi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 79;
}

size_t Rv32WifiInstanceCount(void) { return kInstanceCount; }

Rv32Wifi Rv32WifiNew(size_t instance) {
    Rv32Wifi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32WifiValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Wifi device, size_t word) {
    return Rv32WifiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Wifi device, size_t word, uint32_t value) {
    if (Rv32WifiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Wifi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32WifiRun(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32WifiBootloaderMode(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32WifiRiseInterrupt(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32WifiFallInterrupt(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

bool Rv32WifiAcknowledge(Rv32Wifi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32WifiResetting(Rv32Wifi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 3)) != 0;
}

void Rv32WifiClearEvents(Rv32Wifi device) { WriteReg(device, 1, UINT32_C(6)); }

void Rv32WifiResetPulse(Rv32Wifi device) { WriteReg(device, 2, UINT32_C(1)); }

bool Rv32WifiSpiBusy(Rv32Wifi device) {
    return (ReadReg(device, 10) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32WifiSpiTryRead(Rv32Wifi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 10) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 9);

    return true;
}

bool Rv32WifiSpiTryWrite(Rv32Wifi device, uint8_t value) {
    if (!Rv32WifiValid(device) || (ReadReg(device, 10) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 8, (uint32_t)value);

    return true;
}

void Rv32WifiSpiSetDivider(Rv32Wifi device, uint16_t value) {
    WriteReg(device, 12, value);
}

bool Rv32WifiSpiSelect(Rv32Wifi device, bool selected) {
    if (!Rv32WifiValid(device) || Rv32WifiSpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 11, 1, selected ? 1u : 0u);

    return true;
}

bool Rv32WifiUartTryRead(Rv32Wifi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 18) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 17);

    return true;
}

bool Rv32WifiUartTryWrite(Rv32Wifi device, uint8_t value) {
    if (!Rv32WifiValid(device) || (ReadReg(device, 18) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 16, (uint32_t)value);

    return true;
}

void Rv32WifiSpiClearEvents(Rv32Wifi device) {
    WriteReg(device, 10, UINT32_C(224));
}

void Rv32WifiUartClearErrors(Rv32Wifi device) {
    WriteReg(device, 18, UINT32_C(12));
}
