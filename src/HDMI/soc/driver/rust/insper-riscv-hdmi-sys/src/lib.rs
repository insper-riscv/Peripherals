// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas com `driver/c/rv32_hdmi.h` e sua implementação em C compilada.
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
//! | `Rv32HdmiChannelBits` | `rv32_hdmi_channel_bits` |
//! | `Rv32HdmiClearEvents` | `rv32_hdmi_clear_events` |
//! | `Rv32HdmiEnable` | `rv32_hdmi_enable` |
//! | `Rv32HdmiFrameCount` | `rv32_hdmi_frame_count` |
//! | `Rv32HdmiFrameInterrupt` | `rv32_hdmi_frame_interrupt` |
//! | `Rv32HdmiHasInitialization` | `rv32_hdmi_has_initialization` |
//! | `Rv32HdmiHeight` | `rv32_hdmi_height` |
//! | `Rv32HdmiIndexed` | `rv32_hdmi_indexed` |
//! | `Rv32HdmiInitializationNack` | `rv32_hdmi_initialization_nack` |
//! | `Rv32HdmiInitialized` | `rv32_hdmi_initialized` |
//! | `Rv32HdmiInitializing` | `rv32_hdmi_initializing` |
//! | `Rv32HdmiInstanceCount` | `rv32_hdmi_instance_count` |
//! | `Rv32HdmiMode` | `rv32_hdmi_mode` |
//! | `Rv32HdmiNew` | `rv32_hdmi_new` |
//! | `Rv32HdmiPaletteWrite` | `rv32_hdmi_palette_write` |
//! | `Rv32HdmiPixelBits` | `rv32_hdmi_pixel_bits` |
//! | `Rv32HdmiPixelClockKhz` | `rv32_hdmi_pixel_clock_khz` |
//! | `Rv32HdmiRestartInitialization` | `rv32_hdmi_restart_initialization` |
//! | `Rv32HdmiTransmitterInterrupt` | `rv32_hdmi_transmitter_interrupt` |
//! | `Rv32HdmiTransmitterIrqEnable` | `rv32_hdmi_transmitter_irq_enable` |
//! | `Rv32HdmiValid` | `rv32_hdmi_valid` |
//! | `Rv32HdmiVerticalBlank` | `rv32_hdmi_vertical_blank` |
//! | `Rv32HdmiVerticalSync` | `rv32_hdmi_vertical_sync` |
//! | `Rv32HdmiWidth` | `rv32_hdmi_width` |
//! | `Rv32HdmiWordCount` | `rv32_hdmi_word_count` |
//! | `Rv32HdmiWriteWord` | `rv32_hdmi_write_word` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
