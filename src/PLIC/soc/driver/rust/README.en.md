# PLIC Rust driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

`insper-riscv-plic` provides the no_std, address-free `Plic` API. `insper-riscv-plic-sys` builds and binds the sibling C implementation. Each public operation has a compiling `no_run` Rust documentation example.

## 2. Configuration

Enable `generate_drivers = true` in rv32.toml. SDK setup copies both crates into vendor/PLIC/rust and adds the path dependency automatically when this peripheral is enabled in the selected CPU profile/platform. Hardware widths, queue backend, priorities and addresses are generated, never application constructor arguments. Without configuration, constructors safely return Error::Unavailable.

## 3. Concurrency and Safety

Configuration is foreground-only, so these handles are not Send/Sync and access must be serialized with interrupt handlers. Polling budgets are counts, not elapsed time. Flash commands can modify stored data, and documentation examples are compile-only.

## 4. Checks

| Check | Command |
| :--- | :--- |
| Unit tests | `cargo test --workspace` |
| Documentation tests | `cargo test --doc --workspace` |
| RV32I build | `cargo build --workspace --release --target riscv32i-unknown-none-elf -j 2` |
| RV32IM build | `cargo build --workspace --release --target riscv32im-unknown-none-elf -j 2` |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../../LICENSE).
