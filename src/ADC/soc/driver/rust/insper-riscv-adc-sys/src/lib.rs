// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_adc.h` e sua implementação em C compilada.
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
//! | `Rv32AdcBusy` | `rv32_adc_busy` |
//! | `Rv32AdcChannelCount` | `rv32_adc_channel_count` |
//! | `Rv32AdcClearEvents` | `rv32_adc_clear_events` |
//! | `Rv32AdcContinuous` | `rv32_adc_continuous` |
//! | `Rv32AdcDone` | `rv32_adc_done` |
//! | `Rv32AdcEnableInterrupt` | `rv32_adc_enable_interrupt` |
//! | `Rv32AdcInstanceCount` | `rv32_adc_instance_count` |
//! | `Rv32AdcNew` | `rv32_adc_new` |
//! | `Rv32AdcReadChannel` | `rv32_adc_read_channel` |
//! | `Rv32AdcSetMask` | `rv32_adc_set_mask` |
//! | `Rv32AdcSetPeriod` | `rv32_adc_set_period` |
//! | `Rv32AdcSetSerialDivider` | `rv32_adc_set_serial_divider` |
//! | `Rv32AdcStart` | `rv32_adc_start` |
//! | `Rv32AdcValid` | `rv32_adc_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
