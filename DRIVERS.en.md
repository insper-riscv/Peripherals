# Platform-selected C and Rust drivers

🌐 [Português](DRIVERS.md) · [English](DRIVERS.en.md)

## 1. Overview

The repository provides 25 C drivers, each with its safe Rust pair and its `-sys`
crate. The table in section 2 lists 18 of them, and the other seven (GPIO, TIMER,
UART, CLINT, PLIC, DISPLAY and FLASH) have their own constructor APIs. GPIO offers
logical group selection
for boards such as the MKR Vidor, where `GPIO::group(2)?.get(0)?` selects pin zero of
group two; physical pin numbers and group register strides come from the map.

## 2. Drivers

| Driver | Under `src/` | Canonical kinds |
| :--- | :--- | :--- |
| SPI | `SPI/master/driver` | spi |
| SD_SPI | `SD/spi/driver` | sd_spi |
| I2C | `I2C/soc/driver` | i2c |
| IR | `IR/soc/driver` | ir |
| LCD | `LCD/soc/driver` | lcd |
| KEYBOARD | `PS2/keyboard/driver` | ps2 |
| MOUSE | `PS2/mouse/driver` | ps2 |
| AUDIO | `audio/soc/driver` | audio, hdmi_audio |
| ADXL345 | `ADXL345/driver` | adxl345 |
| ADC | `ADC/soc/driver` | adc |
| ETH | `ETH/mac/driver` | eth |
| TV | `TV/soc/driver` | tv |
| MIPI | `MIPI/soc/driver` | mipi |
| SD | `SD/native/driver` | sd_native |
| VIDEO | `video/soc/driver` | video |
| HDMI | `HDMI/soc/driver` | hdmi, hdmi_tmds |
| WIFI | `WIFI/nina/driver` | wifi |
| USB | `USB/soc/driver` | usb |

## 3. Platform selection

Each driver's README describes capabilities and points to C templates and
Rust function documentation. The SDK 0.10.0 reads `driver.yaml`, generates
platform tables and vendors only mapped drivers. Rust applications depend on
the safe crate, which links the C implementation through generated bindings.
No base address is passed by application code. Placeholder addresses are zero
and unavailable until configured; constructors never access hardware.

## 4. Safe Rust handles

Safe Rust handles have private state and validated logical indices. Operations
that cannot fail after validation return values directly. Busy queues, bounded
polling, unsupported backend features and hardware errors remain explicit.
Callers must serialize configuration with interrupt handlers and other handles.

## 5. Use in C and examples

Every handle is created by an `Rv32XxxNew` function (for example `Rv32GpioNew` and `Rv32TimerNew`), without
dynamic allocation. The APIs take pin, digit or source numbers, and addresses and masks stay in the implementation.
The usage pattern is described in the [GPIO driver](docs/en/GPIO/gpio.md), section 10.

Each C descriptor also supplies an example template. The SDK generates a standalone C project in
`vendor/<DRIVER>/example`, which inherits the platform and the profile of the application. The examples use
constructors, numeric indices and bounded waits, and the FLASH example only reads the status. Copy the generated
project before editing the managed files.

## 6. Scope

These are controller drivers, not networking, filesystem or device protocol stacks.
USB wraps the FPGA HPI bridge without relying on the existing unverified BIOS
constants. Ethernet exposes MAC/MDIO/frame buffers, Wi-Fi exposes NINA transports
and SD exposes the controller. PHY, card, codec and sensor startup and higher
protocols are application-specific. Generated smoke examples only inspect
non-consuming status and do not prove attached-device operation.

## 7. Reproduce validation

Use the project's pinned CI development image, with at most 8 GiB and no swap.
`make driver-test new-driver-test usb-driver-test` runs strict C compilation,
existing driver regressions and side-effect-aware bus models (W1C, consuming
reads, write-only buffers, bounds, byte packing and busy paths).
`bash tests/c/check-rust-drivers.sh` checks formatting, native tests,
compile-fail/no-run documentation, Clippy and RV32I/RV32IM builds.
The `stable` channel declared in `rust-toolchain.toml` (with Clippy, rustfmt and the RV32I and
RV32IM targets) runs every check, and the MSRV declared by the crates is Rust 1.85.
The `*-sys` crates convert the C names to Rust style in `build.rs`, which only calls the single script `src/driver-common/build_driver.rs`. The
`rv32_mmio.h` of each driver is a copy of the canonical `src/driver-common/rv32_mmio.h`, and
`tests/c/check-shared-mmio.sh` (`--fix` rewrites them) rejects any divergence, and
`uv run --no-project python tests/c/generate_rust_sys_name_map.py <target>` refreshes the
name map in each crate documentation.
The SDK has additional generation/ownership and complete-project build tests.

RTL regressions use the existing `tests/python/runner.py` catalog. Driver bus
models and peripheral RTL tests are separate layers, and neither covers physical
devices or an end-to-end board SoC/device simulation.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
