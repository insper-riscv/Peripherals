# DISPLAY Rust driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

`insper-riscv-display` provides the `no_std`, address-free `Display` API. `insper-riscv-display-sys` builds and binds the sibling C implementation. Each public operation has a compiling `no_run` Rust documentation example.

## 2. SDK integration

Enable `generate_drivers = true` in `rv32.toml`. SDK setup copies both crates into `vendor/DISPLAY/rust` and adds the path dependency automatically when this peripheral is enabled in the selected CPU profile and platform. Hardware widths, queue backend, priorities and addresses are generated, never application constructor arguments. Without configuration, constructors safely return `Error::Unavailable`.

## 3. Constraints

Configuration is foreground-only, so the handles are not `Send` or `Sync` and access must be serialized with interrupt handlers. Polling budgets are counts, not elapsed time. Flash commands can modify stored data, so documentation examples are compile-only.

## 4. Verification

Run `cargo test --workspace` and `cargo test --doc --workspace`, and build for `riscv32i-unknown-none-elf` and `riscv32im-unknown-none-elf` with `-j 2`.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../../LICENSE).
