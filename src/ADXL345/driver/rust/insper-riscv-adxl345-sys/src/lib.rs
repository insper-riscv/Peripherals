// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_adxl345.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico ADXL345. As suas funções externas exigem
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
//! | `Rv32Adxl345Busy` | `rv32_adxl345_busy` |
//! | `Rv32Adxl345ClearEvents` | `rv32_adxl345_clear_events` |
//! | `Rv32Adxl345Configured` | `rv32_adxl345_configured` |
//! | `Rv32Adxl345DeviceId` | `rv32_adxl345_device_id` |
//! | `Rv32Adxl345Enable` | `rv32_adxl345_enable` |
//! | `Rv32Adxl345EnableInterrupt` | `rv32_adxl345_enable_interrupt` |
//! | `Rv32Adxl345FullResolution` | `rv32_adxl345_full_resolution` |
//! | `Rv32Adxl345InstanceCount` | `rv32_adxl345_instance_count` |
//! | `Rv32Adxl345InterruptTriggered` | `rv32_adxl345_interrupt_triggered` |
//! | `Rv32Adxl345New` | `rv32_adxl345_new` |
//! | `Rv32Adxl345SampleReady` | `rv32_adxl345_sample_ready` |
//! | `Rv32Adxl345SetDivider` | `rv32_adxl345_set_divider` |
//! | `Rv32Adxl345SetPeriod` | `rv32_adxl345_set_period` |
//! | `Rv32Adxl345SetRange` | `rv32_adxl345_set_range` |
//! | `Rv32Adxl345SetRate` | `rv32_adxl345_set_rate` |
//! | `Rv32Adxl345Valid` | `rv32_adxl345_valid` |
//! | `Rv32Adxl345ValidSample` | `rv32_adxl345_valid_sample` |
//! | `Rv32Adxl345X` | `rv32_adxl345_x` |
//! | `Rv32Adxl345Y` | `rv32_adxl345_y` |
//! | `Rv32Adxl345Z` | `rv32_adxl345_z` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
