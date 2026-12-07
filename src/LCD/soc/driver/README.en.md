# LCD driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-lcd-sys` and a `no_std` safe API in `rust/insper-riscv-lcd`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32LcdNew(instance)` or `Lcd::instance(instance)`; `Lcd::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. Platform Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/LCD`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle/arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, because these wrappers do not provide a system-wide lock or an interrupt dispatcher.

## 5. Example Projects

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/LCD/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status/capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32LcdBusy` | Whether initialization or a queued LCD operation is active. |
| `Rv32LcdInitializing` | Whether the hardware initialization is active. |
| `Rv32LcdQueueLevel` | Queued commands and data bytes. |
| `Rv32LcdEmptyInterrupt` | Enable queue-empty interrupts. |
| `Rv32LcdBusyPolling` | Use the LCD busy line when this backend provides it. |
| `Rv32LcdPower` | Control the LCD power output. |
| `Rv32LcdBacklight` | Control the LCD backlight output. |
| `Rv32LcdClearErrors` | Clear only dropped-write and timeout flags (W1C). |
| `Rv32LcdTryCommand` | Queue a controller command without waiting. |
| `Rv32LcdTryWrite` | Queue one character without waiting. |
| `Rv32LcdClear` | Queue clear-display; hardware supplies the required execution delay. |
| `Rv32LcdCursor` | Queue a position validated for the 16-by-2 display. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
