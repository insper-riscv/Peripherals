/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_hdmi.h"

#include <rv32_hdmi_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_HDMI_BASES;
static const size_t kInstanceCount = RV32_HDMI_INSTANCE_COUNT;
static constexpr uint32_t kFramebufferOffsetValues[] =
    RV32_HDMI_FRAMEBUFFER_OFFSET;
static constexpr uint32_t kWindowBytesValues[] = RV32_HDMI_WINDOW_BYTES;

bool Rv32HdmiValid(Rv32Hdmi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 59 &&
           (device.framebuffer_offset >= 2048 &&
            device.window_bytes > device.framebuffer_offset &&
            device.base <= UINTPTR_MAX - device.window_bytes);
}

size_t Rv32HdmiInstanceCount(void) { return kInstanceCount; }

Rv32Hdmi Rv32HdmiNew(size_t instance) {
    Rv32Hdmi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.framebuffer_offset = kFramebufferOffsetValues[instance];
        device.window_bytes = kWindowBytesValues[instance];
    }

    if (!Rv32HdmiValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Hdmi device, size_t word) {
    return Rv32HdmiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Hdmi device, size_t word, uint32_t value) {
    if (Rv32HdmiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Hdmi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32HdmiEnable(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

bool Rv32HdmiVerticalSync(Rv32Hdmi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32HdmiVerticalBlank(Rv32Hdmi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

uint32_t Rv32HdmiFrameCount(Rv32Hdmi device) {
    return (uint32_t)ReadReg(device, 2);
}

uint16_t Rv32HdmiWidth(Rv32Hdmi device) {
    return (uint16_t)(ReadReg(device, 3) & UINT32_C(65535));
}

uint16_t Rv32HdmiHeight(Rv32Hdmi device) {
    return (uint16_t)((ReadReg(device, 3) >> 16) & UINT32_C(65535));
}

uint8_t Rv32HdmiPixelBits(Rv32Hdmi device) {
    return (uint8_t)(ReadReg(device, 4) & UINT32_C(255));
}

uint8_t Rv32HdmiChannelBits(Rv32Hdmi device) {
    return (uint8_t)((ReadReg(device, 4) >> 16) & UINT32_C(255));
}

bool Rv32HdmiIndexed(Rv32Hdmi device) {
    return (ReadReg(device, 4) & (UINT32_C(1) << 24)) != 0;
}

size_t Rv32HdmiWordCount(Rv32Hdmi device) {
    uint32_t bits = Rv32HdmiPixelBits(device);
    uint32_t width = Rv32HdmiWidth(device);
    uint32_t height = Rv32HdmiHeight(device);

    if ((bits != 8 && bits != 16 && bits != 32) || width == 0 || height == 0 ||
        !Rv32HdmiValid(device)) {
        return 0;
    }

    uint64_t count = (((uint64_t)width * bits + 31u) / 32u) * height;
    size_t capacity = (device.window_bytes - device.framebuffer_offset) / 4u;

    return count <= capacity ? (size_t)count : 0;
}

bool Rv32HdmiWriteWord(Rv32Hdmi device, size_t index, uint32_t value) {
    if (!Rv32HdmiValid(device) || index >= Rv32HdmiWordCount(device)) {
        return false;
    }

    Rv32MmioWrite32(device.base + device.framebuffer_offset + 4u * index,
                    value);

    return true;
}

bool Rv32HdmiPaletteWrite(Rv32Hdmi device, uint8_t index, uint8_t red,
                          uint8_t green, uint8_t blue) {
    uint8_t bits = Rv32HdmiChannelBits(device);

    if (!Rv32HdmiValid(device) || !Rv32HdmiIndexed(device) || bits == 0 ||
        bits > 10) {
        return false;
    }

    uint32_t maximum = (UINT32_C(1) << bits) - 1u;
    uint32_t r = (uint32_t)red * maximum / 255u;
    uint32_t g = (uint32_t)green * maximum / 255u;
    uint32_t b = (uint32_t)blue * maximum / 255u;

    WriteReg(device, 256u + index, (r << (2u * bits)) | (g << bits) | b);

    return true;
}

uint32_t Rv32HdmiMode(Rv32Hdmi device) { return (uint32_t)ReadReg(device, 8); }

uint32_t Rv32HdmiPixelClockKhz(Rv32Hdmi device) {
    return (uint32_t)ReadReg(device, 14);
}

bool Rv32HdmiTransmitterInterrupt(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32HdmiInitializing(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32HdmiInitialized(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 2)) != 0;
}

bool Rv32HdmiInitializationNack(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32HdmiHasInitialization(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 4)) != 0;
}

void Rv32HdmiFrameInterrupt(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 10, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32HdmiTransmitterIrqEnable(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 10, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32HdmiClearEvents(Rv32Hdmi device) { WriteReg(device, 11, UINT32_C(3)); }

bool Rv32HdmiRestartInitialization(Rv32Hdmi device) {
    if (!Rv32HdmiValid(device) || !Rv32HdmiHasInitialization(device) ||
        Rv32HdmiInitializing(device)) {
        return false;
    }

    WriteReg(device, 12, 1);

    return true;
}
