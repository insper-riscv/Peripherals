# HDMI driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-hdmi-sys` and a `no_std` safe API in `rust/insper-riscv-hdmi`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32HdmiNew(instance)` or `Hdmi::instance(instance)`; `Hdmi::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. Platform Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/HDMI`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle/arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, because these wrappers do not provide a system-wide lock or an interrupt dispatcher.

## 5. Example Projects

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/HDMI/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status/capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32HdmiEnable` | Enable the framebuffer display; mode timing comes from the hardware profile. |
| `Rv32HdmiVerticalSync` | Current synchronized vertical-sync level. |
| `Rv32HdmiVerticalBlank` | Current synchronized vertical-blank interval. |
| `Rv32HdmiFrameCount` | Frame counter increments at the start of vertical blanking. |
| `Rv32HdmiWidth` | Immutable framebuffer width. |
| `Rv32HdmiHeight` | Immutable framebuffer height. |
| `Rv32HdmiPixelBits` | Framebuffer storage bits per pixel. |
| `Rv32HdmiChannelBits` | Stored bits per color channel. |
| `Rv32HdmiIndexed` | Whether this hardware provides an indexed palette. |
| `Rv32HdmiWordCount` | Frame capacity checked against both immutable geometry and the platform window. |
| `Rv32HdmiWriteWord` | Write one numbered framebuffer word; never read back write-only framebuffer memory. |
| `Rv32HdmiPaletteWrite` | Write a palette entry using eight-bit RGB components scaled to the hardware channel width. |
| `Rv32HdmiMode` | Read the hardware video mode and sync-polarity information. |
| `Rv32HdmiPixelClockKhz` | Read the declared mode clock; this is not a measured FPGA clock. |
| `Rv32HdmiTransmitterInterrupt` | External transmitter interrupt, or HPD for direct TMDS. |
| `Rv32HdmiInitializing` | Whether the transmitter initialization sequencer is active. |
| `Rv32HdmiInitialized` | Whether the initialization table completed. |
| `Rv32HdmiInitializationNack` | Whether a transmitter table write was not acknowledged. |
| `Rv32HdmiHasInitialization` | Whether this hardware includes a transmitter initialization sequencer. |
| `Rv32HdmiFrameInterrupt` | Enable end-of-frame interrupts. |
| `Rv32HdmiTransmitterIrqEnable` | Enable external interrupt or hot-plug edge interrupts. |
| `Rv32HdmiClearEvents` | Clear only frame and transmitter edge interrupt events. |
| `Rv32HdmiRestartInitialization` | Restart the platform-provided table; direct TMDS has no external transmitter to initialize. |

## 7. Rust operations

| Method | Description |
| :--- | :--- |
| `Hdmi::framebuffer_word` | Validate one framebuffer position once and borrow its display. |
| `Hdmi::palette` | Obtain palette operations only for a validated indexed display. |

## 8. Device Setup

External codec, sensor and transmitter setup remains board and device specific, and no undocumented initialization sequence is assumed.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
