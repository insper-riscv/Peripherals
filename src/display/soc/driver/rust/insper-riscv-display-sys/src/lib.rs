// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_display.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração segura em Rust para o periférico. Suas funções externas exigem `unsafe`:
//! quem chama deve fornecer uma base MMIO válida e ponteiros de saída válidos, e
//! serializar as operações de leitura, modificação e escrita nos registradores.
//! O contrato completo do hardware está no cabeçalho em C.
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho em C, que mantém os nomes do C
// (tipos, funções e constantes fora das convenções de nomenclatura do Rust).
#[allow(non_camel_case_types, non_snake_case, non_upper_case_globals)]
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
