/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_sd_spi.h"

#include <rv32_sd_spi_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_SD_SPI_BASES;
static const size_t kInstanceCount = RV32_SD_SPI_INSTANCE_COUNT;

bool Rv32SdSpiValid(Rv32SdSpi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

size_t Rv32SdSpiInstanceCount(void) { return kInstanceCount; }

Rv32SdSpi Rv32SdSpiNew(size_t instance) {
    Rv32SdSpi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32SdSpiValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32SdSpi device, size_t word) {
    return Rv32SdSpiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32SdSpi device, size_t word, uint32_t value) {
    if (Rv32SdSpiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32SdSpi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

bool Rv32SdSpiBusy(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32SdSpiTxReady(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32SdSpiRxReady(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

uint8_t Rv32SdSpiReceiveLevel(Rv32SdSpi device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

uint8_t Rv32SdSpiTransmitLevel(Rv32SdSpi device) {
    return (uint8_t)((ReadReg(device, 2) >> 16) & UINT32_C(255));
}

bool Rv32SdSpiTryRead(Rv32SdSpi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 2) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 1);

    return true;
}

bool Rv32SdSpiTryWrite(Rv32SdSpi device, uint8_t value) {
    if (!Rv32SdSpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

void Rv32SdSpiClearEvents(Rv32SdSpi device) {
    WriteReg(device, 2, UINT32_C(224));
}

void Rv32SdSpiSetDivider(Rv32SdSpi device, uint16_t value) {
    WriteReg(device, 4, value);
}

void Rv32SdSpiReceiveInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32SdSpiEmptyInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32SdSpiDoneInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32SdSpiErrorInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

bool Rv32SdSpiSelect(Rv32SdSpi device, bool enabled) {
    if (!Rv32SdSpiValid(device) || Rv32SdSpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 3, 1, enabled ? 1u : 0u);

    return true;
}
