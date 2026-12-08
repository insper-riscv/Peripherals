# VIDEO driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-video-sys` and a `no_std` safe API in `rust/insper-riscv-video`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32VideoNew(instance)` or `Video::instance(instance)`; `Video::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/VIDEO`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Do not edit generated files in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/VIDEO/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32VideoEnable` | Enable the framebuffer display; mode timing comes from the hardware profile. |
| `Rv32VideoVerticalSync` | Current synchronized vertical-sync level. |
| `Rv32VideoVerticalBlank` | Current synchronized vertical-blank interval. |
| `Rv32VideoFrameCount` | Frame counter increments at the start of vertical blanking. |
| `Rv32VideoWidth` | Immutable framebuffer width. |
| `Rv32VideoHeight` | Immutable framebuffer height. |
| `Rv32VideoPixelBits` | Framebuffer storage bits per pixel. |
| `Rv32VideoChannelBits` | Stored bits per color channel. |
| `Rv32VideoIndexed` | Whether this hardware provides an indexed palette. |
| `Rv32VideoWordCount` | Frame capacity checked against both immutable geometry and the platform window. |
| `Rv32VideoWriteWord` | Write one numbered framebuffer word; never read back write-only framebuffer memory. |
| `Rv32VideoPaletteWrite` | Write a palette entry using eight-bit RGB components scaled to the hardware channel width. |

## 7. Rust operations

| Method | Description |
| :--- | :--- |
| `Video::framebuffer_word` | Validate one framebuffer position once and borrow its display. |
| `Video::palette` | Obtain palette operations only for a validated indexed display. |

## 8. Scope

External codec, sensor and transmitter setup remains board and device specific. No undocumented initialization sequence is assumed.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
