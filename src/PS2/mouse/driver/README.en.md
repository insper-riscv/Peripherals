# MOUSE driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-mouse-sys` and a `no_std` safe API in `rust/insper-riscv-mouse`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `rv32_mouse_new(instance)` or `Mouse::instance(instance)`; `Mouse::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. Platform Integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address/variant tables under `vendor/MOUSE`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and Concurrency

C operations validate their handle/arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Serialize configuration with other handles and interrupt handlers, because these wrappers do not provide a system-wide lock or an interrupt dispatcher.

## 5. Example Projects

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/MOUSE/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status/capability state, so they are compile/API smoke examples and not external-device functional tests.

## 6. C Operations

| Operation | Description |
| :--- | :--- |
| `rv32_mouse_read_status_clear` | Read mouse status once; clears NEW, OVERFLOW and ERROR flags. |
| `rv32_mouse_take_dx` | Consume the accumulated signed X displacement. |
| `rv32_mouse_take_dy` | Consume the accumulated signed Y displacement. |
| `rv32_mouse_buttons` | Read left/right/middle button bits without clearing motion. |
| `rv32_mouse_enable_interrupt` | Enable new-packet interrupts; reading status clears the cause. |
| `rv32_mouse_reinitialize` | Restart initialization while preserving the interrupt enable. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
