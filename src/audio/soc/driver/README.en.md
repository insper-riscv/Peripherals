# AUDIO driver

🌐 [Português](README.md) · [English](README.en.md)

## 1. Overview

The C implementation is in `c/`. Rust uses bindgen in `rust/insper-riscv-audio-sys` and a `no_std` safe API in `rust/insper-riscv-audio`. Run `cargo doc --no-deps` in the workspace for examples of every public operation.

## 2. Construction

Construct with `Rv32AudioNew(instance)` or `Audio::instance(instance)`; `Audio::new()` selects instance zero. The index selects a platform instance, not a physical address. Construction performs no MMIO or reset. Unconfigured placeholder headers deliberately report no available hardware.

## 3. SDK integration

The SDK discovers `c/driver.yaml`, matches `kind` (and PS/2 `device`) in `platform.yaml`, and generates address and variant tables under `vendor/AUDIO`. For Rust it adds only the safe crate as a direct Cargo dependency; the sys crate builds and links the same C implementation. Generated files must not be edited in place, because regeneration refuses to overwrite hand edits.

## 4. Validation and concurrency

C operations validate their handle and arguments. Rust validates handles and bounded values at construction, then uses private fields and borrowing handles for pins, channels and buffer words. Register accesses with no runtime failure are infallible; FIFO readiness, busy devices and bounded polling remain fallible. Configuration must be serialized with other handles and interrupt handlers, since these wrappers provide neither a system-wide lock nor an interrupt dispatcher.

## 5. Examples

The `c/examples/main.c.in` and `main.rs.in` templates become independent projects in `vendor/AUDIO/example/`, including `rv32.toml`, editor tasks and Dev Container files. They only inspect non-consuming status and capability state, so they are compile and API smoke examples, not external-device functional tests.

## 6. C operations

| Operation | Description |
| :--- | :--- |
| `Rv32AudioPlayback` | Enable playback; codec setup and clock policy remain explicit. |
| `Rv32AudioRecording` | Enable recording; codec setup and clock policy remain explicit. |
| `Rv32AudioTransmitInterrupt` | Enable the transmit interrupt; codec setup and clock policy remain explicit. |
| `Rv32AudioReceiveInterrupt` | Enable the receive interrupt; codec setup and clock policy remain explicit. |
| `Rv32AudioErrorInterrupt` | Enable the error interrupt; codec setup and clock policy remain explicit. |
| `Rv32AudioClocks` | Enable the audio clocks; codec setup and clock policy remain explicit. |
| `Rv32AudioTone` | Enable the tone generator; codec setup and clock policy remain explicit. |
| `Rv32AudioTxReady` | Whether the playback queue can accept a sample. |
| `Rv32AudioRxReady` | Whether the recording queue contains a sample. |
| `Rv32AudioTryWrite` | Queue one signed sample; left and right alternate. |
| `Rv32AudioTryRead` | Pop one sign-extended sample from the recording queue. |
| `Rv32AudioClearErrors` | Clear only playback underflow, recording overflow and dropped write. |
| `Rv32AudioPlaybackDepth` | Read hardware-reported playback capacity. |
| `Rv32AudioRecordingDepth` | Read hardware-reported recording capacity. |
| `Rv32AudioSetXckStep` | Configure the master-clock accumulator with clocks disabled. |
| `Rv32AudioSetXckModulus` | Configure the master-clock accumulator with clocks disabled. |
| `Rv32AudioSetBitDivider` | Configure the bit divider with playback and clocks stopped. |
| `Rv32AudioSetSlotBits` | Configure the slot width with playback and clocks stopped. |
| `Rv32AudioSetToneHalfPeriod` | Configure the tone half period with playback and clocks stopped. |
| `Rv32AudioSetToneAmplitude` | Configure the tone amplitude with playback and clocks stopped. |
| `Rv32AudioSetSampleWidth` | Select a typed sample width; hardware state changes should be serialized. |

External codec, sensor and transmitter setup remains board and device specific. No undocumented initialization sequence is assumed.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../../LICENSE).
