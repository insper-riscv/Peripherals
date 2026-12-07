// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_keyboard.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para o teclado PS/2. Suas funções externas exigem `unsafe`: o
//! chamador deve fornecer uma alça válida, ponteiros de saída válidos e
//! serializar as operações de leitura, modificação e escrita dos registradores.
//! O cabeçalho C descreve o contrato completo do hardware.
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C: os nomes de tipos,
// funções e constantes seguem o C e não as convenções de nomenclatura do Rust.
#[allow(non_camel_case_types, non_snake_case, non_upper_case_globals)]
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
