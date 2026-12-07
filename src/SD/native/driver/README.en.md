# SD driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-sd-sys` and a `no_std` safe API in `rust/insper-riscv-sd`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32SdNew(instance)` or `Sd::instance(instance)`; `Sd::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/SD`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Do not edit generated files in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/SD/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32SdCommandBusy` | Read the current command/data engine state. |
| `Rv32SdDataBusy` | Read the current command/data engine state. |
| `Rv32SdCommandDone` | Read the current command/data engine state. |
| `Rv32SdDataDone` | Read the current command/data engine state. |
| `Rv32SdCardBusy` | Read the current command/data engine state. |
| `Rv32SdErrors` | Read sticky command and data error flags. |
| `Rv32SdClearEvents` | Clear only CMD_DONE and DATA_DONE flags (W1C). |
| `Rv32SdClearErrors` | Clear only defined command/data error flags (W1C). |
| `Rv32SdClockEnable` | Configure this SD controller option; card negotiation is separate. |
| `Rv32SdWideBus` | Configure this SD controller option; card negotiation is separate. |
| `Rv32SdCommandInterrupt` | Configure this SD controller option; card negotiation is separate. |
| `Rv32SdDataInterrupt` | Configure this SD controller option; card negotiation is separate. |
| `Rv32SdErrorInterrupt` | Configure this SD controller option; card negotiation is separate. |
| `Rv32SdAbort` | Abort the command/data engine and release the lines. |
| `Rv32SdSetDivider` | Set the SD clock divider for the current negotiation stage. |
| `Rv32SdSetTimeout` | Set a validated hardware wait limit in SD clocks. |
| `Rv32SdCommand` | Submit one typed command; no filesystem/card-protocol assumptions are hidden. |
| `Rv32SdResponse0` | Read this word of the last response. |
| `Rv32SdResponse1` | Read this word of the last response. |
| `Rv32SdResponse2` | Read this word of the last response. |
| `Rv32SdResponse3` | Read this word of the last response. |
| `Rv32SdReadBuffer` | Access a bounded range of the 128-word block buffer while the engine is idle. |
| `Rv32SdWriteBuffer` | Access a bounded range of the 128-word block buffer while the engine is idle. |

## 7. Scope

This is a controller driver, not an SD-card initialization sequence or filesystem.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
