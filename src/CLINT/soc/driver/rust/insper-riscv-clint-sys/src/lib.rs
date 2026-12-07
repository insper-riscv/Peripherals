// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_clint.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração Rust segura. Suas funções externas exigem `unsafe`: quem chama deve
//! fornecer uma base MMIO válida e ponteiros de saída válidos, e serializar as
//! operações de leitura/modificação/escrita dos registradores. O contrato
//! completo do hardware está no cabeçalho C.
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C: os nomes seguem o C e
// não a convenção de nomenclatura do Rust.
#[allow(non_camel_case_types, non_snake_case, non_upper_case_globals)]
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
