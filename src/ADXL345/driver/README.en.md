# ADXL345 driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-adxl345-sys` and a `no_std` safe API in `rust/insper-riscv-adxl345`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32Adxl345New(instance)` or `Adxl345::instance(instance)`; `Adxl345::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address and variant tables under `vendor/ADXL345`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Configuration must be serialized with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/ADXL345/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile and API smoke examples, not external-device functional tests.

## 6. C operations

| Operation | Description |
| :--- | :--- |
| `Rv32Adxl345X` | Read the signed raw X axis sample; scaling depends on range and resolution. |
| `Rv32Adxl345Y` | Read the signed raw Y axis sample; scaling depends on range and resolution. |
| `Rv32Adxl345Z` | Read the signed raw Z axis sample; scaling depends on range and resolution. |
| `Rv32Adxl345Busy` | Whether a transaction is active or pending. |
| `Rv32Adxl345SampleReady` | Whether a new sample arrived since acknowledgement. |
| `Rv32Adxl345ValidSample` | Whether any sample has arrived since reset. |
| `Rv32Adxl345Configured` | Whether device configuration has completed. |
| `Rv32Adxl345ClearEvents` | Clear the SAMPLE and I2C NACK/arbitration flags without read-modify-write. |
| `Rv32Adxl345Enable` | Enable automatic device configuration and sampling. |
| `Rv32Adxl345EnableInterrupt` | Enable sample-available interrupts. |
| `Rv32Adxl345FullResolution` | Select full-resolution operation on the next configuration. |
| `Rv32Adxl345InterruptTriggered` | Use the external data-ready line instead of periodic sampling. |
| `Rv32Adxl345DeviceId` | Read the identifier returned by the chip. |
| `Rv32Adxl345SetDivider` | Set the serial clock divider; I2C hardware clamps values below two. |
| `Rv32Adxl345SetRange` | Apply a validated accelerometer range value. |
| `Rv32Adxl345SetRate` | Apply a validated accelerometer rate value. |
| `Rv32Adxl345SetPeriod` | Apply a validated accelerometer period value. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
