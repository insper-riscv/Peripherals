// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_gpio.h` e sua implementação C compilada.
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
//! | `Rv32GpioClear` | `rv32_gpio_clear` |
//! | `Rv32GpioGetDirection` | `rv32_gpio_get_direction` |
//! | `Rv32GpioGroupCount` | `rv32_gpio_group_count` |
//! | `Rv32GpioGroupNew` | `rv32_gpio_group_new` |
//! | `Rv32GpioIrqConfigure` | `rv32_gpio_irq_configure` |
//! | `Rv32GpioIrqContains` | `rv32_gpio_irq_contains` |
//! | `Rv32GpioIrqEnable` | `rv32_gpio_irq_enable` |
//! | `Rv32GpioIrqReadClear` | `rv32_gpio_irq_read_clear` |
//! | `Rv32GpioNew` | `rv32_gpio_new` |
//! | `Rv32GpioPinDirection` | `rv32_gpio_pin_direction` |
//! | `Rv32GpioPinIrqConfigure` | `rv32_gpio_pin_irq_configure` |
//! | `Rv32GpioPinRead` | `rv32_gpio_pin_read` |
//! | `Rv32GpioPinToggle` | `rv32_gpio_pin_toggle` |
//! | `Rv32GpioPinWrite` | `rv32_gpio_pin_write` |
//! | `Rv32GpioPlatformGroupNew` | `rv32_gpio_platform_group_new` |
//! | `Rv32GpioPlatformNew` | `rv32_gpio_platform_new` |
//! | `Rv32GpioRead` | `rv32_gpio_read` |
//! | `Rv32GpioReadOutput` | `rv32_gpio_read_output` |
//! | `Rv32GpioSet` | `rv32_gpio_set` |
//! | `Rv32GpioSetDirection` | `rv32_gpio_set_direction` |
//! | `Rv32GpioToggle` | `rv32_gpio_toggle` |
//! | `Rv32GpioValid` | `rv32_gpio_valid` |
//! | `Rv32GpioWrite` | `rv32_gpio_write` |
//! | `kRv32GpioDefaultInstance` | `RV32_GPIO_DEFAULT_INSTANCE` |
//! | `kRv32GpioGroupBytes` | `RV32_GPIO_GROUP_BYTES` |
//! | `kRv32GpioInput` | `RV32_GPIO_INPUT` |
//! | `kRv32GpioIrqBothEdges` | `RV32_GPIO_IRQ_BOTH_EDGES` |
//! | `kRv32GpioIrqDisabled` | `RV32_GPIO_IRQ_DISABLED` |
//! | `kRv32GpioIrqFallingEdge` | `RV32_GPIO_IRQ_FALLING_EDGE` |
//! | `kRv32GpioIrqHighLevel` | `RV32_GPIO_IRQ_HIGH_LEVEL` |
//! | `kRv32GpioIrqLowLevel` | `RV32_GPIO_IRQ_LOW_LEVEL` |
//! | `kRv32GpioIrqRisingEdge` | `RV32_GPIO_IRQ_RISING_EDGE` |
//! | `kRv32GpioKeysInstance` | `RV32_GPIO_KEYS_INSTANCE` |
//! | `kRv32GpioOutputPin` | `RV32_GPIO_OUTPUT_PIN` |
//! | `kRv32GpioSwitchesInstance` | `RV32_GPIO_SWITCHES_INSTANCE` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
