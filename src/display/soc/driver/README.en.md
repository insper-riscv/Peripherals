# Seven-segment display drivers

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The drivers live in two folders. The `c/` folder holds the C23 driver and the `driver.yaml` descriptor that the SDK reads, and the `rust/` folder holds the `insper-riscv-display` (safe API) and `insper-riscv-display-sys` (binding of the C implementation) crates. Rust usage is in the [Rust driver README](rust/README.en.md).

## 2. See also

The peripheral, with its registers and behavior, is in [docs/en/display/seg_display.md](../../../../docs/en/display/seg_display.md). The selection of the drivers by the platform is in [DRIVERS.en.md](../../../../DRIVERS.en.md).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
