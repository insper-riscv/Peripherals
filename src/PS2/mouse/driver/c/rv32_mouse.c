/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_mouse.h"

#include <rv32_mouse_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_MOUSE_BASES;
static const size_t kInstanceCount = RV32_MOUSE_INSTANCE_COUNT;

bool Rv32MouseValid(Rv32Mouse device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

size_t Rv32MouseInstanceCount(void) { return kInstanceCount; }

Rv32Mouse Rv32MouseNew(size_t instance) {
    Rv32Mouse device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32MouseValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Mouse device, size_t word) {
    return Rv32MouseValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Mouse device, size_t word, uint32_t value) {
    if (Rv32MouseValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Mouse device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

uint32_t Rv32MouseReadStatusClear(Rv32Mouse device) {
    return (uint32_t)ReadReg(device, 0);
}

int32_t Rv32MouseTakeDx(Rv32Mouse device) {
    return (int32_t)ReadReg(device, 1);
}

int32_t Rv32MouseTakeDy(Rv32Mouse device) {
    return (int32_t)ReadReg(device, 2);
}

uint8_t Rv32MouseButtons(Rv32Mouse device) {
    return (uint8_t)(ReadReg(device, 3) & UINT32_C(7));
}

void Rv32MouseEnableInterrupt(Rv32Mouse device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32MouseReinitialize(Rv32Mouse device) {
    WriteReg(device, 4,
             (ReadReg(device, 4) & UINT32_C(1)) | (UINT32_C(1) << 1));
}
