// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_adxl345.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico ADXL345. As suas funções externas exigem
//! `unsafe`: o chamador deve fornecer uma base MMIO válida, a configuração real do
//! periférico e ponteiros de saída válidos, além de serializar as operações de
//! leitura, modificação e escrita dos registradores. Veja o cabeçalho C para o
//! contrato completo de hardware.
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C: os nomes seguem as
// convenções do C e não as do Rust, por isso as verificações de nomenclatura
// ficam desligadas apenas neste módulo.
#[allow(non_camel_case_types, non_snake_case, non_upper_case_globals)]
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
