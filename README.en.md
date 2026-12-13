# Peripherals

🌐 [Português](README.md) · [English](README.en.md)

Memory-mapped peripherals of the RISC-V RV32 SoC: the blocks the core talks to over the bus, outside the core and the memories. The core, the memories, the top levels that wire them together, and the test programs live in other repositories of the [insper-riscv](https://github.com/insper-riscv) organization.

## 1. Documentation

- [AUTHORS.en.md](AUTHORS.en.md): authors of the repository, with name and GitHub account.
- [CONTRIBUTING.en.md](CONTRIBUTING.en.md): mandatory contribution rules, VHDL-2008 standard, naming, headers, Python standards, and verification before opening a Pull Request.
- [CITATION.cff](CITATION.cff): software citation metadata.
- [docs/en/bugs/](docs/en/bugs/README.md): bugs found in the first simulation of the peripherals, with their fixes.
- [docs/en/formal/formal.md](docs/en/formal/formal.md): formal proofs of the peripherals, solver engines, and the aggregator rule that decides the `formal` CI check.
- [docs/en/PLIC/plic.md](docs/en/PLIC/plic.md): the PLIC (`riscv-plic-1.0.0` for one hart and one context, with priorities, threshold, enable, claim and complete, level gateways and the `MEIP` output).
- [docs/en/TIMER/timer.md](docs/en/TIMER/timer.md): the timer and PWM (`timer`, with a prescaler, a counter with `TOP`, an overflow status, an interrupt, the PWM comparator, registers and drivers).
- [docs/en/CLINT/clint.md](docs/en/CLINT/clint.md): the CLINT (64-bit `mtime`, `mtimecmp` and `msip` in the SiFive layout, the `MTIP` and `MSIP` outputs, and the safe `mtimecmp` write).
- [docs/en/UART/serial_uart.md](docs/en/UART/serial_uart.md): the serial UART, its queues, registers, frame format (parity and stop bits), hardware flow control, errors, timing parameters, and the connection to the expansion headers.
- [docs/en/UART/jtag_uart.md](docs/en/UART/jtag_uart.md): the UART over JTAG (the core registers, the host side and the limits), with the defect that shaped it in [docs/en/bugs/](docs/en/bugs/JTAG_UART_RESPOSTA_PERDIDA.md).
- [docs/en/UART/console.md](docs/en/UART/console.md): the console, the single text interface of the SoC, with the `jtag` backend (over `jtag_uart`) or the `pinos` backend (over the serial UART) chosen by a generic.
- [docs/en/display/seg_display.md](docs/en/display/seg_display.md): the seven-segment display (`seg_display`, with the 4-bit-per-digit register, the hexadecimal to segments converter and the host access over the JTAG chain).
- [docs/en/PS2/ps2_host.md](docs/en/PS2/ps2_host.md): the PS/2 physical layer (`ps2_host`, with channels 0 and 1 of the Y cable, glitch filter, 11-bit frame and command sending).
- [docs/en/PS2/ps2_keyboard.md](docs/en/PS2/ps2_keyboard.md): the PS/2 keyboard (`ps2_keyboard`, with a set 2 scancode queue, `DATA`, `STATUS`, `COMMAND` and `CONTROL` registers, commands and interrupt).
- [docs/en/PS2/ps2_mouse.md](docs/en/PS2/ps2_mouse.md): the PS/2 mouse (initialization, 3-byte packets, saturating displacement accumulators, buttons, interrupt, channel 1 and the Y cable).
- [docs/en/video/video.md](docs/en/video/video.md): the generic VGA video peripheral (mode, polarity and channel width set by generics, default 640x480 at 60 Hz with 4 bits per channel; dual-clock dual-port framebuffer, pixel magnification, indexed format with a palette or direct format, frame counter and register map).
- [docs/en/ADC/max10_adc.md](docs/en/ADC/max10_adc.md): the MAX 10 internal ADC (channel scan by mask over the Avalon-ST interface of the `altera_modular_adc` core, per-channel register and flags, period, interrupt, IP generation in Quartus, DE10-Lite channels A0 to A5 and a C example).
- [docs/en/SD/sd_spi.md](docs/en/SD/sd_spi.md): the SD card controller in SPI mode (SPI master with configurable divider, transmit and receive queues, chip select, interrupts, board pins, initialization sequence and a C example of reading a sector).
- [docs/en/IR/ir_receiver.md](docs/en/IR/ir_receiver.md): the DE2-115 infrared receiver (NEC decoder with repeat and extended address, frame FIFO, raw pulse and space measure, errors and interrupt).
- [docs/en/LCD/lcd.md](docs/en/LCD/lcd.md): the DE2-115 16x2 LCD (HD44780) controller (write queue, parallel bus timing, wait for the busy flag or a delay, optional hardware initialization and registers).
- [docs/en/I2C/i2c_master.md](docs/en/I2C/i2c_master.md): the general-purpose I2C master (start, repeated start and stop, bytes with ACK and NACK, clock stretching, arbitration, 100 kHz and 400 kHz divider, interrupt, register map and a C example for 2 to 64 Kbit EEPROMs).
- [docs/en/audio/audio.md](docs/en/audio/audio.md): the I2S audio interface for the WM8731 codec (`audio`, with a fractional master clock, bit and channel clocks, 16, 24 and 32-bit serializer and deserializer, queues, hardware test tone and interrupt).
- [docs/en/ETH/eth.md](docs/en/ETH/eth.md): the 10/100 Mbit/s Ethernet MAC over MII with an MDIO master (sending with preamble, padding and FCS, receiving with a filter and a Gray-code asynchronous FIFO, frame buffers, counters, interrupts and the pins of the DE2-115 ports).
- [docs/en/HDMI/hdmi_tx.md](docs/en/HDMI/hdmi_tx.md): the HDMI video output for the ADV7513 transmitter (`hdmi_tx`, a wrapper over the blocks of the generic video, 8-bit indexed framebuffer with a 24-bit palette or RGB565, CEA-861 modes by generics, I2C writer and chip initialization sequencer, registers, interrupts and the resolutions that fit the M10K blocks of the DE10-Nano).
- [docs/en/HDMI/hdmi_audio.md](docs/en/HDMI/hdmi_audio.md): the HDMI audio output over the I2S bus of the ADV7513 (`hdmi_audio`, a master, playback-only wrapper over the audio peripheral, MCLK at 128 or 256 times the rate, rates of 32, 44.1 and 48 kHz, 16 or 24-bit word, audio table of the `hdmi_tx` sequencer).
- [docs/en/TV/tv.md](docs/en/TV/tv.md): video capture from the DE2-115 ADV7180 TV decoder (BT.656 receiver, conversion to RGB565 or luma, decimation, two-clock frame memory, registers and end-of-frame interrupt).
- [docs/en/MIPI/mipi.md](docs/en/MIPI/mipi.md): the MIPI CSI-2 camera receiver of the MKR Vidor 4000 (high-speed D-PHY lanes, packets with ECC and CRC-16, capture of a frame crop into a two-clock memory, registers, interrupt and limits).
- [docs/en/WIFI/wifi.md](docs/en/WIFI/wifi.md): the NINA Wi-Fi module bridge of the MKR Vidor 4000 (reset, boot and ACK control, SPI master and UART of the module in a single register window).
- [docs/en/ETH/eth_rgmii.md](docs/en/ETH/eth_rgmii.md): the same MAC at 10, 100 and 1000 Mbit/s over RGMII (RGMII layer, DDR registers, `SPEED` register, clock delay, synthesis result and constraint plan).
- [docs/en/SD/sd_cartao.md](docs/en/SD/sd_cartao.md): the SD card in the SoC in two forms, raw (`sdcard_direct_mapped`) and FAT32 with FatFs (`sdcard_FatFs`), with the register map, the registered bus, card preparation, the read sequence and enabling it in the DOOM platform.
- [docs/en/SD/sd_native.md](docs/en/SD/sd_native.md): the SD card controller in native mode (command with CRC7, checked short and long responses, 512-byte blocks on one or four lines with one CRC16 per line, block buffer, busy detection on DAT0, SD_CLK divider, interrupts, board pins, initialization sequence and C example).
- [docs/en/SPI/spi.md](docs/en/SPI/spi.md): the generic SPI master (four modes, 1 to 32-bit words, bit order, divider, several chip select lines, queues, interrupt and a listen word for three-wire slaves).
- [docs/en/ADC/adc128s022.md](docs/en/ADC/adc128s022.md) and [docs/en/ADC/ltc2308.md](docs/en/ADC/ltc2308.md): the controllers of the eight-channel A/D converters of the DE0-Nano (ADC128S022) and of the DE10-Nano and DE0-Nano-SoC (LTC2308), with automatic sweep and a 12-bit register per channel.
- [docs/en/ADXL345/adxl345.md](docs/en/ADXL345/adxl345.md): the ADXL345 accelerometer controller over SPI (DE0-Nano and DE10-Lite), with configuration, reading of the X, Y and Z axes and an interrupt.
- [docs/en/ADXL345/adxl345_i2c.md](docs/en/ADXL345/adxl345_i2c.md): the ADXL345 accelerometer controller over I2C (DE0-Nano and DE10-Lite), with the SDO address select, the INT1 and INT2 pins and NACK recovery.
- [docs/en/HDMI/tmds_tx.md](docs/en/HDMI/tmds_tx.md): the TMDS transmitter for an HDMI connector wired straight to the FPGA (`tmds_tx`, with an 8-to-10-bit encoder, serializer at two bits per cycle of a clock five times faster and output DDR register).
- [docs/en/HDMI/hdmi_tmds_tx.md](docs/en/HDMI/hdmi_tmds_tx.md): the processor HDMI output for a connector wired straight to the FPGA (`hdmi_tmds_tx`, with the registers, palette and framebuffer of `hdmi_tx` over `tmds_tx`, hot plug pin and interrupt).
- [docs/en/GPIO/gpio_input.md](docs/en/GPIO/gpio_input.md): the input-only GPIO for pins that Quartus refuses as outputs (`gpio_input`, with the GPIO registers and an optional interrupt).
- [docs/en/flash-controller/flash_controller.md](docs/en/flash-controller/flash_controller.md): the FLASH controller (command, address, status and page buffer registers).
- [docs/en/USB/usb_bridge.md](docs/en/USB/usb_bridge.md): the 16-bit parallel bridge to the board USB chip (four access ports, timing per register, interrupts, chip reset and chip identifier read).
- [docs/en/USB/usb_driver.md](docs/en/USB/usb_driver.md): the C driver for the USB bridge and the CY7C67200 HPI (ports, chip memory, mailbox, code loading, confidence levels and verification).
- [contracts/01-es-de-placa.md](docs/en/contracts/01-es-de-placa.md) and [contracts/02-console.md](docs/en/contracts/02-console.md): contracts K8 (I/O vectors by role, normalized polarity, zero width) and K9 (`jtag` or `pinos` console).
- [contracts/02-barramento-e-memoria.md](https://github.com/insper-riscv/Core/blob/main/docs/en/contracts/02-barramento-e-memoria.md): bus protocol adopted by the peripherals.

## 2. Repository Structure

| Path | Contents |
| :--- | :--- |
| `src/common/` | Common-Components submodule, edited only at its source |
| `src/GPIO/soc/` | General-purpose I/O: adaptive blocks of groups (partition, fixed direction and polarity per pin from generics) with direction, output (load, set, clear, toggle), synchronized pin read, and per-pin rising-edge, falling-edge or level interrupts |
| `src/GPIO/asic/` | The GPIO pins of the ASIC target, over the bank of I/O cells of the library as a black box, with the simulation model in `sim/` |
| `src/TIMER/soc/` | Timer and PWM: a counter with `TOP`, a prescaler, a duty-cycle comparator, an overflow status, and an interrupt |
| `src/CLINT/soc/` | CLINT: 64-bit `mtime` with a registered carry, `mtimecmp`, `msip` and the timer and software interrupt outputs |
| `src/UART/serial/` | Memory-mapped UART (8N1 by default, with optional parity and second stop bit): parameterized RX and TX queues, separate registers, levels, status and error flags, optional RTS and CTS flow control, and an optional RX interrupt; the physical layer is the OpenCores `uart2bus`, vendored in the repository |
| `src/UART/jtag/` | UART over JTAG: the core writes and reads bytes through registers and a host does the same through the Virtual JTAG (`jtag_uart`); `cyclone-v/` holds the Virtual JTAG shell, board only |
| `src/UART/console/` | SoC console: a single text interface that chooses, by generic, between the UART over JTAG (`jtag`) and the serial UART on the pins (`pinos`), and applies the pin polarity (`console`) |
| `src/PLIC/soc/` | PLIC: level gateways, priority arbiter with tie-break by id, registers in the `riscv-plic-1.0.0` layout and the `MEIP` output (`plic`) |
| `src/PS2/host/` | PS/2 physical layer of one channel (`ps2_host`): synchronizer, glitch filter, reception of 11-bit frames with odd parity and command sending with the clock inhibited; one instance per channel (keyboard on channel 0, mouse on channel 1) |
| `src/PS2/keyboard/` | Memory-mapped PS/2 keyboard (`ps2_keyboard`): scancode byte queue, status with overflow and error, command sending and a level interrupt |
| `src/PS2/mouse/` | PS/2 mouse: protocol decoder, saturating accumulator per axis and registers (`ps2_mouse`), and the `ps2_mouse_top` that wires it to the `ps2_host` |
| `src/video/soc/` | Generic VGA video: timing generator set by generics, dual-port framebuffer memory, indexed or direct pixel path, VGA backend with the channel width as a generic and registers with the retrace status and the frame counter (`video`) |
| `src/ADC/soc/` | MAX 10 internal ADC: scan sequencer with the Avalon-ST command and response interface of the core (`max10_adc_sequencer`) and per-channel registers with period and interrupt (`max10_adc`) |
| `src/ADC/max10/` | Board only: instance of the generated `altera_modular_adc` IP, 10 MHz PLL and the `max10_adc_shell` top; `ip/` holds the script that generates the IP in Quartus |
| `src/I2C/soc/` | I2C master: line state machine with start, stop, byte, ACK, clock stretching and arbitration (`i2c_core`) and registers with interrupt (`i2c_master`), with the pins as a drive-low and input pair |
| `src/audio/soc/` | I2S audio: fractional master clock generator, master-mode bit and channel clocks, serializer, deserializer, test tone and registers with queues (`audio`) |
| `src/ETH/` | MII Ethernet MAC (`eth`: registers, transmitter, receiver, asynchronous FIFO, frame storage, dual-port memory, CRC-32 and clock crossings) and the MDIO master in `mdio/` |
| `src/ETH/rgmii/` | The same MAC at 10, 100 and 1000 Mbit/s over RGMII (`eth_rgmii`, `eth_rgmii_mac`), with the input and output DDR registers in `altera/` (board) and `sim/` (simulation) |
| `src/HDMI/tmds/` | TMDS transmitter straight to the HDMI connector: encoder, serializer, output DDR register (`altera/` on the board and `sim/` in simulation) and the `tmds_tx` top level |
| `src/HDMI/soc/`, `src/HDMI/adv7513/` | HDMI output for the ADV7513 and, with the `hdmi_tmds_tx` wrapper, for a connector wired straight to the FPGA: 24-bit pixel path, output register, HDMI registers and the `hdmi_tx` top level (reusing the timing, memory and registers of the video), write-only I2C writer and table-driven initialization sequencer |
| `src/TV/soc/` | TV capture: 8-bit BT.656 receiver, single-frame capture control with decimation, YCbCr to RGB565 or luma conversion and registers with an end-of-frame interrupt (`tv`) |
| `src/MIPI/soc/`, `src/MIPI/ddr/` | MIPI CSI-2 camera receiver: D-PHY lane, packet layer with ECC and CRC-16, capture control of a frame crop and registers with an interrupt (`mipi`), plus the DDR input register in `ddr/sim/` and `ddr/altera/` |
| `src/WIFI/nina/` | NINA Wi-Fi module bridge: control registers (reset, boot, ACK) and the top that gathers the SPI master and the UART of the repository (`wifi`) |
| `src/SD/native/` | SD card in native mode: SD_CLK generator (`sd_clock_gen`), command controller (`sd_cmd`), data controller (`sd_data`), serial CRC7 and CRC16 (`sd_crc7`, `sd_crc16`), block buffer (`sd_block_buffer`) and the memory-mapped top (`sd_native`) |
| `src/SPI/master/` | Generic SPI master (`spi_master`) and the memory-mapped top with queues, several chip select lines and an interrupt (`spi`) |
| `src/ADC/` | Eight-channel A/D converters: the common sweep (`sweep/`, `adc_sweep`) and the controllers of the ADC128S022 (`adc128s022/`) and of the LTC2308 (`ltc2308/`) |
| `src/ADXL345/` | ADXL345 accelerometer controllers over SPI (`adxl345`) and over I2C (`adxl345_i2c`) |
| `src/SD/spi/` | SD card in SPI mode: the generic SPI master fixed at mode 0 and 8 bits (`sd_spi_phy`) and the memory-mapped top with queues, chip select and interrupt (`sd_spi`) |
| `src/flash-controller/soc/` | FLASH controller: command, address, status and page buffer registers that carry the erase, program and protect commands to the FLASH chip of the Memory repository |
| `src/USB/soc/` | USB bridge: master of the chip parallel bus (configurable setup, pulse, hold and recovery), registers and the `usb_bridge` top with synchronizers; `driver/c/` holds the C23 driver for the bridge and the HPI |
| `src/display/` | Seven-segment display: the value register, the hexadecimal-to-segments converter (`soc/`) and the board's Virtual JTAG shell (`cyclone-v/`) |
| `tests/python/` | Per-entity cocotb tests and the catalog (`tests.json`) that drives them, in `unittests/{ADC,ADXL345,CLINT,ETH,GPIO,HDMI,I2C,IR,LCD,MIPI,PLIC,PS2,SD,SPI,TIMER,TV,UART,USB,WIFI,audio,display,flash_controller,video}` |
| `src/IR/soc/` | Infrared receiver: pulse filter and meter, NEC decoder, frame FIFO and registers (`ir_receiver`) |
| `src/LCD/soc/` | 16x2 LCD (HD44780) controller: registers and write queue (`lcd_regs`), parallel bus physical layer (`lcd_phy`), optional initialization (`lcd_init`) and the `lcd` top |
| `tests/vhdl/` | `adxl345_i2c_tb`, with the I2C bus and the interrupt pins reachable by cocotb, `gpio_input_low_tb`, with active-low pins, `max10_adc_tb` and the behavioral model of the ADC core (`max10_adc_core_model`), `gpio_tb`, a wrapper that lets cocotb drive the `inout` pins of the GPIO, `ps2_host_tb`, with two `ps2_host` channels, `ps2_keyboard_tb`, with the keyboard and its lines reachable by cocotb, `ps2_cable_tb`, with the keyboard and the mouse active at the same time, `ps2_mouse_top_tb`, with the mouse wired to the `ps2_host`, `i2c_master_tb`, with the I2C master, `gpio_cell_tb` and `gpio_expansion_sequence_tb`, with the GPIO cell and the expansion sequence, `seg_display_tb` and `seg_display_zero_tb`, with the seven-segment display, and `console_equiv`, the miter that the formal proof uses to compare the console with the block it chooses |
| `formal/` | SystemVerilog properties of `max10_adc_sequencer`, `gpio_cell`, `gpio`, `adc_frame`, `seg_display`, `console`, `timer`, `clock_prescaler`, `counter_overflow`, `alu_ge_unsigned`, `clint`, `plic`, `plic_gateway`, `plic_arbiter`, `flash_controller`, `uart_fifo`, `uart`, `uart_flow`, `sd_spi`, `sd_crc7`, `sd_crc16`, `sd_cmd`, `spi_master`, `adc_sweep`, `adc128s022`, `ltc2308`, `adxl345`, `ir_fifo`, `ir_regs`, `lcd_phy`, `lcd_regs`, `usb_bridge`, `i2c_core`, `i2c_master`, `audio_xck_gen`, `audio_frame_clocks`, `audio`, `eth_crc32`, `eth_async_fifo`, `eth_regs`, `eth_speed`, `hdmi_timing`, `hdmi_regs`, `hdmi_init_seq`, and `hdmi_i2c_writer`, `tmds_encoder`, `tv_regs`, and `tv_capture`, the `run.py` (with the `flow/` and `suite/` packages), and the engine aggregator |
| `docs/pt-br/`, `docs/en/` | ADC documents (`ADC/`), GPIO documents (`GPIO/`), CLINT documents (`CLINT/`), TIMER documents (`TIMER/`), PLIC documents (`PLIC/`), PS/2 documents (`PS2/`), UART and console documents (`UART/`), the seven-segment display (`display/`), the contracts (`contracts/`), the FLASH controller (`flash-controller/`), the video (`video/`), the SD card (`SD/`), the SPI master (`SPI/`), the accelerometer (`ADXL345/`), the infrared receiver (`IR/`), the LCD (`LCD/`), the USB bridge (`USB/`), the I2C master (`I2C/`), the audio (`audio/`), the Ethernet MAC (`ETH/`), the HDMI output (`HDMI/`, video and audio), the TV capture (`TV/`), MIPI camera receiver (`MIPI/`), Wi-Fi bridge (`WIFI/`), formal proofs (`formal/`), and the defects found in the peripherals (`bugs/`) |
| `tests/c/` | C tests of the drivers on the host, the USB bridge model and the scripts of the C and Rust checks of the CI |
| `tests/quartus/` | Script that generates the ADC IP and synthesizes `max10_adc_shell` in Quartus Prime Lite |

## 3. Interface

The peripherals follow the bus of the Core contract, with the ports `i_clk`, `i_rst`, `i_data_in`, `i_address` (word offset inside the peripheral), `i_write`, and `o_data_out`. The `i_read` port exists only in the peripherals that need it, and the interrupt output exists only in the ones that interrupt. It is named `o_irq`, except in the CLINT (`o_irq_timer` and `o_irq_software`) and in the PLIC (`o_meip`). The `seg_display` returns the read data on `o_rdata`, and the `jtag_uart`, instantiated by the console, uses `i_addr`, `i_wdata`, `i_we`, `i_re`, and `o_rdata`. The register maps are in the documents of `docs/en/` and in the code of each entity. The GPIO, the TIMER, and the PS/2 mouse also have an `*_operation_decoder` entity, tested in `tests/python/unittests/`.

### 3.1. GPIO Registers

Each group of the block has its own 16-word (64-byte) file, and group $g$ starts at word $16g$; the detail is in `docs/en/GPIO/gpio.md`. The addresses below are those of one group.

| Address | Register |
| :--- | :--- |
| 0 | Direction (1 = output) |
| 1, 2, 3, 4 | Output: load, set, clear, and toggle (a read returns the output register) |
| 5, 6, 7 | Interrupt mask, rising-edge mask, and falling-edge mask |
| 8 | Interrupt status (a read returns the value and clears it) |
| 9 | Pins, after a two-stage synchronizer |
| 10 | Per-pin interrupt level mode |

### 3.2. TIMER Registers

| Address | Register |
| :--- | :--- |
| 0 | Configuration: bit 0 starts, bit 1 saturates at `TOP` (otherwise wraps), bit 2 enables PWM, bit 3 enables the interrupt |
| 1 | Counter (a write loads it) |
| 2 | Counter reset (a write clears it) |
| 3, 4 | `TOP` (resets to all ones) and duty cycle |
| 5 | Overflow status (a read returns the value and clears it) |
| 6 | PWM comparator: 1 while the counter is below the duty cycle, with the PWM enabled or not |
| 7 | Prescaler (the counter advances every `prescaler + 1` cycles) |

### 3.3. CLINT Registers

The address is 14 word bits. The layout is that of the SiFive CLINT, detailed in [docs/en/CLINT/clint.md](docs/en/CLINT/clint.md).

| Offset | Register |
| :--- | :--- |
| `0x0000` | `msip` (bit 0) |
| `0x4000`, `0x4004` | `mtimecmp` low and high (resets to all ones) |
| `0xBFF8`, `0xBFFC` | `mtime` low and high |

### 3.4. UART Registers

The UART does not require bus backpressure: software polls `TX_READY` and `RX_VALID`, and every memory-mapped access completes in one cycle. The initial configuration is 115200 baud, 8N1 at a 50 MHz clock, with 16-byte queues in each direction. Their depths are independent parameters.

| Address | Register |
| :--- | :--- |
| 0 | `TX_DATA` (write-only): queues the low byte; a read returns zero |
| 1 | `RX_DATA` (read-only): returns and removes the oldest received byte; a write has no effect |
| 2 | `STATUS`: bits 0 `RX_VALID`, 1 `TX_READY`, 2 `RX_OVERRUN`, 3 `TX_DROPPED`, 4 `RX_FULL`, 5 `TX_EMPTY`, 6 `TX_IDLE`, 7 `FRAME_ERROR`, 15:8 `RX_LEVEL`, 23:16 `TX_LEVEL`, 24 `PARITY_ERROR`, 25 `CTS_ACTIVE`, and 26 `RTS_ACTIVE`; writing 1 to bits 2, 3, 7 and 24 clears them |
| 3 | `CONTROL`: bits 0 `RX_IRQ_ENABLE`, 1 `TX_EMPTY_IRQ_ENABLE`, 2 `ERROR_IRQ_ENABLE`, 3 `PARITY_ENABLE`, 4 `PARITY_ODD`, 5 `STOP_BITS_2`, 6 `LINE_ERROR_IRQ_ENABLE`, 7 `FLOW_ENABLE`, and 15:8 `RTS_THRESHOLD` |

Bits 25 and 26 of `STATUS` and bits 7 and 15:8 of `CONTROL` only apply with the `has_flow_control` generic. The meaning of each bit is in [docs/en/UART/serial_uart.md](docs/en/UART/serial_uart.md).

## 4. Verification and Execution

### 4.1. Local execution

```bash
git clone --recurse-submodules https://github.com/insper-riscv/Peripherals.git
cd Peripherals
uv sync

make check   # VHDL syntax check of every source in dependency order (GHDL)
make test    # Per-entity cocotb tests (make test TEST=GPIO for one target)
make paths   # Paths of paths.yaml and the repository tree (riscv-tools check-tree)
make formal  # Formal proofs (SymbiYosys) with the engine of FORMAL_ENGINE (bitwuzla by default)
```

### 4.2. Execution via Docker

The `ghcr.io/insper-riscv/ci-vhdl:latest` image published by [insper-riscv/Infra](https://github.com/insper-riscv/Infra) includes GHDL (LLVM backend), Yosys, SymbiYosys, the Yices and Bitwuzla solvers, `uv`, Python 3.14, and cocotb pre-installed:

```bash
docker run --rm -v "$PWD:/workspace" -w /workspace ghcr.io/insper-riscv/ci-vhdl:latest \
  bash -c "uv sync && make check && make test && make paths && make formal"
```

## 5. Drivers

The 25 peripherals with a `driver/` folder include C23 drivers and the `driver.yaml` descriptor for automatic integration by SDK 0.10.0; the full list and the selection by the platform are in [DRIVERS.en.md](DRIVERS.en.md). Every handle is created by `Rv32XxxNew` functions (for example `Rv32GpioNew` and `Rv32TimerNew`), without dynamic allocation. The APIs accept pin, digit or source numbers, and addresses and masks stay in the implementation. Driver usage and conventions are in [docs/en/GPIO/gpio.md](docs/en/GPIO/gpio.md).

Each C descriptor also supplies an example template. The SDK generates one standalone C project in `vendor/<DRIVER>/example`, inheriting the platform and the profile of the application. The examples use constructors, numeric indices and bounded waits, and the FLASH example only reads the status. Copy the generated project before editing the managed files.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
