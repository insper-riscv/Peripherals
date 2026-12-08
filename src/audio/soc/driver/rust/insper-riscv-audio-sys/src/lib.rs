// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_audio.h` e para a sua implementação em C compilada.
//!
//! Este crate deliberadamente não oferece modelo de posse, sincronização nem uma
//! abstração segura em Rust para o periférico audio. As suas funções externas exigem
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
//! | `Rv32AudioClearErrors` | `rv32_audio_clear_errors` |
//! | `Rv32AudioClocks` | `rv32_audio_clocks` |
//! | `Rv32AudioErrorInterrupt` | `rv32_audio_error_interrupt` |
//! | `Rv32AudioInstanceCount` | `rv32_audio_instance_count` |
//! | `Rv32AudioNew` | `rv32_audio_new` |
//! | `Rv32AudioPlayback` | `rv32_audio_playback` |
//! | `Rv32AudioPlaybackDepth` | `rv32_audio_playback_depth` |
//! | `Rv32AudioReceiveInterrupt` | `rv32_audio_receive_interrupt` |
//! | `Rv32AudioRecording` | `rv32_audio_recording` |
//! | `Rv32AudioRecordingDepth` | `rv32_audio_recording_depth` |
//! | `Rv32AudioRxReady` | `rv32_audio_rx_ready` |
//! | `Rv32AudioSetBitDivider` | `rv32_audio_set_bit_divider` |
//! | `Rv32AudioSetSampleWidth` | `rv32_audio_set_sample_width` |
//! | `Rv32AudioSetSlotBits` | `rv32_audio_set_slot_bits` |
//! | `Rv32AudioSetToneAmplitude` | `rv32_audio_set_tone_amplitude` |
//! | `Rv32AudioSetToneHalfPeriod` | `rv32_audio_set_tone_half_period` |
//! | `Rv32AudioSetXckModulus` | `rv32_audio_set_xck_modulus` |
//! | `Rv32AudioSetXckStep` | `rv32_audio_set_xck_step` |
//! | `Rv32AudioTone` | `rv32_audio_tone` |
//! | `Rv32AudioTransmitInterrupt` | `rv32_audio_transmit_interrupt` |
//! | `Rv32AudioTryRead` | `rv32_audio_try_read` |
//! | `Rv32AudioTryWrite` | `rv32_audio_try_write` |
//! | `Rv32AudioTxReady` | `rv32_audio_tx_ready` |
//! | `Rv32AudioValid` | `rv32_audio_valid` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
