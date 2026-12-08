// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_spi.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico SPI. As suas funções externas exigem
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
//! | `Rv32SpiBusy` | `rv32_spi_busy` |
//! | `Rv32SpiClearEvents` | `rv32_spi_clear_events` |
//! | `Rv32SpiConfigure` | `rv32_spi_configure` |
//! | `Rv32SpiDoneInterrupt` | `rv32_spi_done_interrupt` |
//! | `Rv32SpiEmptyInterrupt` | `rv32_spi_empty_interrupt` |
//! | `Rv32SpiErrorInterrupt` | `rv32_spi_error_interrupt` |
//! | `Rv32SpiInstanceCount` | `rv32_spi_instance_count` |
//! | `Rv32SpiNew` | `rv32_spi_new` |
//! | `Rv32SpiReceiveInterrupt` | `rv32_spi_receive_interrupt` |
//! | `Rv32SpiReceiveLevel` | `rv32_spi_receive_level` |
//! | `Rv32SpiRxReady` | `rv32_spi_rx_ready` |
//! | `Rv32SpiSelect` | `rv32_spi_select` |
//! | `Rv32SpiSetDivider` | `rv32_spi_set_divider` |
//! | `Rv32SpiTransmitLevel` | `rv32_spi_transmit_level` |
//! | `Rv32SpiTryListen` | `rv32_spi_try_listen` |
//! | `Rv32SpiTryRead` | `rv32_spi_try_read` |
//! | `Rv32SpiTryWrite` | `rv32_spi_try_write` |
//! | `Rv32SpiTxReady` | `rv32_spi_tx_ready` |
//! | `Rv32SpiValid` | `rv32_spi_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
