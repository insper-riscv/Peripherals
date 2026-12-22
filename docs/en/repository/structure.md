# Structure, interface and tests

🌐 [Português](../../pt-br/repository/structure.md) · [English](../../en/repository/structure.md)

## 1. Peripheral folders

### 1.1. Base

| Folder | Contents |
| :--- | :--- |
| `src/common/` | Common-Components submodule, edited only at its source. |

### 1.2. Time, interrupts, input and output

| Folder | Contents |
| :--- | :--- |
| `src/timer/soc/` | Counter with `TOP`, prescaler, duty-cycle comparator, overflow status and interrupt. |
| `src/CLINT/soc/` | 64-bit `mtime` with registered carry, `mtimecmp`, `msip` and the two interrupt outputs. |
| `src/PLIC/soc/` | Level gateways, priority arbiter with id tie-break, `riscv-plic-1.0.0` registers and `MEIP` output. |
| `src/GPIO/soc/` | Adaptive groups with direction, output (load, set, clear, toggle), synchronized pins and per-pin interrupts. |
| `src/GPIO/asic/` | GPIO pins of the ASIC target, over the I/O cell bank as a black box, with a model in `sim/`. |
| `src/display/` | Value register, hexadecimal to segments converter (`soc/`) and Virtual JTAG shell (`cyclone-v/`). |
| `src/LCD/soc/` | Registers and write queue (`lcd_regs`), parallel bus (`lcd_phy`), optional initialization (`lcd_init`) and `lcd` top. |
| `src/IR/soc/` | Pulse filter and meter, NEC decoder, frame queue and registers (`ir_receiver`). |
| `src/PS2/host/` | One physical channel (`ps2_host`): synchronizer, glitch filter, 11-bit frames with parity and command sending. |
| `src/PS2/keyboard/` | Scancode queue, status with overflow and error, command sending and level interrupt. |
| `src/PS2/mouse/` | Protocol decoder, saturating accumulators, registers (`ps2_mouse`) and `ps2_mouse_top` with `ps2_host`. |

### 1.3. Communication and storage

| Folder | Contents |
| :--- | :--- |
| `src/UART/serial/` | RX and TX queues, registers and interrupt, with the OpenCores `uart2bus` physical layer brought into the repository. |
| `src/UART/jtag/` | Bytes between the core and the computer over Virtual JTAG (`jtag_uart`); the board shell is in `cyclone-v/`. |
| `src/UART/console/` | Selects `jtag` or `pins` by a generic and applies the pin polarity (`console`). |
| `src/SPI/master/` | Master (`spi_master`) and top with queues, chip select lines and interrupt (`spi`). |
| `src/I2C/soc/` | Line state machine (`i2c_core`) and registers with interrupt (`i2c_master`), pins as drive-low and input. |
| `src/ETH/mac/`, `src/ETH/mdio/` | MII MAC (`eth`): transmitter, receiver, asynchronous FIFO, frame memory, CRC-32 and MDIO master. |
| `src/ETH/rgmii/` | The same MAC over RGMII (`eth_rgmii`, `eth_rgmii_mac`), with DDR registers in `altera/` and `sim/`. |
| `src/WIFI/nina/` | Control registers (reset, boot, ACK) and top with the SPI master and UART of the repository (`wifi`). |
| `src/USB/soc/` | Parallel bus master with configurable timing, registers, `usb_bridge` top and C23 driver in `driver/c/`. |
| `src/SD/spi/` | SPI master fixed in mode 0 and 8 bits (`sd_spi_phy`) and top with queues, chip select and interrupt (`sd_spi`). |
| `src/SD/native/` | Clock (`sd_clock_gen`), command (`sd_cmd`), data (`sd_data`), CRC7, CRC16, block buffer and `sd_native` top. |
| `src/flash-controller/soc/` | Erase, program and protect commands carried to the FLASH chip of the Memory repository. |

### 1.4. Video, audio, sensors and converters

| Folder | Contents |
| :--- | :--- |
| `src/video/soc/` | Timing by generics, dual-port framebuffer, indexed or direct pixel, VGA backend and registers (`video`). |
| `src/HDMI/soc/` | Output for the ADV7513 (`hdmi_tx`) and the `hdmi_tmds_tx` wrapper, over the timing and memory of the video. |
| `src/HDMI/adv7513/` | I2C writer and table-driven initialization sequencer of the chip. |
| `src/HDMI/tmds/` | Encoder, serializer, DDR register (`altera/` on the board, `sim/` in simulation) and `tmds_tx` top. |
| `src/TV/soc/` | BT.656 receiver, one-frame capture with decimation, conversion to RGB565 or luma and registers (`tv`). |
| `src/MIPI/soc/`, `src/MIPI/ddr/` | D-PHY lane, packets with ECC and CRC-16, crop capture, registers (`mipi`) and input DDR. |
| `src/audio/soc/` | Fractional master clock, bit and channel clocks, serializer, deserializer, test tone and queues (`audio`). |
| `src/ADC/soc/` | Scan sequencer over the Avalon-ST interface (`max10_adc_sequencer`) and per-channel registers (`max10_adc`). |
| `src/ADC/max10/` | Board only: `altera_modular_adc` IP, 10 MHz PLL, `max10_adc_shell` top and script in `ip/`. |
| `src/ADC/sweep/`, `adc128s022/`, `ltc2308/` | Common sweep (`adc_sweep`) and the controllers of the eight-channel converters. |
| `src/ADXL345/` | Accelerometer controllers over SPI (`adxl345`) and over I2C (`adxl345_i2c`). |

## 2. Tests, proofs and documents

| Folder | Contents |
| :--- | :--- |
| `tests/python/` | Per-entity cocotb tests, the `tests.json` catalog and the program that runs them. |
| `tests/vhdl/` | VHDL benches that expose pins and lines to cocotb (table below). |
| `tests/c/` | Host tests of the C drivers, USB bridge model and the C and Rust checks of the CI. |
| `tests/quartus/` | Script that generates the ADC IP and synthesizes `max10_adc_shell` in Quartus Prime Lite. |
| `formal/` | SystemVerilog properties, `run.py` with the `flow/` and `suite/` packages and the engine aggregator. |
| `docs/pt-br/`, `docs/en/` | One document per peripheral, plus the contracts, the formal proofs and the defects. |

| Bench in `tests/vhdl/` | What it exposes |
| :--- | :--- |
| `gpio_tb` | Lets cocotb drive the `inout` pins of the GPIO. |
| `gpio_input_low_tb` | Input GPIO with active-low pins. |
| `gpio_cell_tb`, `gpio_expansion_sequence_tb` | GPIO cell and expansion sequence. |
| `seg_display_tb`, `seg_display_zero_tb` | Seven-segment display. |
| `ps2_host_tb` | Two `ps2_host` channels. |
| `ps2_keyboard_tb` | Keyboard with its lines accessible to cocotb. |
| `ps2_mouse_top_tb` | Mouse connected to `ps2_host`. |
| `ps2_cable_tb` | Keyboard and mouse active at the same time. |
| `i2c_master_tb` | I2C master. |
| `adxl345_i2c_tb` | I2C bus and interrupt pins accessible to cocotb. |
| `max10_adc_tb`, `max10_adc_core_model` | MAX 10 ADC and the behavioral model of its core. |
| `console_equiv` | Miter the formal proof uses to compare the console with the chosen block. |

## 3. Bus interface

The peripherals follow the [bus contract of the Core](https://github.com/insper-riscv/Core/blob/main/docs/en/contracts/02-barramento-e-memoria.md). The register map of each one is in its document and in the entity code.

| Port | Function |
| :--- | :--- |
| `i_clk`, `i_rst` | Clock and reset. |
| `i_data_in`, `o_data_out` | Write and read data. |
| `i_address` | Word offset inside the peripheral. |
| `i_write` | Write pulse. |
| `i_read` | Read pulse, only in the peripherals that need it. |
| `o_irq` | Interrupt, only in the peripherals that raise one. |

| Exception | Ports |
| :--- | :--- |
| `clint` | `o_irq_timer`, `o_irq_software` |
| `plic` | `o_meip` instead of `o_irq` |
| `seg_display` | Read data on `o_rdata` |
| `console`, `jtag_uart` | `i_addr`, `i_wdata`, `i_we`, `i_re`, `o_rdata` |

The GPIO, the `timer` and the PS/2 mouse also have an `*_operation_decoder` entity, which turns address and pulses into enables.

## 4. Commands

The `ghcr.io/insper-riscv/ci-vhdl:latest` image, from the [Infra](https://github.com/insper-riscv/Infra) repository, has GHDL, Yosys, SymbiYosys, the Yices and Bitwuzla solvers, `uv`, Python 3.14 and cocotb.

```bash
uv sync --locked
make check    # VHDL syntax of every source, in dependency order, and of the board shells (Intel megafunctions replaced by minimal declarations)
make test     # per-entity cocotb tests (make test TEST=GPIO for one target)
make paths    # paths of paths.yaml and repository tree
make formal   # formal proofs, with the engine of FORMAL_ENGINE (default bitwuzla)
```

See also the [formal proofs](../formal/formal.md) and the [drivers](../../../DRIVERS.en.md).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
