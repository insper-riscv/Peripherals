// SPDX-License-Identifier: Apache-2.0
//! Ligações cruas para `driver/c/rv32_timer.h` e sua implementação em C compilada.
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
//! | `Rv32TimerCount` | `rv32_timer_count` |
//! | `Rv32TimerIrqEnable` | `rv32_timer_irq_enable` |
//! | `Rv32TimerLoad` | `rv32_timer_load` |
//! | `Rv32TimerNew` | `rv32_timer_new` |
//! | `Rv32TimerOneShot` | `rv32_timer_one_shot` |
//! | `Rv32TimerOverflowReadClear` | `rv32_timer_overflow_read_clear` |
//! | `Rv32TimerPlatformNew` | `rv32_timer_platform_new` |
//! | `Rv32TimerPwmEnable` | `rv32_timer_pwm_enable` |
//! | `Rv32TimerPwmRead` | `rv32_timer_pwm_read` |
//! | `Rv32TimerReset` | `rv32_timer_reset` |
//! | `Rv32TimerSetDivider` | `rv32_timer_set_divider` |
//! | `Rv32TimerSetDuty` | `rv32_timer_set_duty` |
//! | `Rv32TimerSetTop` | `rv32_timer_set_top` |
//! | `Rv32TimerStart` | `rv32_timer_start` |
//! | `Rv32TimerStop` | `rv32_timer_stop` |
//! | `Rv32TimerValid` | `rv32_timer_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
