// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_mouse.h` e sua implementação C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração Rust segura. Suas funções externas exigem `unsafe`: o chamador deve
//! fornecer uma base MMIO válida, ponteiros de saída válidos e serializar as
//! operações de leitura, modificação e escrita de registradores. Veja o
//! cabeçalho C para o contrato completo do hardware.
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C; mantém os nomes do C
// (tipos, funções e constantes), que não seguem as convenções de nomes do Rust.
#[allow(non_camel_case_types, non_snake_case, non_upper_case_globals)]
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
