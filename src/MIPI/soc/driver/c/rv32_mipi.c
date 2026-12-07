/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_mipi.h"

#include <rv32_mipi_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_MIPI_BASES;
static const size_t kInstanceCount = RV32_MIPI_INSTANCE_COUNT;

bool Rv32MipiValid(Rv32Mipi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 39;
}

size_t Rv32MipiInstanceCount(void) { return kInstanceCount; }

Rv32Mipi Rv32MipiNew(size_t instance) {
    Rv32Mipi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32MipiValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Mipi device, size_t word) {
    return Rv32MipiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Mipi device, size_t word, uint32_t value) {
    if (Rv32MipiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Mipi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32MipiEnable(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32MipiFrameInterrupt(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32MipiErrorInterrupt(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

bool Rv32MipiBusy(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32MipiReady(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32MipiHasError(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

void Rv32MipiClearEvents(Rv32Mipi device) { WriteReg(device, 1, UINT32_C(6)); }

uint32_t Rv32MipiFrameCount(Rv32Mipi device) {
    return (uint32_t)ReadReg(device, 2);
}

uint16_t Rv32MipiWidth(Rv32Mipi device) {
    return (uint16_t)(ReadReg(device, 4) & UINT32_C(65535));
}

uint16_t Rv32MipiHeight(Rv32Mipi device) {
    return (uint16_t)((ReadReg(device, 4) >> 16) & UINT32_C(65535));
}

bool Rv32MipiStart(Rv32Mipi device) {
    if (!Rv32MipiValid(device) || Rv32MipiBusy(device) ||
        (ReadReg(device, 0) & 8u) == 0) {
        return false;
    }

    WriteReg(device, 0, (ReadReg(device, 0) & 14u) | 1u);

    return true;
}

size_t Rv32MipiWordCount(Rv32Mipi device) {
    return ((size_t)Rv32MipiWidth(device) * Rv32MipiHeight(device) + 3u) / 4u;
}

bool Rv32MipiReadWords(Rv32Mipi device, size_t first, uint32_t* words,
                       size_t count) {
    size_t capacity = Rv32MipiWordCount(device);

    if (!Rv32MipiValid(device) || words == nullptr || Rv32MipiBusy(device) ||
        first > capacity || count > capacity - first) {
        return false;
    }

    WriteReg(device, 5, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 6);
    }

    return true;
}

bool Rv32MipiConfigure(Rv32Mipi device, uint8_t data_type, uint8_t line_step) {
    if (!Rv32MipiValid(device) || data_type < 16 || data_type > 63 ||
        line_step == 0 || Rv32MipiBusy(device)) {
        return false;
    }

    WriteReg(device, 3, data_type | ((uint32_t)line_step << 8));

    return true;
}

void Rv32MipiClearErrorCounts(Rv32Mipi device) {
    WriteReg(device, 8, UINT32_C(0));
}
