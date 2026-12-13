# MIPI driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-mipi-sys` and a `no_std` safe API in `rust/insper-riscv-mipi`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32MipiNew(instance)` or `Mipi::instance(instance)`; `Mipi::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. Platform Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/MIPI`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle/arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, because these wrappers do not provide a system-wide lock or an interrupt dispatcher.

## 5. Example Projects

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/MIPI/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status/capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32MipiEnable` | Enable the receiver, releasing the reset of the camera clock domain, or disable it. |
| `Rv32MipiFrameInterrupt` | Enable frame-ready interrupts. |
| `Rv32MipiErrorInterrupt` | Enable receiver-error interrupts. |
| `Rv32MipiBusy` | Whether a capture is in progress. |
| `Rv32MipiReady` | Whether a completed frame is available. |
| `Rv32MipiHasError` | Whether a capture error is pending. |
| `Rv32MipiClearEvents` | Acknowledge frame-ready and error flags with W1C writes. |
| `Rv32MipiFrameCount` | Number of completed frames. |
| `Rv32MipiWidth` | Width of the frame memory, in bytes per line. |
| `Rv32MipiHeight` | Frame height in lines. |
| `Rv32MipiStart` | Request one capture; disabled/busy receiver state can block it. |
| `Rv32MipiWordCount` | Read the immutable frame-memory capacity in 32-bit words. |
| `Rv32MipiReadWords` | Read a bounded frame range while capture is idle; no invented settle delay. |
| `Rv32MipiConfigure` | Choose a validated long-packet data type and a nonzero line step while idle. |
| `Rv32MipiClearErrorCounts` | Clear saturating ECC/CRC/drop counters with a zero write. |

## 7. Device Setup

External codec, sensor and transmitter setup remains board and device specific, and no undocumented initialization sequence is assumed.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
