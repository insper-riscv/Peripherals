// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_tv.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para a captura de TV. Suas funções externas exigem `unsafe`: o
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
//! | `Rv32TvBusy` | `rv32_tv_busy` |
//! | `Rv32TvClearEvents` | `rv32_tv_clear_events` |
//! | `Rv32TvEnable` | `rv32_tv_enable` |
//! | `Rv32TvErrorInterrupt` | `rv32_tv_error_interrupt` |
//! | `Rv32TvFrameCount` | `rv32_tv_frame_count` |
//! | `Rv32TvFrameInterrupt` | `rv32_tv_frame_interrupt` |
//! | `Rv32TvHasError` | `rv32_tv_has_error` |
//! | `Rv32TvHeight` | `rv32_tv_height` |
//! | `Rv32TvInstanceCount` | `rv32_tv_instance_count` |
//! | `Rv32TvNew` | `rv32_tv_new` |
//! | `Rv32TvReadWords` | `rv32_tv_read_words` |
//! | `Rv32TvReady` | `rv32_tv_ready` |
//! | `Rv32TvSetDecimation` | `rv32_tv_set_decimation` |
//! | `Rv32TvStart` | `rv32_tv_start` |
//! | `Rv32TvValid` | `rv32_tv_valid` |
//! | `Rv32TvWidth` | `rv32_tv_width` |
//! | `Rv32TvWordCount` | `rv32_tv_word_count` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
