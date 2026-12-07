# WIFI driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-wifi-sys` and a `no_std` safe API in `rust/insper-riscv-wifi`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32WifiNew(instance)` or `Wifi::instance(instance)`; `Wifi::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/WIFI`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Do not edit generated files in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/WIFI/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32WifiRun` | Release or hold module reset; firmware startup is asynchronous. |
| `Rv32WifiBootloaderMode` | Drive GPIO0 low for the external firmware bootloader. |
| `Rv32WifiRiseInterrupt` | Enable rising ACK edge interrupts. |
| `Rv32WifiFallInterrupt` | Enable falling ACK edge interrupts. |
| `Rv32WifiAcknowledge` | Read the synchronized module ACK line. |
| `Rv32WifiResetting` | Whether a timed module reset pulse is active. |
| `Rv32WifiClearEvents` | Clear ACK rising/falling edge flags with W1C writes. |
| `Rv32WifiResetPulse` | Request the hardware-timed reset pulse; no software delay is invented. |
| `Rv32WifiSpiBusy` | Whether the SPI transport still has pending work. |
| `Rv32WifiSpiTryRead` | Pop one SPI transport byte. |
| `Rv32WifiSpiTryWrite` | Queue one SPI transport byte. |
| `Rv32WifiSpiSetDivider` | Set the SPI half-clock divider. |
| `Rv32WifiSpiSelect` | Change chip select only while the SPI transport is idle. |
| `Rv32WifiUartTryRead` | Pop one UART transport byte. |
| `Rv32WifiUartTryWrite` | Queue one UART transport byte. |
| `Rv32WifiSpiClearEvents` | Clear the SPI transport sticky events (W1C). |
| `Rv32WifiUartClearErrors` | Clear UART receive-overflow and transmit-drop flags (W1C). |

## 7. Scope

This exposes the NINA transport and control interface, not an AT-command, WiFiNINA or TCP/IP protocol stack.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
