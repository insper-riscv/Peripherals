# ETH driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-eth-sys` and a `no_std` safe API in `rust/insper-riscv-eth`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32EthNew(instance)` or `Ethernet::instance(instance)`; `Ethernet::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address and variant tables under `vendor/ETH`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Configuration must be serialized with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/ETH/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile and API smoke examples, not external-device functional tests.

## 6. C operations

| Operation | Description |
| :--- | :--- |
| `Rv32EthEnableReceive` | Control the receive enable; serialize configuration changes. |
| `Rv32EthPromiscuous` | Control promiscuous mode; serialize configuration changes. |
| `Rv32EthBroadcast` | Control broadcast acceptance; serialize configuration changes. |
| `Rv32EthMulticast` | Control multicast acceptance; serialize configuration changes. |
| `Rv32EthAcceptErrors` | Control acceptance of errored frames; serialize configuration changes. |
| `Rv32EthHoldPhyReset` | Control the PHY reset hold; serialize configuration changes. |
| `Rv32EthReset` | Request a MAC reset; hardware clears registers and queues. |
| `Rv32EthTxBusy` | Read the transmit busy state without clearing events. |
| `Rv32EthRxReady` | Read the receive ready state without clearing events. |
| `Rv32EthMdioBusy` | Read the MDIO busy state without clearing events. |
| `Rv32EthPhyInterrupt` | Read the PHY interrupt state without clearing events. |
| `Rv32EthMdioNoAck` | Read the MDIO missing-acknowledge state without clearing events. |
| `Rv32EthClearEvents` | Acknowledge only the RX, TX, error and MDIO events selected by the `events` mask; the PHY level is not W1C. |
| `Rv32EthReceiveInterrupt` | Enable the receive interrupt source. |
| `Rv32EthTransmitInterrupt` | Enable the transmit interrupt source. |
| `Rv32EthErrorInterrupt` | Enable the error interrupt source. |
| `Rv32EthMdioInterrupt` | Enable the MDIO interrupt source. |
| `Rv32EthPhyIrqEnable` | Enable the PHY interrupt source. |
| `Rv32EthTransmittedFrames` | Read the transmitted frame counter without clearing it. |
| `Rv32EthReceivedFrames` | Read the received frame counter without clearing it. |
| `Rv32EthCrcErrors` | Read the CRC error counter without clearing it. |
| `Rv32EthPhyErrors` | Read the PHY error counter without clearing it. |
| `Rv32EthDroppedFrames` | Read the dropped frame counter without clearing it. |
| `Rv32EthFilteredFrames` | Read the filtered frame counter without clearing it. |
| `Rv32EthReceiveLength` | Length of the ready frame, excluding FCS. |
| `Rv32EthMdioData` | Result of the last completed MDIO read. |
| `Rv32EthSetMac` | Set the six octets in wire order, without host-endian casts. |
| `Rv32EthSend` | Queue one frame; hardware supplies padding and FCS and does not wait for completion. |
| `Rv32EthReceive` | Copy and release a ready frame; a short destination leaves it pending. |
| `Rv32EthMdioStart` | Start one Clause-22 MDIO transaction without polling indefinitely. |

This is a MAC and MDIO driver, not a TCP/IP stack or board-specific PHY initialization.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
