# ETH driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-eth-sys` and a `no_std` safe API in `rust/insper-riscv-eth`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `rv32_eth_new(instance)` or `Ethernet::instance(instance)`; `Ethernet::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address and variant tables under `vendor/ETH`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Configuration must be serialized with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/ETH/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile and API smoke examples, not external-device functional tests.

## 6. C operations

| Operation | Description |
| :--- | :--- |
| `rv32_eth_enable_receive` | Control the receive enable; serialize configuration changes. |
| `rv32_eth_promiscuous` | Control promiscuous mode; serialize configuration changes. |
| `rv32_eth_broadcast` | Control broadcast acceptance; serialize configuration changes. |
| `rv32_eth_multicast` | Control multicast acceptance; serialize configuration changes. |
| `rv32_eth_accept_errors` | Control acceptance of errored frames; serialize configuration changes. |
| `rv32_eth_hold_phy_reset` | Control the PHY reset hold; serialize configuration changes. |
| `rv32_eth_reset` | Request a MAC reset; hardware clears registers and queues. |
| `rv32_eth_tx_busy` | Read the transmit busy state without clearing events. |
| `rv32_eth_rx_ready` | Read the receive ready state without clearing events. |
| `rv32_eth_mdio_busy` | Read the MDIO busy state without clearing events. |
| `rv32_eth_phy_interrupt` | Read the PHY interrupt state without clearing events. |
| `rv32_eth_mdio_no_ack` | Read the MDIO missing-acknowledge state without clearing events. |
| `rv32_eth_clear_events` | Acknowledge RX, TX, error and MDIO events; the PHY level is not W1C. |
| `rv32_eth_receive_interrupt` | Enable the receive interrupt source. |
| `rv32_eth_transmit_interrupt` | Enable the transmit interrupt source. |
| `rv32_eth_error_interrupt` | Enable the error interrupt source. |
| `rv32_eth_mdio_interrupt` | Enable the MDIO interrupt source. |
| `rv32_eth_phy_irq_enable` | Enable the PHY interrupt source. |
| `rv32_eth_transmitted_frames` | Read the transmitted frame counter without clearing it. |
| `rv32_eth_received_frames` | Read the received frame counter without clearing it. |
| `rv32_eth_crc_errors` | Read the CRC error counter without clearing it. |
| `rv32_eth_phy_errors` | Read the PHY error counter without clearing it. |
| `rv32_eth_dropped_frames` | Read the dropped frame counter without clearing it. |
| `rv32_eth_filtered_frames` | Read the filtered frame counter without clearing it. |
| `rv32_eth_receive_length` | Length of the ready frame, excluding FCS. |
| `rv32_eth_mdio_data` | Result of the last completed MDIO read. |
| `rv32_eth_set_mac` | Set the six octets in wire order, without host-endian casts. |
| `rv32_eth_send` | Queue one frame; hardware supplies padding and FCS and does not wait for completion. |
| `rv32_eth_receive` | Copy and release a ready frame; a short destination leaves it pending. |
| `rv32_eth_mdio_start` | Start one Clause-22 MDIO transaction without polling indefinitely. |

This is a MAC and MDIO driver, not a TCP/IP stack or board-specific PHY initialization.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
