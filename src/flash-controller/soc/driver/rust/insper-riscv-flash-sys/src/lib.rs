// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_flash.h` e sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem
//! abstração segura em Rust para o periférico. Suas funções externas exigem `unsafe`:
//! quem chama deve fornecer uma base MMIO válida e ponteiros de saída válidos, e
//! serializar as operações de leitura, modificação e escrita nos registradores.
//! O contrato completo do hardware está no cabeçalho em C.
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
//! | `Rv32FlashBufferWord` | `rv32_flash_buffer_word` |
//! | `Rv32FlashBusy` | `rv32_flash_busy` |
//! | `Rv32FlashIrqAcknowledge` | `rv32_flash_irq_acknowledge` |
//! | `Rv32FlashIrqConfigure` | `rv32_flash_irq_configure` |
//! | `Rv32FlashIrqPending` | `rv32_flash_irq_pending` |
//! | `Rv32FlashNew` | `rv32_flash_new` |
//! | `Rv32FlashPlatformNew` | `rv32_flash_platform_new` |
//! | `Rv32FlashRefused` | `rv32_flash_refused` |
//! | `Rv32FlashSubmit` | `rv32_flash_submit` |
//! | `Rv32FlashValid` | `rv32_flash_valid` |
//! | `kRv32FlashEraseSector` | `RV32_FLASH_ERASE_SECTOR` |
//! | `kRv32FlashProgramPage` | `RV32_FLASH_PROGRAM_PAGE` |
//! | `kRv32FlashProtectSector` | `RV32_FLASH_PROTECT_SECTOR` |
//! | `kRv32FlashUnprotectSector` | `RV32_FLASH_UNPROTECT_SECTOR` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
