/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_i2c.h"

#include <rv32_i2c_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_I2C_BASES;
static const size_t kInstanceCount = RV32_I2C_INSTANCE_COUNT;

bool Rv32I2cValid(Rv32I2c device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23;
}

size_t Rv32I2cInstanceCount(void) { return kInstanceCount; }

Rv32I2c Rv32I2cNew(size_t instance) {
    Rv32I2c device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32I2cValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32I2c device, size_t word) {
    return Rv32I2cValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32I2c device, size_t word, uint32_t value) {
    if (Rv32I2cValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32I2c device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32I2cEnable(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32I2cDoneInterrupt(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32I2cErrorInterrupt(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32I2cAbort(Rv32I2c device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(7)) | (UINT32_C(1) << 3));
}

bool Rv32I2cBusy(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32I2cBusActive(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32I2cDone(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 2)) != 0;
}

bool Rv32I2cNack(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32I2cArbitrationLost(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 4)) != 0;
}

bool Rv32I2cRejected(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 5)) != 0;
}

void Rv32I2cClearEvents(Rv32I2c device) { WriteReg(device, 5, UINT32_C(60)); }

bool Rv32I2cSetDivider(Rv32I2c device, uint16_t divider) {
    if (divider < 2 || !Rv32I2cValid(device)) {
        return false;
    }

    WriteReg(device, 1, divider);

    return true;
}

bool Rv32I2cCommand(Rv32I2c device, uint8_t actions, uint8_t value) {
    if (!Rv32I2cValid(device) || (ReadReg(device, 0) & 1u) == 0 ||
        Rv32I2cBusy(device) || (actions & 0x0Fu) == 0 ||
        (actions & 0xE0u) != 0 || (actions & 0x0Cu) == 0x0Cu ||
        ((actions & 1u) == 0 && !Rv32I2cBusActive(device))) {
        return false;
    }

    WriteReg(device, 5, 60);
    WriteReg(device, 3, value);
    WriteReg(device, 2, actions);

    return true;
}

bool Rv32I2cStartWrite(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 9, value);
}

bool Rv32I2cWriteByte(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 8, value);
}

bool Rv32I2cWriteStop(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 10, value);
}

bool Rv32I2cReadAck(Rv32I2c device) { return Rv32I2cCommand(device, 4, 0); }

bool Rv32I2cReadStop(Rv32I2c device) { return Rv32I2cCommand(device, 22, 0); }

bool Rv32I2cStop(Rv32I2c device) { return Rv32I2cCommand(device, 2, 0); }

uint8_t Rv32I2cReceivedByte(Rv32I2c device) {
    return (uint8_t)ReadReg(device, 4);
}
