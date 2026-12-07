// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas a `driver/c/rv32_wifi.h` e à sua implementação C compilada.
//!
//! Este crate não oferece, de propósito, modelo de posse, sincronização nem
//! abstração Rust segura para o Wi-Fi. Suas funções externas exigem `unsafe`: o
//! chamador deve fornecer uma alça válida, ponteiros de saída válidos e
//! serializar as operações de leitura, modificação e escrita dos registradores.
//! O cabeçalho C descreve o contrato completo do hardware.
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
//! | `Rv32WifiAcknowledge` | `rv32_wifi_acknowledge` |
//! | `Rv32WifiBootloaderMode` | `rv32_wifi_bootloader_mode` |
//! | `Rv32WifiClearEvents` | `rv32_wifi_clear_events` |
//! | `Rv32WifiFallInterrupt` | `rv32_wifi_fall_interrupt` |
//! | `Rv32WifiInstanceCount` | `rv32_wifi_instance_count` |
//! | `Rv32WifiNew` | `rv32_wifi_new` |
//! | `Rv32WifiResetPulse` | `rv32_wifi_reset_pulse` |
//! | `Rv32WifiResetting` | `rv32_wifi_resetting` |
//! | `Rv32WifiRiseInterrupt` | `rv32_wifi_rise_interrupt` |
//! | `Rv32WifiRun` | `rv32_wifi_run` |
//! | `Rv32WifiSpiBusy` | `rv32_wifi_spi_busy` |
//! | `Rv32WifiSpiClearEvents` | `rv32_wifi_spi_clear_events` |
//! | `Rv32WifiSpiSelect` | `rv32_wifi_spi_select` |
//! | `Rv32WifiSpiSetDivider` | `rv32_wifi_spi_set_divider` |
//! | `Rv32WifiSpiTryRead` | `rv32_wifi_spi_try_read` |
//! | `Rv32WifiSpiTryWrite` | `rv32_wifi_spi_try_write` |
//! | `Rv32WifiUartClearErrors` | `rv32_wifi_uart_clear_errors` |
//! | `Rv32WifiUartTryRead` | `rv32_wifi_uart_try_read` |
//! | `Rv32WifiUartTryWrite` | `rv32_wifi_uart_try_write` |
//! | `Rv32WifiValid` | `rv32_wifi_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
