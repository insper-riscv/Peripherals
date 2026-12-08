// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_sd.h` e sua implementação C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração Rust segura. Suas funções externas exigem `unsafe`: o chamador deve
//! fornecer uma base MMIO válida, ponteiros de saída válidos e serializar as
//! operações de leitura, modificação e escrita de registradores. Veja o
//! cabeçalho C para o contrato completo do hardware.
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
//! | `Rv32SdAbort` | `rv32_sd_abort` |
//! | `Rv32SdCardBusy` | `rv32_sd_card_busy` |
//! | `Rv32SdClearErrors` | `rv32_sd_clear_errors` |
//! | `Rv32SdClearEvents` | `rv32_sd_clear_events` |
//! | `Rv32SdClockEnable` | `rv32_sd_clock_enable` |
//! | `Rv32SdCommand` | `rv32_sd_command` |
//! | `Rv32SdCommandBusy` | `rv32_sd_command_busy` |
//! | `Rv32SdCommandDone` | `rv32_sd_command_done` |
//! | `Rv32SdCommandInterrupt` | `rv32_sd_command_interrupt` |
//! | `Rv32SdDataBusy` | `rv32_sd_data_busy` |
//! | `Rv32SdDataDone` | `rv32_sd_data_done` |
//! | `Rv32SdDataInterrupt` | `rv32_sd_data_interrupt` |
//! | `Rv32SdErrorInterrupt` | `rv32_sd_error_interrupt` |
//! | `Rv32SdErrors` | `rv32_sd_errors` |
//! | `Rv32SdInstanceCount` | `rv32_sd_instance_count` |
//! | `Rv32SdNew` | `rv32_sd_new` |
//! | `Rv32SdReadBuffer` | `rv32_sd_read_buffer` |
//! | `Rv32SdResponse0` | `rv32_sd_response0` |
//! | `Rv32SdResponse1` | `rv32_sd_response1` |
//! | `Rv32SdResponse2` | `rv32_sd_response2` |
//! | `Rv32SdResponse3` | `rv32_sd_response3` |
//! | `Rv32SdSetDivider` | `rv32_sd_set_divider` |
//! | `Rv32SdSetTimeout` | `rv32_sd_set_timeout` |
//! | `Rv32SdValid` | `rv32_sd_valid` |
//! | `Rv32SdWideBus` | `rv32_sd_wide_bus` |
//! | `Rv32SdWriteBuffer` | `rv32_sd_write_buffer` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
