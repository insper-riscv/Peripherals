// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_i2c.h` e sua implementação em C compilada.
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
//! | `Rv32I2cAbort` | `rv32_i2c_abort` |
//! | `Rv32I2cArbitrationLost` | `rv32_i2c_arbitration_lost` |
//! | `Rv32I2cBusActive` | `rv32_i2c_bus_active` |
//! | `Rv32I2cBusy` | `rv32_i2c_busy` |
//! | `Rv32I2cClearEvents` | `rv32_i2c_clear_events` |
//! | `Rv32I2cCommand` | `rv32_i2c_command` |
//! | `Rv32I2cDone` | `rv32_i2c_done` |
//! | `Rv32I2cDoneInterrupt` | `rv32_i2c_done_interrupt` |
//! | `Rv32I2cEnable` | `rv32_i2c_enable` |
//! | `Rv32I2cErrorInterrupt` | `rv32_i2c_error_interrupt` |
//! | `Rv32I2cInstanceCount` | `rv32_i2c_instance_count` |
//! | `Rv32I2cNack` | `rv32_i2c_nack` |
//! | `Rv32I2cNew` | `rv32_i2c_new` |
//! | `Rv32I2cReadAck` | `rv32_i2c_read_ack` |
//! | `Rv32I2cReadStop` | `rv32_i2c_read_stop` |
//! | `Rv32I2cReceivedByte` | `rv32_i2c_received_byte` |
//! | `Rv32I2cRejected` | `rv32_i2c_rejected` |
//! | `Rv32I2cSetDivider` | `rv32_i2c_set_divider` |
//! | `Rv32I2cStartWrite` | `rv32_i2c_start_write` |
//! | `Rv32I2cStop` | `rv32_i2c_stop` |
//! | `Rv32I2cValid` | `rv32_i2c_valid` |
//! | `Rv32I2cWriteByte` | `rv32_i2c_write_byte` |
//! | `Rv32I2cWriteStop` | `rv32_i2c_write_stop` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
