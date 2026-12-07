/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_spi.h"

#include <rv32_spi_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_SPI_BASES;
static const size_t kInstanceCount = RV32_SPI_INSTANCE_COUNT;
static constexpr uint32_t kSelectCountValues[] = RV32_SPI_SELECT_COUNT;
static constexpr uint32_t kWordBitsValues[] = RV32_SPI_WORD_BITS;

bool Rv32SpiValid(Rv32Spi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23 &&
           (device.select_count > 0 && device.select_count <= 64 &&
            device.word_bits > 0 && device.word_bits <= 32);
}

size_t Rv32SpiInstanceCount(void) { return kInstanceCount; }

Rv32Spi Rv32SpiNew(size_t instance) {
    Rv32Spi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.select_count = kSelectCountValues[instance];
        device.word_bits = kWordBitsValues[instance];
    }

    if (!Rv32SpiValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Spi device, size_t word) {
    return Rv32SpiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Spi device, size_t word, uint32_t value) {
    if (Rv32SpiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Spi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

bool Rv32SpiBusy(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32SpiTxReady(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32SpiRxReady(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

uint8_t Rv32SpiReceiveLevel(Rv32Spi device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

uint8_t Rv32SpiTransmitLevel(Rv32Spi device) {
    return (uint8_t)((ReadReg(device, 2) >> 16) & UINT32_C(255));
}

bool Rv32SpiTryRead(Rv32Spi device, uint32_t* value) {
    if (value == nullptr || (ReadReg(device, 2) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint32_t)ReadReg(device, 1);

    return true;
}

bool Rv32SpiTryWrite(Rv32Spi device, uint32_t value) {
    if (!Rv32SpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

bool Rv32SpiTryListen(Rv32Spi device, uint32_t value) {
    if (!Rv32SpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 5, (uint32_t)value);

    return true;
}

void Rv32SpiClearEvents(Rv32Spi device) { WriteReg(device, 2, UINT32_C(224)); }

void Rv32SpiSetDivider(Rv32Spi device, uint16_t value) {
    WriteReg(device, 4, value);
}

void Rv32SpiReceiveInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32SpiEmptyInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32SpiDoneInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32SpiErrorInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

bool Rv32SpiConfigure(Rv32Spi device, uint8_t mode, uint8_t bits,
                      bool lsb_first) {
    if (!Rv32SpiValid(device) || mode > 3 || bits == 0 ||
        bits > device.word_bits || Rv32SpiBusy(device)) {
        return false;
    }

    uint32_t value = ((uint32_t)(mode >> 1) << 5) |
                     ((uint32_t)(mode & 1u) << 6) | ((uint32_t)lsb_first << 7) |
                     ((uint32_t)bits << 8);

    UpdateReg(device, 3, UINT32_C(0x3FE0), value);

    return true;
}

bool Rv32SpiSelect(Rv32Spi device, size_t index, bool asserted) {
    if (!Rv32SpiValid(device) || index >= device.select_count ||
        Rv32SpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 3, UINT32_C(0x3F0001),
              ((uint32_t)index << 16) | (uint32_t)asserted);

    return true;
}
