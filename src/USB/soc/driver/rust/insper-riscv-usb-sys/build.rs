// SPDX-License-Identifier: Apache-2.0
//! Roteiro de build da crate: delega ao roteiro compartilhado de `driver-common`.

#[path = "../../../../../driver-common/build_driver.rs"]
mod build_driver;

fn main() {
    build_driver::run("usb", "Usb", &["rv32_usb_unverified.c"]);
}
