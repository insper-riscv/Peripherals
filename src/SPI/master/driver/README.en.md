# SPI driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-spi-sys` and a `no_std` safe API in `rust/insper-riscv-spi`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32SpiNew(instance)` or `Spi::instance(instance)`; `Spi::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/SPI`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Do not edit generated files in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/SPI/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32SpiBusy` | Whether queued or active transfers are still pending. |
| `Rv32SpiTxReady` | Whether the transmit queue accepts another word. |
| `Rv32SpiRxReady` | Whether the receive queue contains data. |
| `Rv32SpiReceiveLevel` | Receive queue occupancy. |
| `Rv32SpiTransmitLevel` | Transmit queue occupancy. |
| `Rv32SpiTryRead` | Pop one received word, or return no data. |
| `Rv32SpiTryWrite` | Queue one word without waiting. |
| `Rv32SpiTryListen` | Clock a word while releasing MOSI. |
| `Rv32SpiClearEvents` | Clear only the DONE, RX_OVERRUN and TX_DROPPED events selected by the `events` mask (W1C). |
| `Rv32SpiSetDivider` | Set the hardware half-clock divider. |
| `Rv32SpiReceiveInterrupt` | Enable this interrupt source; CPU interrupt routing is separate. |
| `Rv32SpiEmptyInterrupt` | Enable this interrupt source; CPU interrupt routing is separate. |
| `Rv32SpiDoneInterrupt` | Enable this interrupt source; CPU interrupt routing is separate. |
| `Rv32SpiErrorInterrupt` | Enable this interrupt source; CPU interrupt routing is separate. |
| `Rv32SpiConfigure` | Configure mode and width while idle; preserve chip select and IRQ masks. |
| `Rv32SpiSelect` | Select a numbered chip-select line while idle. |

## 7. Scope

This is a controller driver for the SPI master transport only.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
