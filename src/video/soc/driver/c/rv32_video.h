/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_VIDEO_H
#define RV32_VIDEO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32VideoNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
    uint32_t framebuffer_offset;
    uint32_t window_bytes;
} Rv32Video;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Video Rv32VideoNew(size_t instance);
bool Rv32VideoValid(Rv32Video device);
size_t Rv32VideoInstanceCount(void);

/* Enable the framebuffer display; mode timing comes from the hardware profile.
 */
void Rv32VideoEnable(Rv32Video device, bool enabled);

/* Current synchronized vertical-sync level. */
bool Rv32VideoVerticalSync(Rv32Video device);

/* Current synchronized vertical-blank interval. */
bool Rv32VideoVerticalBlank(Rv32Video device);

/* Frame counter increments at the start of vertical blanking. */
uint32_t Rv32VideoFrameCount(Rv32Video device);

/* Immutable framebuffer width. */
uint16_t Rv32VideoWidth(Rv32Video device);

/* Immutable framebuffer height. */
uint16_t Rv32VideoHeight(Rv32Video device);

/* Framebuffer storage bits per pixel. */
uint8_t Rv32VideoPixelBits(Rv32Video device);

/* Stored bits per color channel. */
uint8_t Rv32VideoChannelBits(Rv32Video device);

/* Whether this hardware provides an indexed palette. */
bool Rv32VideoIndexed(Rv32Video device);

/* Frame capacity checked against both immutable geometry and the platform
 * window. */
size_t Rv32VideoWordCount(Rv32Video device);

/* Write one numbered framebuffer word; never read back write-only framebuffer
 * memory.
 */
bool Rv32VideoWriteWord(Rv32Video device, size_t index, uint32_t value);

/* Write a palette entry using eight-bit RGB components scaled to the hardware
 * channel width. */
bool Rv32VideoPaletteWrite(Rv32Video device, uint8_t index, uint8_t red,
                           uint8_t green, uint8_t blue);

#endif
