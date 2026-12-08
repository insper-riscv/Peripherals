// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_clint.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração Rust segura. Suas funções externas exigem `unsafe`: quem chama deve
//! fornecer uma base MMIO válida e ponteiros de saída válidos, e serializar as
//! operações de leitura/modificação/escrita dos registradores. O contrato
//! completo do hardware está no cabeçalho C.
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
//! | `Rv32ClintNew` | `rv32_clint_new` |
//! | `Rv32ClintPlatformNew` | `rv32_clint_platform_new` |
//! | `Rv32ClintSetDeadline` | `rv32_clint_set_deadline` |
//! | `Rv32ClintSoftwareIrq` | `rv32_clint_software_irq` |
//! | `Rv32ClintSoftwareIrqPending` | `rv32_clint_software_irq_pending` |
//! | `Rv32ClintTime` | `rv32_clint_time` |
//! | `Rv32ClintValid` | `rv32_clint_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
