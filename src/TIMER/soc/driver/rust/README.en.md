# TIMER Rust driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

`insper-riscv-timer` provides the `no_std`, address-free `Timer` API. `insper-riscv-timer-sys` builds and binds the sibling C implementation. Each public operation has a compiling `no_run` Rust documentation example.

## 2. SDK Integration

Enable `generate_drivers = true` in `rv32.toml`. SDK setup copies both crates into `vendor/TIMER/rust` and adds the path dependency automatically when this peripheral is enabled in the selected CPU profile and platform. Hardware widths, queue backend, priorities and addresses are generated and are never application constructor arguments. Without configuration, constructors safely return `Error::Unavailable`.

## 3. Usage Constraints

Configuration is foreground-only, so these handles are not `Send` or `Sync`; serialize access with interrupt handlers. Polling budgets are counts, not elapsed time. Flash commands can modify stored data, so documentation examples are compile-only.

## 4. Verification

Run the tests and build for the two RV32 targets with two parallel jobs.

```bash
cargo test --workspace
cargo test --doc --workspace
cargo build -j 2 --target riscv32i-unknown-none-elf
cargo build -j 2 --target riscv32im-unknown-none-elf
```

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../../LICENSE).
