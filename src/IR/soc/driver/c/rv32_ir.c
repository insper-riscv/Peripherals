/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_ir.h"

#include <rv32_ir_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_IR_BASES;
static const size_t kInstanceCount = RV32_IR_INSTANCE_COUNT;

bool Rv32IrValid(Rv32Ir device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

size_t Rv32IrInstanceCount(void) { return kInstanceCount; }

Rv32Ir Rv32IrNew(size_t instance) {
    Rv32Ir device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32IrValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Ir device, size_t word) {
    return Rv32IrValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Ir device, size_t word, uint32_t value) {
    if (Rv32IrValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Ir device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32IrEnable(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32IrFrameInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32IrErrorInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32IrExtendedAddresses(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32IrRawInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

void Rv32IrFlush(Rv32Ir device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(31)) | (UINT32_C(1) << 5));
}

bool Rv32IrReady(Rv32Ir device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

void Rv32IrClearEvents(Rv32Ir device) { WriteReg(device, 1, UINT32_C(44)); }

bool Rv32IrTryRead(Rv32Ir device, uint32_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint32_t)ReadReg(device, 2);

    return true;
}

uint32_t Rv32IrRawMarkCycles(Rv32Ir device) {
    return (uint32_t)ReadReg(device, 3);
}

uint32_t Rv32IrRawSpaceCycles(Rv32Ir device) {
    return (uint32_t)ReadReg(device, 4);
}
