# I2C driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-i2c-sys` and a `no_std` safe API in `rust/insper-riscv-i2c`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32I2cNew(instance)` or `I2c::instance(instance)`; `I2c::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. Platform Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/I2C`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle/arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, because these wrappers do not provide a system-wide lock or an interrupt dispatcher.

## 5. Example Projects

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/I2C/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status/capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `Rv32I2cEnable` | Enable the I2C controller. |
| `Rv32I2cDoneInterrupt` | Enable command completion interrupts. |
| `Rv32I2cErrorInterrupt` | Enable NACK/arbitration/rejection interrupts. |
| `Rv32I2cAbort` | Abort and release the bus; preserve interrupt enables. |
| `Rv32I2cBusy` | Whether a command is executing. |
| `Rv32I2cBusActive` | Whether a transaction remains open. |
| `Rv32I2cDone` | Whether the last command completed. |
| `Rv32I2cNack` | Whether the slave failed to acknowledge. |
| `Rv32I2cArbitrationLost` | Whether arbitration was lost. |
| `Rv32I2cRejected` | Whether hardware rejected a command. |
| `Rv32I2cClearEvents` | Clear only sticky completion/error flags (W1C). |
| `Rv32I2cSetDivider` | Configure a validated I2C clock divider. |
| `Rv32I2cCommand` | Submit one valid bus action without waiting. |
| `Rv32I2cStartWrite` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cWriteByte` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cWriteStop` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cReadAck` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cReadStop` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cStop` | Queue this I2C bus action; disabled/busy/closed-bus state can block it. |
| `Rv32I2cReceivedByte` | Read the byte from the last completed read command. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
