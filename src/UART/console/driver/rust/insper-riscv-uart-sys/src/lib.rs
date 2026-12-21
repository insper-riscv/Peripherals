// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_uart.h` e sua implementação em C compilada.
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
//! | `Rv32UartClearErrors` | `rv32_uart_clear_errors` |
//! | `Rv32UartFlowConfigure` | `rv32_uart_flow_configure` |
//! | `Rv32UartIrqConfigure` | `rv32_uart_irq_configure` |
//! | `Rv32UartLineConfigure` | `rv32_uart_line_configure` |
//! | `Rv32UartNew` | `rv32_uart_new` |
//! | `Rv32UartPlatformNew` | `rv32_uart_platform_new` |
//! | `Rv32UartStatusRead` | `rv32_uart_status_read` |
//! | `Rv32UartTryRead` | `rv32_uart_try_read` |
//! | `Rv32UartTryWrite` | `rv32_uart_try_write` |
//! | `Rv32UartTxIdle` | `rv32_uart_tx_idle` |
//! | `Rv32UartValid` | `rv32_uart_valid` |
//! | `Rv32UartWrite` | `rv32_uart_write` |
//! | `kRv32UartDefaultInstance` | `RV32_UART_DEFAULT_INSTANCE` |
//! | `kRv32UartJtag` | `RV32_UART_JTAG` |
//! | `kRv32UartJtagInstance` | `RV32_UART_JTAG_INSTANCE` |
//! | `kRv32UartParityEven` | `RV32_UART_PARITY_EVEN` |
//! | `kRv32UartParityNone` | `RV32_UART_PARITY_NONE` |
//! | `kRv32UartParityOdd` | `RV32_UART_PARITY_ODD` |
//! | `kRv32UartSerial` | `RV32_UART_SERIAL` |
//! | `kRv32UartSerialInstance` | `RV32_UART_SERIAL_INSTANCE` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
