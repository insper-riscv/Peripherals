// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_mouse.h` e sua implementação C compilada.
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
//! | `Rv32MouseButtons` | `rv32_mouse_buttons` |
//! | `Rv32MouseEnableInterrupt` | `rv32_mouse_enable_interrupt` |
//! | `Rv32MouseInstanceCount` | `rv32_mouse_instance_count` |
//! | `Rv32MouseNew` | `rv32_mouse_new` |
//! | `Rv32MouseReadStatusClear` | `rv32_mouse_read_status_clear` |
//! | `Rv32MouseReinitialize` | `rv32_mouse_reinitialize` |
//! | `Rv32MouseTakeDx` | `rv32_mouse_take_dx` |
//! | `Rv32MouseTakeDy` | `rv32_mouse_take_dy` |
//! | `Rv32MouseValid` | `rv32_mouse_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
