# Console drivers

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The drivers live in two folders. The `c/` folder holds the C23 driver and the `driver.yaml` descriptor that the SDK reads, and the `rust/` folder holds the `insper-riscv-uart` (safe API) and `insper-riscv-uart-sys` (binding of the C implementation) crates. Rust usage is in the [Rust driver README](rust/README.en.md).

## 2. Serial configuration

`Rv32UartIrqConfigure`, `Rv32UartLineConfigure` and `Rv32UartFlowConfigure` (`configure_interrupts`, `configure_line` and `configure_flow` in Rust) read `CONTROL`, change only their own fields and write it back, so one call never erases the configuration of the others. The line covers parity, stop bits and the interrupt on frame or parity error, and the flow covers `FLOW_ENABLE` and the RTS threshold. `Rv32UartClearErrors` clears the four retained errors, and `Status` carries `frame_error` and `parity_error` next to `receive_overrun` and `transmit_dropped`. On the JTAG backend the line and flow have no effect.

## 3. See also

The peripheral, with its registers and behavior, is in [docs/en/UART/console.md](../../../../docs/en/UART/console.md). The selection of the drivers by the platform is in [DRIVERS.en.md](../../../../DRIVERS.en.md).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
