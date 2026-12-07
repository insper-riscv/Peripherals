/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_sd.h"

#include <rv32_sd_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_SD_BASES;
static const size_t kInstanceCount = RV32_SD_INSTANCE_COUNT;

bool Rv32SdValid(Rv32Sd device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 51;
}

size_t Rv32SdInstanceCount(void) { return kInstanceCount; }

Rv32Sd Rv32SdNew(size_t instance) {
    Rv32Sd device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32SdValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Sd device, size_t word) {
    return Rv32SdValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Sd device, size_t word, uint32_t value) {
    if (Rv32SdValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Sd device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

bool Rv32SdCommandBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32SdDataBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32SdCommandDone(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 2)) != 0;
}

bool Rv32SdDataDone(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32SdCardBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 4)) != 0;
}

uint32_t Rv32SdErrors(Rv32Sd device) { return (uint32_t)ReadReg(device, 7); }

void Rv32SdClearEvents(Rv32Sd device) { WriteReg(device, 6, UINT32_C(12)); }

void Rv32SdClearErrors(Rv32Sd device) { WriteReg(device, 7, UINT32_C(1023)); }

void Rv32SdClockEnable(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32SdWideBus(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32SdCommandInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32SdDataInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32SdErrorInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

void Rv32SdAbort(Rv32Sd device) {
    WriteReg(device, 8,
             (ReadReg(device, 8) & UINT32_C(31)) | (UINT32_C(1) << 8));
}

void Rv32SdSetDivider(Rv32Sd device, uint16_t value) {
    WriteReg(device, 9, value);
}

bool Rv32SdSetTimeout(Rv32Sd device, uint32_t clocks) {
    if (!Rv32SdValid(device) || clocks == 0 || clocks > 0xFFFFFFu) {
        return false;
    }

    WriteReg(device, 10, clocks);

    return true;
}

bool Rv32SdCommand(Rv32Sd device, uint8_t index, uint32_t argument,
                   uint8_t response, bool wait_busy, uint8_t data_direction) {
    if (!Rv32SdValid(device) || index > 63 || response > 3 ||
        data_direction > 2 || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    uint32_t value =
        index | ((uint32_t)response << 6) | ((uint32_t)wait_busy << 8);

    if (data_direction != 0) {
        value |= (1u << 9) | ((uint32_t)(data_direction == 2) << 10);
    }

    WriteReg(device, 0, argument);
    WriteReg(device, 1, value);

    return true;
}

uint32_t Rv32SdResponse0(Rv32Sd device) { return (uint32_t)ReadReg(device, 2); }

uint32_t Rv32SdResponse1(Rv32Sd device) { return (uint32_t)ReadReg(device, 3); }

uint32_t Rv32SdResponse2(Rv32Sd device) { return (uint32_t)ReadReg(device, 4); }

uint32_t Rv32SdResponse3(Rv32Sd device) { return (uint32_t)ReadReg(device, 5); }

bool Rv32SdReadBuffer(Rv32Sd device, size_t first, uint32_t* words,
                      size_t count) {
    if (!Rv32SdValid(device) || words == nullptr || first > 128 ||
        count > 128 - first || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    WriteReg(device, 12, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 11);
    }

    return true;
}

bool Rv32SdWriteBuffer(Rv32Sd device, size_t first, const uint32_t* words,
                       size_t count) {
    if (!Rv32SdValid(device) || words == nullptr || first > 128 ||
        count > 128 - first || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    WriteReg(device, 12, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        WriteReg(device, 11, words[index]);
    }

    return true;
}
