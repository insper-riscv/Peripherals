/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_video.h"

#include <rv32_video_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_VIDEO_BASES;
static const size_t kInstanceCount = RV32_VIDEO_INSTANCE_COUNT;
static constexpr uint32_t kFramebufferOffsetValues[] =
    RV32_VIDEO_FRAMEBUFFER_OFFSET;
static constexpr uint32_t kWindowBytesValues[] = RV32_VIDEO_WINDOW_BYTES;

bool Rv32VideoValid(Rv32Video device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19 &&
           (device.framebuffer_offset >= 2048 &&
            device.window_bytes > device.framebuffer_offset &&
            device.base <= UINTPTR_MAX - device.window_bytes);
}

size_t Rv32VideoInstanceCount(void) { return kInstanceCount; }

Rv32Video Rv32VideoNew(size_t instance) {
    Rv32Video device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.framebuffer_offset = kFramebufferOffsetValues[instance];
        device.window_bytes = kWindowBytesValues[instance];
    }

    if (!Rv32VideoValid(device)) {
        device.base = 0;
    }

    return device;
}

static uint32_t ReadReg(Rv32Video device, size_t word) {
    return Rv32VideoValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Video device, size_t word, uint32_t value) {
    if (Rv32VideoValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Video device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32VideoEnable(Rv32Video device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

bool Rv32VideoVerticalSync(Rv32Video device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32VideoVerticalBlank(Rv32Video device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

uint32_t Rv32VideoFrameCount(Rv32Video device) {
    return (uint32_t)ReadReg(device, 2);
}

uint16_t Rv32VideoWidth(Rv32Video device) {
    return (uint16_t)(ReadReg(device, 3) & UINT32_C(65535));
}

uint16_t Rv32VideoHeight(Rv32Video device) {
    return (uint16_t)((ReadReg(device, 3) >> 16) & UINT32_C(65535));
}

uint8_t Rv32VideoPixelBits(Rv32Video device) {
    return (uint8_t)(ReadReg(device, 4) & UINT32_C(255));
}

uint8_t Rv32VideoChannelBits(Rv32Video device) {
    return (uint8_t)((ReadReg(device, 4) >> 16) & UINT32_C(255));
}

bool Rv32VideoIndexed(Rv32Video device) {
    return (ReadReg(device, 4) & (UINT32_C(1) << 24)) != 0;
}

size_t Rv32VideoWordCount(Rv32Video device) {
    uint32_t bits = Rv32VideoPixelBits(device);
    uint32_t width = Rv32VideoWidth(device);
    uint32_t height = Rv32VideoHeight(device);

    if ((bits != 8 && bits != 16 && bits != 32) || width == 0 || height == 0 ||
        !Rv32VideoValid(device)) {
        return 0;
    }

    uint64_t count = (((uint64_t)width * bits + 31u) / 32u) * height;
    size_t capacity = (device.window_bytes - device.framebuffer_offset) / 4u;

    return count <= capacity ? (size_t)count : 0;
}

bool Rv32VideoWriteWord(Rv32Video device, size_t index, uint32_t value) {
    if (!Rv32VideoValid(device) || index >= Rv32VideoWordCount(device)) {
        return false;
    }

    Rv32MmioWrite32(device.base + device.framebuffer_offset + 4u * index,
                    value);

    return true;
}

bool Rv32VideoPaletteWrite(Rv32Video device, uint8_t index, uint8_t red,
                           uint8_t green, uint8_t blue) {
    uint8_t bits = Rv32VideoChannelBits(device);

    if (!Rv32VideoValid(device) || !Rv32VideoIndexed(device) || bits == 0 ||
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
