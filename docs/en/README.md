# Documentation index

🌐 [Português](../pt-br/README.md) · [English](../en/README.md)

## 1. Repository

| Document | Subject |
| :--- | :--- |
| [structure.md](repository/structure.md) | Folders, bus ports and tests. |
| [DRIVERS.en.md](../../DRIVERS.en.md) | C and Rust drivers. |
| [RUST-DRIVER-INVARIANTS.en.md](../../RUST-DRIVER-INVARIANTS.en.md) | Invariants of the Rust drivers. |
| [usb_driver.md](USB/usb_driver.md) | C driver of the USB bridge and the CY7C67200 chip. |
| [ps2_host.md](PS2/ps2_host.md) | PS/2 physical layer, used by keyboard and mouse. |
| [sd_cartao.md](SD/sd_cartao.md) | SD card in the SoC, raw or with a file system. |
| [formal.md](formal/formal.md) | What the formal proofs guarantee and how they run. |
| [README.md](bugs/README.md) | Defects found in the peripherals and their fixes. |
| [GPIO_READ_MAP_SHIFTED.md](bugs/GPIO_READ_MAP_SHIFTED.md) | Defect of the GPIO read map. |
| [READ_TO_CLEAR_RACE.md](bugs/READ_TO_CLEAR_RACE.md) | Defect of the clear-on-read status. |
| [TIMER_OVERFLOW_READBACK_LEVEL.md](bugs/TIMER_OVERFLOW_READBACK_LEVEL.md) | Defect of the timer overflow readback. |
| [JTAG_UART_RESPOSTA_PERDIDA.md](bugs/JTAG_UART_RESPOSTA_PERDIDA.md) | Defect of lost bytes in the JTAG UART. |
| [01-es-de-placa.md](contracts/01-es-de-placa.md) | K8 contract of the board I/O. |
| [02-console.md](contracts/02-console.md) | K9 contract of the console. |
| [02-barramento-e-memoria.md](https://github.com/insper-riscv/Core/blob/main/docs/en/contracts/02-barramento-e-memoria.md) | Bus protocol, in the Core repository. |

## 2. Peripherals

### 2.1. Time and interrupts

| Document | Subject |
| :--- | :--- |
| [timer.md](timer/timer.md) | Timer with prescaler, overflow interrupt and PWM output. |
| [trace.md](trace/trace.md) | RAM sink, funnel, pins and ATB bridge of the processor trace. |
| [clint.md](CLINT/clint.md) | RISC-V machine timer and software interrupt. |
| [plic.md](PLIC/plic.md) | Controller that prioritizes external interrupts and hands them to the core. |
| [debug.md](debug/debug.md) | Debug Module and JTAG, which connect the debugger to the hart. |

### 2.2. Input and output

| Document | Subject |
| :--- | :--- |
| [gpio.md](GPIO/gpio.md) | Configurable pins in groups, with edge or level interrupts. |
| [gpio_input.md](GPIO/gpio_input.md) | Input-only GPIO, for pins that cannot be outputs. |
| [seg_display.md](display/seg_display.md) | Seven-segment display, written by the core or by the computer over JTAG. |
| [lcd.md](LCD/lcd.md) | 16x2 character LCD (HD44780). |
| [ir_receiver.md](IR/ir_receiver.md) | Infrared remote control receiver for the NEC protocol. |
| [ps2_keyboard.md](PS2/ps2_keyboard.md) | PS/2 keyboard with a queue of scancodes. |
| [ps2_mouse.md](PS2/ps2_mouse.md) | PS/2 mouse with accumulated movement and buttons. |

### 2.3. Communication

| Document | Subject |
| :--- | :--- |
| [serial_uart.md](UART/serial_uart.md) | Serial port with queues and optional parity and flow control. |
| [jtag_uart.md](UART/jtag_uart.md) | Byte exchange with the computer over the programming cable (JTAG). |
| [console.md](UART/console.md) | Single text terminal, over JTAG or over the serial pins. |
| [spi.md](SPI/spi.md) | Generic SPI master with several chip select lines. |
| [i2c_master.md](I2C/i2c_master.md) | General-purpose I2C master. |
| [eth.md](ETH/eth.md) | 10 and 100 Mbit/s Ethernet over the MII interface. |
| [eth_rgmii.md](ETH/eth_rgmii.md) | 10, 100 and 1000 Mbit/s Ethernet over the RGMII interface. |
| [wifi.md](WIFI/wifi.md) | Bridge to the NINA Wi-Fi module. |
| [usb_bridge.md](USB/usb_bridge.md) | Parallel bridge to the USB chip of the board. |

### 2.4. Storage

| Document | Subject |
| :--- | :--- |
| [sd_spi.md](SD/sd_spi.md) | SD card in SPI mode. |
| [sd_native.md](SD/sd_native.md) | SD card in native mode, with one or four data lines. |
| [flash_controller.md](flash-controller/flash_controller.md) | Commands to erase, program and protect the FLASH chip. |

### 2.5. Video

| Document | Subject |
| :--- | :--- |
| [video.md](video/video.md) | VGA output with a framebuffer. |
| [hdmi_tx.md](HDMI/hdmi_tx.md) | HDMI output through the ADV7513 transmitter chip. |
| [tmds_tx.md](HDMI/tmds_tx.md) | Generator of the TMDS signals of an HDMI connector wired to the FPGA. |
| [hdmi_tmds_tx.md](HDMI/hdmi_tmds_tx.md) | Programmable HDMI output over `tmds_tx`, with no transmitter chip. |
| [tv.md](TV/tv.md) | Analog video capture through the ADV7180 decoder. |
| [mipi.md](MIPI/mipi.md) | MIPI CSI-2 camera receiver. |

### 2.6. Audio

| Document | Subject |
| :--- | :--- |
| [audio.md](audio/audio.md) | I2S audio input and output for the WM8731 codec. |
| [hdmi_audio.md](HDMI/hdmi_audio.md) | Audio playback over the HDMI of the ADV7513 chip. |

### 2.7. Sensors and A/D converters

| Document | Subject |
| :--- | :--- |
| [max10_adc.md](ADC/max10_adc.md) | Internal A/D converter of the MAX 10 FPGA. |
| [adc128s022.md](ADC/adc128s022.md) | Eight-channel ADC128S022 A/D converter. |
| [ltc2308.md](ADC/ltc2308.md) | Eight-channel LTC2308 A/D converter. |
| [adxl345.md](ADXL345/adxl345.md) | ADXL345 accelerometer connected over SPI. |
| [adxl345_i2c.md](ADXL345/adxl345_i2c.md) | ADXL345 accelerometer connected over I2C. |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../LICENSE).
