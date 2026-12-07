# TV driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-tv-sys` and a `no_std` safe API in `rust/insper-riscv-tv`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32TvNew(instance)` or `Tv::instance(instance)`; `Tv::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/TV`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Do not edit generated files in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/TV/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32TvEnable` | Release the external receiver reset and enable its clock domain. |
| `Rv32TvFrameInterrupt` | Enable frame-ready interrupts. |
| `Rv32TvErrorInterrupt` | Enable receiver-error interrupts. |
| `Rv32TvBusy` | Whether a capture is in progress. |
| `Rv32TvReady` | Whether a completed frame is available. |
| `Rv32TvHasError` | Whether a capture error is pending. |
| `Rv32TvClearEvents` | Acknowledge frame-ready and error flags with W1C writes. |
| `Rv32TvFrameCount` | Number of completed frames. |
| `Rv32TvWidth` | Frame width (TV pixels or MIPI bytes per line). |
| `Rv32TvHeight` | Frame height in lines. |
| `Rv32TvStart` | Request one capture; disabled/busy receiver state can block it. |
| `Rv32TvWordCount` | Read the immutable frame-memory capacity in 32-bit words. |
| `Rv32TvReadWords` | Read a bounded frame range while capture is idle; no invented settle delay. |
| `Rv32TvSetDecimation` | Set nonzero X/Y decimation factors while idle. |

## 7. Scope

External codec, sensor and transmitter setup remains board and device specific. No undocumented initialization sequence is assumed.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
