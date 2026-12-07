/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_lcd.h"

#include <rv32_lcd_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_LCD_BASES;
static const size_t kInstanceCount = RV32_LCD_INSTANCE_COUNT;

bool Rv32LcdValid(Rv32Lcd device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23;
}

size_t Rv32LcdInstanceCount(void) { return kInstanceCount; }

Rv32Lcd Rv32LcdNew(size_t instance) {
    Rv32Lcd device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32LcdValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Lcd device, size_t word) {
    return Rv32LcdValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Lcd device, size_t word, uint32_t value) {
    if (Rv32LcdValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Lcd device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

bool Rv32LcdBusy(Rv32Lcd device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32LcdInitializing(Rv32Lcd device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

uint8_t Rv32LcdQueueLevel(Rv32Lcd device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

void Rv32LcdEmptyInterrupt(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32LcdBusyPolling(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32LcdPower(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32LcdBacklight(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32LcdClearErrors(Rv32Lcd device) { WriteReg(device, 2, UINT32_C(48)); }

bool Rv32LcdTryCommand(Rv32Lcd device, uint8_t value) {
    if (!Rv32LcdValid(device) || (ReadReg(device, 2) & UINT32_C(2)) != 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

bool Rv32LcdTryWrite(Rv32Lcd device, uint8_t value) {
    if (!Rv32LcdValid(device) || (ReadReg(device, 2) & UINT32_C(2)) != 0) {
        return false;
    }

    WriteReg(device, 1, (uint32_t)value);

    return true;
}

bool Rv32LcdClear(Rv32Lcd device) { return Rv32LcdTryCommand(device, 1); }

bool Rv32LcdCursor(Rv32Lcd device, size_t row, size_t column) {
    if (row >= 2 || column >= 16) {
        return false;
    }

    return Rv32LcdTryCommand(
        device, (uint8_t)(0x80u | (row == 0 ? 0u : 0x40u) | column));
}
