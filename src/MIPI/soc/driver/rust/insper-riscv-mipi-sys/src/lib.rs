// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_mipi.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para o MIPI. Suas funções externas exigem `unsafe`: o
//! chamador deve fornecer uma alça válida, ponteiros de saída válidos e
//! serializar as operações de leitura, modificação e escrita dos registradores.
//! O cabeçalho C descreve o contrato completo do hardware.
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
//! | `Rv32MipiBusy` | `rv32_mipi_busy` |
//! | `Rv32MipiClearErrorCounts` | `rv32_mipi_clear_error_counts` |
//! | `Rv32MipiClearEvents` | `rv32_mipi_clear_events` |
//! | `Rv32MipiConfigure` | `rv32_mipi_configure` |
//! | `Rv32MipiEnable` | `rv32_mipi_enable` |
//! | `Rv32MipiErrorInterrupt` | `rv32_mipi_error_interrupt` |
//! | `Rv32MipiFrameCount` | `rv32_mipi_frame_count` |
//! | `Rv32MipiFrameInterrupt` | `rv32_mipi_frame_interrupt` |
//! | `Rv32MipiHasError` | `rv32_mipi_has_error` |
//! | `Rv32MipiHeight` | `rv32_mipi_height` |
//! | `Rv32MipiInstanceCount` | `rv32_mipi_instance_count` |
//! | `Rv32MipiNew` | `rv32_mipi_new` |
//! | `Rv32MipiReadWords` | `rv32_mipi_read_words` |
//! | `Rv32MipiReady` | `rv32_mipi_ready` |
//! | `Rv32MipiStart` | `rv32_mipi_start` |
//! | `Rv32MipiValid` | `rv32_mipi_valid` |
//! | `Rv32MipiWidth` | `rv32_mipi_width` |
//! | `Rv32MipiWordCount` | `rv32_mipi_word_count` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
