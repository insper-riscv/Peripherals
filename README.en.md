# Peripherals

🌐 [Português](README.md) · [English](README.en.md)

VHDL peripherals of the RISC-V RV32 SoC: the memory-mapped blocks the core talks to over the bus.
The core, the memories and the top levels live in other repositories of the [insper-riscv](https://github.com/insper-riscv) organization.

## 1. Peripherals

Each name links to the document of the peripheral. Those with C and Rust drivers are listed in [DRIVERS.en.md](DRIVERS.en.md).

### 1.1. Time and interrupts

| Peripheral | What it does |
| :--- | :--- |
| [`timer`](docs/en/timer/timer.md) | Timer with prescaler, overflow interrupt and PWM output. |
| [`trace`](docs/en/trace/trace.md) | RAM sink, funnel, pins and ATB bridge of the processor trace. |
| [`clint`](docs/en/CLINT/clint.md) | RISC-V machine timer and software interrupt. |
| [`plic`](docs/en/PLIC/plic.md) | Controller that prioritizes external interrupts and hands them to the core. |
| [`jtag_debug`](docs/en/debug/debug.md) | Debug Module and JTAG, which connect the debugger to the hart. |

### 1.2. Input and output

| Peripheral | What it does |
| :--- | :--- |
| [`gpio`](docs/en/GPIO/gpio.md) | Configurable pins in groups, with edge or level interrupts. |
| [`gpio_input`](docs/en/GPIO/gpio_input.md) | Input-only GPIO, for pins that cannot be outputs. |
| [`seg_display`](docs/en/display/seg_display.md) | Seven-segment display, written by the core or by the computer over JTAG. |
| [`lcd`](docs/en/LCD/lcd.md) | 16x2 character LCD (HD44780). |
| [`ir_receiver`](docs/en/IR/ir_receiver.md) | Infrared remote control receiver for the NEC protocol. |
| [`ps2_keyboard`](docs/en/PS2/ps2_keyboard.md) | PS/2 keyboard with a queue of scancodes. |
| [`ps2_mouse`](docs/en/PS2/ps2_mouse.md) | PS/2 mouse with accumulated movement and buttons. |

### 1.3. Communication

| Peripheral | What it does |
| :--- | :--- |
| [`uart`](docs/en/UART/serial_uart.md) | Serial port with queues and optional parity and flow control. |
| [`jtag_uart`](docs/en/UART/jtag_uart.md) | Byte exchange with the computer over the programming cable (JTAG). |
| [`console`](docs/en/UART/console.md) | Single text terminal, over JTAG or over the serial pins. |
| [`spi`](docs/en/SPI/spi.md) | Generic SPI master with several chip select lines. |
| [`i2c_master`](docs/en/I2C/i2c_master.md) | General-purpose I2C master. |
| [`eth`](docs/en/ETH/eth.md) | 10 and 100 Mbit/s Ethernet over the MII interface. |
| [`eth_rgmii`](docs/en/ETH/eth_rgmii.md) | 10, 100 and 1000 Mbit/s Ethernet over the RGMII interface. |
| [`wifi`](docs/en/WIFI/wifi.md) | Bridge to the NINA Wi-Fi module. |
| [`usb_bridge`](docs/en/USB/usb_bridge.md) | Parallel bridge to the USB chip of the board. |

### 1.4. Storage

| Peripheral | What it does |
| :--- | :--- |
| [`sd_spi`](docs/en/SD/sd_spi.md) | SD card in SPI mode. |
| [`sd_native`](docs/en/SD/sd_native.md) | SD card in native mode, with one or four data lines. |
| [`flash_controller`](docs/en/flash-controller/flash_controller.md) | Commands to erase, program and protect the FLASH chip. |

### 1.5. Video

| Peripheral | What it does |
| :--- | :--- |
| [`video`](docs/en/video/video.md) | VGA output with a framebuffer. |
| [`hdmi_tx`](docs/en/HDMI/hdmi_tx.md) | HDMI output through the ADV7513 transmitter chip. |
| [`tmds_tx`](docs/en/HDMI/tmds_tx.md) | Generator of the TMDS signals of an HDMI connector wired to the FPGA. |
| [`hdmi_tmds_tx`](docs/en/HDMI/hdmi_tmds_tx.md) | Programmable HDMI output over `tmds_tx`, with no transmitter chip. |
| [`tv`](docs/en/TV/tv.md) | Analog video capture through the ADV7180 decoder. |
| [`mipi`](docs/en/MIPI/mipi.md) | MIPI CSI-2 camera receiver. |

### 1.6. Audio

| Peripheral | What it does |
| :--- | :--- |
| [`audio`](docs/en/audio/audio.md) | I2S audio input and output for the WM8731 codec. |
| [`hdmi_audio`](docs/en/HDMI/hdmi_audio.md) | Audio playback over the HDMI of the ADV7513 chip. |

### 1.7. Sensors and A/D converters

| Peripheral | What it does |
| :--- | :--- |
| [`max10_adc`](docs/en/ADC/max10_adc.md) | Internal A/D converter of the MAX 10 FPGA. |
| [`adc128s022`](docs/en/ADC/adc128s022.md) | Eight-channel ADC128S022 A/D converter. |
| [`ltc2308`](docs/en/ADC/ltc2308.md) | Eight-channel LTC2308 A/D converter. |
| [`adxl345`](docs/en/ADXL345/adxl345.md) | ADXL345 accelerometer connected over SPI. |
| [`adxl345_i2c`](docs/en/ADXL345/adxl345_i2c.md) | ADXL345 accelerometer connected over I2C. |

## 2. Using and testing

To use it in a project, add the repository as a submodule and instantiate the entity, along with `Common-Components`.
To test, the CI image already has the tools. The commands check the syntax, test the GPIO and the file tree.

```bash
git clone --recurse-submodules https://github.com/insper-riscv/Peripherals.git
cd Peripherals
docker run --rm -v "$PWD:/workspace" -w /workspace ghcr.io/insper-riscv/ci-vhdl:latest \
  bash -c "git config --global --add safe.directory /workspace &&
           uv sync --locked && make check && make test TEST=GPIO && make paths"
```

`make test` without `TEST` runs every test, and `make formal` runs the formal proofs, which take over an hour.

## 3. Where to start

| I want to | Read |
| :--- | :--- |
| Find a document | [Documentation index](docs/en/README.md) |
| Program a peripheral in C or Rust | [Drivers](DRIVERS.en.md) |
| Understand the folders and ports | [Structure and interface](docs/en/repository/structure.md) |
| See what the formal proofs guarantee | [Formal verification](docs/en/formal/formal.md) |
| Contribute | [CONTRIBUTING.en.md](CONTRIBUTING.en.md) |

## 4. License

The authors are in [AUTHORS.en.md](AUTHORS.en.md) and the citation data in [CITATION.cff](CITATION.cff).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
