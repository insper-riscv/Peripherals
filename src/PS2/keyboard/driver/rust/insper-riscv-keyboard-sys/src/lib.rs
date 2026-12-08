// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_keyboard.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para o teclado PS/2. Suas funções externas exigem `unsafe`: o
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
//! | `Rv32KeyboardClearErrors` | `rv32_keyboard_clear_errors` |
//! | `Rv32KeyboardErrorInterrupt` | `rv32_keyboard_error_interrupt` |
//! | `Rv32KeyboardInstanceCount` | `rv32_keyboard_instance_count` |
//! | `Rv32KeyboardNew` | `rv32_keyboard_new` |
//! | `Rv32KeyboardQueueLevel` | `rv32_keyboard_queue_level` |
//! | `Rv32KeyboardReady` | `rv32_keyboard_ready` |
//! | `Rv32KeyboardReceiveInterrupt` | `rv32_keyboard_receive_interrupt` |
//! | `Rv32KeyboardTryCommand` | `rv32_keyboard_try_command` |
//! | `Rv32KeyboardTryRead` | `rv32_keyboard_try_read` |
//! | `Rv32KeyboardValid` | `rv32_keyboard_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
