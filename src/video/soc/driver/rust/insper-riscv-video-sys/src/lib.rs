// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_video.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para o vídeo. Suas funções externas exigem `unsafe`: o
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
//! | `Rv32VideoChannelBits` | `rv32_video_channel_bits` |
//! | `Rv32VideoEnable` | `rv32_video_enable` |
//! | `Rv32VideoFrameCount` | `rv32_video_frame_count` |
//! | `Rv32VideoHeight` | `rv32_video_height` |
//! | `Rv32VideoIndexed` | `rv32_video_indexed` |
//! | `Rv32VideoInstanceCount` | `rv32_video_instance_count` |
//! | `Rv32VideoNew` | `rv32_video_new` |
//! | `Rv32VideoPaletteWrite` | `rv32_video_palette_write` |
//! | `Rv32VideoPixelBits` | `rv32_video_pixel_bits` |
//! | `Rv32VideoValid` | `rv32_video_valid` |
//! | `Rv32VideoVerticalBlank` | `rv32_video_vertical_blank` |
//! | `Rv32VideoVerticalSync` | `rv32_video_vertical_sync` |
//! | `Rv32VideoWidth` | `rv32_video_width` |
//! | `Rv32VideoWordCount` | `rv32_video_word_count` |
//! | `Rv32VideoWriteWord` | `rv32_video_write_word` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
