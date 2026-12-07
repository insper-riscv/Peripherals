// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_sd_spi.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico SD_SPI. As suas funções externas exigem
//! `unsafe`: o chamador deve fornecer uma base MMIO válida, a configuração real do
//! periférico e ponteiros de saída válidos, além de serializar as operações de
//! leitura, modificação e escrita dos registradores. Veja o cabeçalho C para o
//! contrato completo de hardware.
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
//! | `Rv32SdSpiBusy` | `rv32_sd_spi_busy` |
//! | `Rv32SdSpiClearEvents` | `rv32_sd_spi_clear_events` |
//! | `Rv32SdSpiDoneInterrupt` | `rv32_sd_spi_done_interrupt` |
//! | `Rv32SdSpiEmptyInterrupt` | `rv32_sd_spi_empty_interrupt` |
//! | `Rv32SdSpiErrorInterrupt` | `rv32_sd_spi_error_interrupt` |
//! | `Rv32SdSpiInstanceCount` | `rv32_sd_spi_instance_count` |
//! | `Rv32SdSpiNew` | `rv32_sd_spi_new` |
//! | `Rv32SdSpiReceiveInterrupt` | `rv32_sd_spi_receive_interrupt` |
//! | `Rv32SdSpiReceiveLevel` | `rv32_sd_spi_receive_level` |
//! | `Rv32SdSpiRxReady` | `rv32_sd_spi_rx_ready` |
//! | `Rv32SdSpiSelect` | `rv32_sd_spi_select` |
//! | `Rv32SdSpiSetDivider` | `rv32_sd_spi_set_divider` |
//! | `Rv32SdSpiTransmitLevel` | `rv32_sd_spi_transmit_level` |
//! | `Rv32SdSpiTryRead` | `rv32_sd_spi_try_read` |
//! | `Rv32SdSpiTryWrite` | `rv32_sd_spi_try_write` |
//! | `Rv32SdSpiTxReady` | `rv32_sd_spi_tx_ready` |
//! | `Rv32SdSpiValid` | `rv32_sd_spi_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
