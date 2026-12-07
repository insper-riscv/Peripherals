// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_ir.h` e sua implementação C compilada.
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
//! | `Rv32IrClearEvents` | `rv32_ir_clear_events` |
//! | `Rv32IrEnable` | `rv32_ir_enable` |
//! | `Rv32IrErrorInterrupt` | `rv32_ir_error_interrupt` |
//! | `Rv32IrExtendedAddresses` | `rv32_ir_extended_addresses` |
//! | `Rv32IrFlush` | `rv32_ir_flush` |
//! | `Rv32IrFrameInterrupt` | `rv32_ir_frame_interrupt` |
//! | `Rv32IrInstanceCount` | `rv32_ir_instance_count` |
//! | `Rv32IrNew` | `rv32_ir_new` |
//! | `Rv32IrRawInterrupt` | `rv32_ir_raw_interrupt` |
//! | `Rv32IrRawMarkCycles` | `rv32_ir_raw_mark_cycles` |
//! | `Rv32IrRawSpaceCycles` | `rv32_ir_raw_space_cycles` |
//! | `Rv32IrReady` | `rv32_ir_ready` |
//! | `Rv32IrTryRead` | `rv32_ir_try_read` |
//! | `Rv32IrValid` | `rv32_ir_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
