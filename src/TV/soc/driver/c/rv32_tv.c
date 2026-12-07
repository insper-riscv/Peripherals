/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_tv.h"

#include <rv32_tv_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_TV_BASES;
static const size_t kInstanceCount = RV32_TV_INSTANCE_COUNT;

bool Rv32TvValid(Rv32Tv device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 35;
}

size_t Rv32TvInstanceCount(void) { return kInstanceCount; }

Rv32Tv Rv32TvNew(size_t instance) {
    Rv32Tv device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32TvValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Tv device, size_t word) {
    return Rv32TvValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Tv device, size_t word, uint32_t value) {
    if (Rv32TvValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Tv device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32TvEnable(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32TvFrameInterrupt(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32TvErrorInterrupt(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

bool Rv32TvBusy(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32TvReady(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32TvHasError(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

void Rv32TvClearEvents(Rv32Tv device) { WriteReg(device, 1, UINT32_C(6)); }

uint32_t Rv32TvFrameCount(Rv32Tv device) {
    return (uint32_t)ReadReg(device, 2);
}

uint16_t Rv32TvWidth(Rv32Tv device) {
    return (uint16_t)(ReadReg(device, 5) & UINT32_C(65535));
}

uint16_t Rv32TvHeight(Rv32Tv device) {
    return (uint16_t)((ReadReg(device, 5) >> 16) & UINT32_C(65535));
}

bool Rv32TvStart(Rv32Tv device) {
    if (!Rv32TvValid(device) || Rv32TvBusy(device) ||
        (ReadReg(device, 0) & 8u) == 0) {
        return false;
    }

    WriteReg(device, 0, (ReadReg(device, 0) & 14u) | 1u);

    return true;
}

size_t Rv32TvWordCount(Rv32Tv device) {
    return ((size_t)Rv32TvWidth(device) * Rv32TvHeight(device) + 1u) / 2u;
}

bool Rv32TvReadWords(Rv32Tv device, size_t first, uint32_t* words,
                     size_t count) {
    size_t capacity = Rv32TvWordCount(device);

    if (!Rv32TvValid(device) || words == nullptr || Rv32TvBusy(device) ||
        first > capacity || count > capacity - first) {
        return false;
    }

    WriteReg(device, 6, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 7);
    }

    return true;
}

bool Rv32TvSetDecimation(Rv32Tv device, uint8_t x, uint8_t y) {
    if (!Rv32TvValid(device) || x == 0 || y == 0 || Rv32TvBusy(device)) {
        return false;
    }

    WriteReg(device, 3, x | ((uint32_t)y << 8));

    return true;
}
