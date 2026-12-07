/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_keyboard.h"

#include <rv32_keyboard_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_KEYBOARD_BASES;
static const size_t kInstanceCount = RV32_KEYBOARD_INSTANCE_COUNT;

bool Rv32KeyboardValid(Rv32Keyboard device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 15;
}

size_t Rv32KeyboardInstanceCount(void) { return kInstanceCount; }

Rv32Keyboard Rv32KeyboardNew(size_t instance) {
    Rv32Keyboard device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32KeyboardValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Keyboard device, size_t word) {
    return Rv32KeyboardValid(device) ? Rv32MmioRead32(device.base + word * 4u)
                                     : 0;
}

static void WriteReg(Rv32Keyboard device, size_t word, uint32_t value) {
    if (Rv32KeyboardValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Keyboard device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

bool Rv32KeyboardTryRead(Rv32Keyboard device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 0);

    return true;
}

bool Rv32KeyboardTryCommand(Rv32Keyboard device, uint8_t value) {
    if (!Rv32KeyboardValid(device) || (ReadReg(device, 1) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 2, (uint32_t)value);

    return true;
}

uint8_t Rv32KeyboardQueueLevel(Rv32Keyboard device) {
    return (uint8_t)((ReadReg(device, 1) >> 8) & UINT32_C(255));
}

bool Rv32KeyboardReady(Rv32Keyboard device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

void Rv32KeyboardReceiveInterrupt(Rv32Keyboard device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32KeyboardErrorInterrupt(Rv32Keyboard device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32KeyboardClearErrors(Rv32Keyboard device) {
    WriteReg(device, 1, UINT32_C(44));
}
