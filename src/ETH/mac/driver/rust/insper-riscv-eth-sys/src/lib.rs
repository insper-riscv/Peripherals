// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_eth.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração Rust segura. Suas funções externas exigem `unsafe`: quem chama deve
//! fornecer uma base MMIO válida e ponteiros de saída válidos, e serializar as
//! operações de leitura/modificação/escrita dos registradores. O contrato
//! completo do hardware está no cabeçalho C.
//!
//! ## Mapa de nomes C para Rust
//!
//! O `build.rs` converte os nomes do C para o estilo do Rust; a chamada ao
//! símbolo C continua a mesma, via `link_name`.
//!
//! <!-- nomes-c-rust:inicio -->
//!
//! | Nome em C | Nome em Rust |
//! | :--- | :--- |
//! | `Rv32EthAcceptErrors` | `rv32_eth_accept_errors` |
//! | `Rv32EthBroadcast` | `rv32_eth_broadcast` |
//! | `Rv32EthClearEvents` | `rv32_eth_clear_events` |
//! | `Rv32EthCrcErrors` | `rv32_eth_crc_errors` |
//! | `Rv32EthDroppedFrames` | `rv32_eth_dropped_frames` |
//! | `Rv32EthEnableReceive` | `rv32_eth_enable_receive` |
//! | `Rv32EthErrorInterrupt` | `rv32_eth_error_interrupt` |
//! | `Rv32EthFilteredFrames` | `rv32_eth_filtered_frames` |
//! | `Rv32EthHoldPhyReset` | `rv32_eth_hold_phy_reset` |
//! | `Rv32EthInstanceCount` | `rv32_eth_instance_count` |
//! | `Rv32EthMdioBusy` | `rv32_eth_mdio_busy` |
//! | `Rv32EthMdioData` | `rv32_eth_mdio_data` |
//! | `Rv32EthMdioInterrupt` | `rv32_eth_mdio_interrupt` |
//! | `Rv32EthMdioNoAck` | `rv32_eth_mdio_no_ack` |
//! | `Rv32EthMdioStart` | `rv32_eth_mdio_start` |
//! | `Rv32EthMulticast` | `rv32_eth_multicast` |
//! | `Rv32EthNew` | `rv32_eth_new` |
//! | `Rv32EthPhyErrors` | `rv32_eth_phy_errors` |
//! | `Rv32EthPhyInterrupt` | `rv32_eth_phy_interrupt` |
//! | `Rv32EthPhyIrqEnable` | `rv32_eth_phy_irq_enable` |
//! | `Rv32EthPromiscuous` | `rv32_eth_promiscuous` |
//! | `Rv32EthReceive` | `rv32_eth_receive` |
//! | `Rv32EthReceiveInterrupt` | `rv32_eth_receive_interrupt` |
//! | `Rv32EthReceiveLength` | `rv32_eth_receive_length` |
//! | `Rv32EthReceivedFrames` | `rv32_eth_received_frames` |
//! | `Rv32EthReset` | `rv32_eth_reset` |
//! | `Rv32EthRxReady` | `rv32_eth_rx_ready` |
//! | `Rv32EthSend` | `rv32_eth_send` |
//! | `Rv32EthSetMac` | `rv32_eth_set_mac` |
//! | `Rv32EthTransmitInterrupt` | `rv32_eth_transmit_interrupt` |
//! | `Rv32EthTransmittedFrames` | `rv32_eth_transmitted_frames` |
//! | `Rv32EthTxBusy` | `rv32_eth_tx_busy` |
//! | `Rv32EthValid` | `rv32_eth_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
