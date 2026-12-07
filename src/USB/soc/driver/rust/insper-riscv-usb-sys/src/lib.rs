// SPDX-License-Identifier: Apache-2.0
//! Ligações brutas para `driver/c/rv32_usb.h` e sua implementação C compilada.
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
//! | `Rv32UsbBridgeClearError` | `rv32_usb_bridge_clear_error` |
//! | `Rv32UsbBridgeStatus` | `rv32_usb_bridge_status` |
//! | `Rv32UsbCallCode` | `rv32_usb_call_code` |
//! | `Rv32UsbChipHoldReset` | `rv32_usb_chip_hold_reset` |
//! | `Rv32UsbChipReset` | `rv32_usb_chip_reset` |
//! | `Rv32UsbHpiMailboxReceive` | `rv32_usb_hpi_mailbox_receive` |
//! | `Rv32UsbHpiMailboxSend` | `rv32_usb_hpi_mailbox_send` |
//! | `Rv32UsbHpiReadWords` | `rv32_usb_hpi_read_words` |
//! | `Rv32UsbHpiSetAddress` | `rv32_usb_hpi_set_address` |
//! | `Rv32UsbHpiStatus` | `rv32_usb_hpi_status` |
//! | `Rv32UsbHpiWriteWords` | `rv32_usb_hpi_write_words` |
//! | `Rv32UsbInstanceCount` | `rv32_usb_instance_count` |
//! | `Rv32UsbInstanceNew` | `rv32_usb_instance_new` |
//! | `Rv32UsbIrqMask` | `rv32_usb_irq_mask` |
//! | `Rv32UsbLcpRun` | `rv32_usb_lcp_run` |
//! | `Rv32UsbLoadCode` | `rv32_usb_load_code` |
//! | `Rv32UsbNew` | `rv32_usb_new` |
//! | `Rv32UsbPlatformNew` | `rv32_usb_platform_new` |
//! | `Rv32UsbPortRead` | `rv32_usb_port_read` |
//! | `Rv32UsbPortWrite` | `rv32_usb_port_write` |
//! | `Rv32UsbProfileNew` | `rv32_usb_profile_new` |
//! | `Rv32UsbProfileUnverified` | `rv32_usb_profile_unverified` |
//! | `Rv32UsbReadCtrlReg` | `rv32_usb_read_ctrl_reg` |
//! | `Rv32UsbRunCode` | `rv32_usb_run_code` |
//! | `Rv32UsbSetTiming` | `rv32_usb_set_timing` |
//! | `Rv32UsbSmoke` | `rv32_usb_smoke` |
//! | `Rv32UsbValid` | `rv32_usb_valid` |
//! | `Rv32UsbWriteCtrlReg` | `rv32_usb_write_ctrl_reg` |
//! | `kRv32UsbBridgeBusy` | `RV32_USB_BRIDGE_BUSY` |
//! | `kRv32UsbBridgeDreq` | `RV32_USB_BRIDGE_DREQ` |
//! | `kRv32UsbBridgeError` | `RV32_USB_BRIDGE_ERROR` |
//! | `kRv32UsbBridgeInt0` | `RV32_USB_BRIDGE_INT0` |
//! | `kRv32UsbBridgeInt1` | `RV32_USB_BRIDGE_INT1` |
//! | `kRv32UsbDefaultInstance` | `RV32_USB_DEFAULT_INSTANCE` |
//! | `kRv32UsbEBridge` | `RV32_USB_E_BRIDGE` |
//! | `kRv32UsbEBusyTimeout` | `RV32_USB_E_BUSY_TIMEOUT` |
//! | `kRv32UsbEInvalid` | `RV32_USB_E_INVALID` |
//! | `kRv32UsbEMailboxTimeout` | `RV32_USB_E_MAILBOX_TIMEOUT` |
//! | `kRv32UsbENak` | `RV32_USB_E_NAK` |
//! | `kRv32UsbEVerify` | `RV32_USB_E_VERIFY` |
//! | `kRv32UsbOk` | `RV32_USB_OK` |
//! | `kRv32UsbPortAddress` | `RV32_USB_PORT_ADDRESS` |
//! | `kRv32UsbPortData` | `RV32_USB_PORT_DATA` |
//! | `kRv32UsbPortMailbox` | `RV32_USB_PORT_MAILBOX` |
//! | `kRv32UsbPortStatus` | `RV32_USB_PORT_STATUS` |
//!
//! <!-- nomes-c-rust:fim -->
#![no_std]

// Código gerado pelo bindgen a partir do cabeçalho C. O build.rs converte os
// nomes de funções e constantes para o estilo do Rust (veja o mapa acima).
mod bindings {
    include!(concat!(env!("OUT_DIR"), "/bindings.rs"));
}

pub use bindings::*;
