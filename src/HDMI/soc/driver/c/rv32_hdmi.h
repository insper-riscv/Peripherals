/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_HDMI_H
#define RV32_HDMI_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Construct with Rv32HdmiNew; fields are driver implementation state. */
typedef struct {
    uintptr_t base;
    uint32_t framebuffer_offset;
    uint32_t window_bytes;
} Rv32Hdmi;

/* Instance is a zero-based platform instance, never an MMIO address.
 * Construction performs no MMIO and does not reset or enable hardware. */
Rv32Hdmi Rv32HdmiNew(size_t instance);
bool Rv32HdmiValid(Rv32Hdmi device);
size_t Rv32HdmiInstanceCount(void);

/* Enable the framebuffer display; mode timing comes from the hardware profile.
 */
void Rv32HdmiEnable(Rv32Hdmi device, bool enabled);

/* Current synchronized vertical-sync level. */
bool Rv32HdmiVerticalSync(Rv32Hdmi device);

/* Current synchronized vertical-blank interval. */
bool Rv32HdmiVerticalBlank(Rv32Hdmi device);

/* Frame counter increments at the start of vertical blanking. */
uint32_t Rv32HdmiFrameCount(Rv32Hdmi device);

/* Immutable framebuffer width. */
uint16_t Rv32HdmiWidth(Rv32Hdmi device);

/* Immutable framebuffer height. */
uint16_t Rv32HdmiHeight(Rv32Hdmi device);

/* Framebuffer storage bits per pixel. */
uint8_t Rv32HdmiPixelBits(Rv32Hdmi device);

/* Stored bits per color channel. */
uint8_t Rv32HdmiChannelBits(Rv32Hdmi device);

/* Whether this hardware provides an indexed palette. */
bool Rv32HdmiIndexed(Rv32Hdmi device);

/* Frame capacity checked against both immutable geometry and the platform
 * window. */
size_t Rv32HdmiWordCount(Rv32Hdmi device);

/* Write one numbered framebuffer word; never read back write-only framebuffer
 * memory.
 */
bool Rv32HdmiWriteWord(Rv32Hdmi device, size_t index, uint32_t value);

/* Write a palette entry using eight-bit RGB components scaled to the hardware
 * channel width. */
bool Rv32HdmiPaletteWrite(Rv32Hdmi device, uint8_t index, uint8_t red,
                          uint8_t green, uint8_t blue);

/* Read the hardware video mode and sync-polarity information. */
uint32_t Rv32HdmiMode(Rv32Hdmi device);

/* Read the declared mode clock; this is not a measured FPGA clock. */
uint32_t Rv32HdmiPixelClockKhz(Rv32Hdmi device);

/* External transmitter interrupt, or HPD for direct TMDS. */
bool Rv32HdmiTransmitterInterrupt(Rv32Hdmi device);

/* Whether the transmitter initialization sequencer is active. */
bool Rv32HdmiInitializing(Rv32Hdmi device);

/* Whether the initialization table completed. */
bool Rv32HdmiInitialized(Rv32Hdmi device);

/* Whether a transmitter table write was not acknowledged. */
bool Rv32HdmiInitializationNack(Rv32Hdmi device);

/* Whether this hardware includes a transmitter initialization sequencer. */
bool Rv32HdmiHasInitialization(Rv32Hdmi device);

/* Enable end-of-frame interrupts. */
void Rv32HdmiFrameInterrupt(Rv32Hdmi device, bool enabled);

/* Enable external interrupt or hot-plug edge interrupts. */
void Rv32HdmiTransmitterIrqEnable(Rv32Hdmi device, bool enabled);

/* Clear only frame and transmitter edge interrupt events. */
void Rv32HdmiClearEvents(Rv32Hdmi device);

/* Restart the platform-provided table; direct TMDS has no external transmitter
 * to initialize. */
bool Rv32HdmiRestartInitialization(Rv32Hdmi device);

#endif
