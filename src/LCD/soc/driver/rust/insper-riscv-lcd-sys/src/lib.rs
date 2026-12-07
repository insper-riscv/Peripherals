// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_lcd.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico LCD. As suas funções externas exigem
//! `unsafe`: o chamador deve fornecer uma base MMIO válida, a configuração real do
//! periférico e ponteiros de saída válidos, além de serializar as operações de
//! leitura, modificação e escrita dos registradores. Veja o cabeçalho C para o
//! contrato completo de hardware.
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
//! | `Rv32LcdBacklight` | `rv32_lcd_backlight` |
//! | `Rv32LcdBusy` | `rv32_lcd_busy` |
//! | `Rv32LcdBusyPolling` | `rv32_lcd_busy_polling` |
//! | `Rv32LcdClear` | `rv32_lcd_clear` |
//! | `Rv32LcdClearErrors` | `rv32_lcd_clear_errors` |
//! | `Rv32LcdCursor` | `rv32_lcd_cursor` |
//! | `Rv32LcdEmptyInterrupt` | `rv32_lcd_empty_interrupt` |
//! | `Rv32LcdInitializing` | `rv32_lcd_initializing` |
//! | `Rv32LcdInstanceCount` | `rv32_lcd_instance_count` |
//! | `Rv32LcdNew` | `rv32_lcd_new` |
//! | `Rv32LcdPower` | `rv32_lcd_power` |
//! | `Rv32LcdQueueLevel` | `rv32_lcd_queue_level` |
//! | `Rv32LcdTryCommand` | `rv32_lcd_try_command` |
//! | `Rv32LcdTryWrite` | `rv32_lcd_try_write` |
//! | `Rv32LcdValid` | `rv32_lcd_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
