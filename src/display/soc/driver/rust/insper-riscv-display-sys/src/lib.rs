// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_display.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração segura em Rust para o periférico. Suas funções externas exigem `unsafe`:
//! quem chama deve fornecer uma base MMIO válida e ponteiros de saída válidos, e
//! serializar as operações de leitura, modificação e escrita nos registradores.
//! O contrato completo do hardware está no cabeçalho em C.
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
//! | `Rv32DisplayGroupNew` | `rv32_display_group_new` |
//! | `Rv32DisplayNew` | `rv32_display_new` |
//! | `Rv32DisplayPlatformNew` | `rv32_display_platform_new` |
//! | `Rv32DisplayRead` | `rv32_display_read` |
//! | `Rv32DisplayReadDigit` | `rv32_display_read_digit` |
//! | `Rv32DisplayValid` | `rv32_display_valid` |
//! | `Rv32DisplayWrite` | `rv32_display_write` |
//! | `Rv32DisplayWriteDigit` | `rv32_display_write_digit` |
//! | `kRv32DisplayGroupBytes` | `RV32_DISPLAY_GROUP_BYTES` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
