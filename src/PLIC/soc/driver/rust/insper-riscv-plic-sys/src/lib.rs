// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_plic.h` e sua implementação em C compilada.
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
//! | `Rv32PlicClaim` | `rv32_plic_claim` |
//! | `Rv32PlicComplete` | `rv32_plic_complete` |
//! | `Rv32PlicEnable` | `rv32_plic_enable` |
//! | `Rv32PlicNew` | `rv32_plic_new` |
//! | `Rv32PlicPending` | `rv32_plic_pending` |
//! | `Rv32PlicPlatformNew` | `rv32_plic_platform_new` |
//! | `Rv32PlicSetPriority` | `rv32_plic_set_priority` |
//! | `Rv32PlicSetThreshold` | `rv32_plic_set_threshold` |
//! | `Rv32PlicValid` | `rv32_plic_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
