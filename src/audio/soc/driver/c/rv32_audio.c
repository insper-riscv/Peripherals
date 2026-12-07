/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_audio.h"

#include <rv32_audio_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_AUDIO_BASES;
static const size_t kInstanceCount = RV32_AUDIO_INSTANCE_COUNT;

bool Rv32AudioValid(Rv32Audio device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 55;
}

size_t Rv32AudioInstanceCount(void) { return kInstanceCount; }

Rv32Audio Rv32AudioNew(size_t instance) {
    Rv32Audio device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32AudioValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Audio device, size_t word) {
    return Rv32AudioValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Audio device, size_t word, uint32_t value) {
    if (Rv32AudioValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Audio device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32AudioPlayback(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32AudioRecording(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32AudioTransmitInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32AudioReceiveInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32AudioErrorInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

void Rv32AudioClocks(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(32), enabled ? UINT32_C(32) : 0);
}

void Rv32AudioTone(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(64), enabled ? UINT32_C(64) : 0);
}

bool Rv32AudioTxReady(Rv32Audio device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32AudioRxReady(Rv32Audio device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32AudioTryWrite(Rv32Audio device, int32_t value) {
    if (!Rv32AudioValid(device) || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    WriteReg(device, 3, (uint32_t)value);

    return true;
}

bool Rv32AudioTryRead(Rv32Audio device, int32_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(2)) == 0) {
        return false;
    }

    *value = (int32_t)ReadReg(device, 4);

    return true;
}

void Rv32AudioClearErrors(Rv32Audio device) {
    WriteReg(device, 1, UINT32_C(112));
}

uint16_t Rv32AudioPlaybackDepth(Rv32Audio device) {
    return (uint16_t)(ReadReg(device, 12) & UINT32_C(65535));
}

uint16_t Rv32AudioRecordingDepth(Rv32Audio device) {
    return (uint16_t)((ReadReg(device, 12) >> 16) & UINT32_C(65535));
}

void Rv32AudioSetXckStep(Rv32Audio device, uint32_t value) {
    WriteReg(device, 6, value);
}

void Rv32AudioSetXckModulus(Rv32Audio device, uint32_t value) {
    WriteReg(device, 7, value);
}

void Rv32AudioSetBitDivider(Rv32Audio device, uint16_t value) {
    WriteReg(device, 8, value);
}

void Rv32AudioSetSlotBits(Rv32Audio device, uint16_t value) {
    WriteReg(device, 9, value);
}

void Rv32AudioSetToneHalfPeriod(Rv32Audio device, uint16_t value) {
    WriteReg(device, 10, value);
}

void Rv32AudioSetToneAmplitude(Rv32Audio device, uint16_t value) {
    WriteReg(device, 11, value);
}

bool Rv32AudioSetSampleWidth(Rv32Audio device, uint8_t code) {
    if (code > 2 || !Rv32AudioValid(device)) {
        return false;
    }

    UpdateReg(device, 0, 0x300, (uint32_t)code << 8);

    return true;
}
