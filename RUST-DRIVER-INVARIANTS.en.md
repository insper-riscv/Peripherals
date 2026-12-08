# Rust driver invariants and migration

🌐 [Português](RUST-DRIVER-INVARIANTS.md) · [English](RUST-DRIVER-INVARIANTS.en.md)

## 1. Overview

The safe wrappers validate platform availability in their constructors and keep raw C handles private. C ABI validation remains intact for C and `-sys` users. Safe Rust operations do not report failure merely because the already-validated peripheral or index could theoretically be invalid in C.

## 2. GPIO

`GPIO::get(index)` validates the immutable index once. `Pin::set_direction` and `Pin::configure_interrupt` return `()`. `read`, `is_high`, and `is_low` return `bool`, and calls to them need no `?`, `unwrap`, or `expect`. The enum arguments exclude invalid direction and interrupt-mode constants, and there is no `OperationFailed` variant.

`write`, `set_high`, `set_low`, and `toggle` still return `Result<(), GPIOError>` with `NotOutput`. This is a real hardware-state condition, because the API permits multiple handles for one pin and another handle can reconfigure its direction. An output typestate or cached direction would be unsound as a promise about that hardware state under the current aliasing model. The wrapper checks the current hardware direction and never caches it. Access from interrupts, C or raw bindings must still be serialized with Rust configuration operations; `NotOutput` is not a lock.

## 3. TIMER

`set_divider` accepts `core::num::NonZeroU32` and returns `()`. Convert external numeric input to `NonZeroU32` once at its boundary. A zero value cannot reach the operation. TIMER errors describe only unavailable hardware.

## 4. DISPLAY

Use `display.digit(index)?` (or `Digit::new`) to obtain a validated handle borrowing its originating display. Use `HexDigit::new(value)?` to validate 0 through 15 once. `digit.write(value)` returns `()` and `digit.read()` returns `HexDigit`, and `.value()` exposes its number. Writing and reading always go through the `Digit`, with no raw index or value.

## 5. PLIC

Use `plic.source(id)?` (or `Source::new`) to bind a validated source to its controller. `source.enable(bool)` and `source.pending()` are infallible. `source.set_priority(new_value)` and `plic.set_threshold(new_value)` still validate newly supplied numeric input against the platform-dependent maximum and report `InvalidPriority`; they do not revalidate a handle in Rust.

`plic.claim()` returns an optional non-cloneable claim token. Service the interrupt, then call `claim.complete()`, which consumes that token. The safe interface does not accept arbitrary source numbers for completion. A claim exclusively borrows its controller, preventing another claim through that handle until it is completed or released. Dropping a claim does not complete hardware, so callers must service and complete it explicitly. Handles do not provide global ownership against independent C/raw access or separately constructed controller handles, so such accesses must be serialized.

## 6. FLASH

`flash.buffer_word(index)?` (or `BufferWord::new`) validates a page-buffer slot once. Its `.write(value)` returns only `Busy` if hardware is occupied. The same slot can be retried when busy clears. `submit` also retains `Busy`, because construction cannot predict the progress of an asynchronous flash operation. Invalid slots have their own constructor error, `InvalidWord`. Flash examples remain read-only on attached hardware.

## 7. CLINT and UART

Their operations have appropriate infallible/readiness semantics, and there are no catch-all `Rejected` errors. UART's `false`, `None`, and partial writes continue to represent actual queue availability, not invalid handles.

## 8. Versions and tests

The seven safe crates are at version 0.2.0, and the C ABI and the sys crates have their own versions. The SDK's generated examples and standalone Rust peripheral project use these interfaces. Documentation tests include compiler-rejected examples for forging a hexadecimal value, outliving a display, supplying a raw zero divider, and completing one interrupt twice.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
