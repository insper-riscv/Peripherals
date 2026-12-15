# Timer and PWM (`timer`)

🌐 [Português](../../pt-br/timer/timer.md) · [English](../../en/timer/timer.md)

## 1. What it is

The `timer` is a general-purpose memory-mapped counter. A prescaler divides the clock, the counter advances up to a top value, and passing the top records an overflow status that can raise an interrupt. A comparator of the counter against a duty cycle produces the PWM output. The CLINT is a separate peripheral, with its own 64-bit counter (see [clint.md](../CLINT/clint.md)).

## 2. Interface

The address is 3 word bits, which gives eight 32-bit registers.

| Item | Direction | Function |
| :--- | :--- | :--- |
| `data_width` | generic, default 32 | Width of the data bus and of the counter |
| `i_clk`, `i_rst` | input | Clock and reset, active at 1 |
| `i_data_in`, `i_address` | input | Write data and 3-bit word address |
| `i_write`, `i_read` | input | Write and read pulses |
| `o_data_out` | output | Read data, combinational on the address |
| `o_irq` | output | Interrupt request, level active at 1 |
| `o_pwm` | output | PWM output, high impedance (`'Z'`) with the PWM disabled |

The prescaler register is instantiated with a fixed 32 bits, so the block only elaborates with `data_width` equal to 32.

## 3. Registers

All eight addresses have a register. The driver accesses each word at 4-byte offsets, and the window is 32 bytes.

| Word | Byte | Name | Read | Write |
| ---: | ---: | :--- | :--- | :--- |
| 0 | `0x00` | `CONFIG` | Bits 3:0 of the configuration | Writes bits 3:0 |
| 1 | `0x04` | `COUNT` | Current counter value | Loads the counter |
| 2 | `0x08` | `RESET` | Current counter value | Clears the counter (the data is ignored) |
| 3 | `0x0C` | `TOP` | Top value | Writes the top value |
| 4 | `0x10` | `DUTY` | Duty cycle | Writes the duty cycle |
| 5 | `0x14` | `OVF_STATUS` | Bit 0 with the overflow status; the read clears it | Ignored |
| 6 | `0x18` | `PWM` | Bit 0 with the PWM comparator | Ignored |
| 7 | `0x1C` | `PRESCALER` | Prescaler value | Writes the prescaler |

| `CONFIG` bit | Name | Meaning |
| :--- | :--- | :--- |
| 0 | `START` | Turns the counting on |
| 1 | `MODE` | Zero restarts the counter on reaching the top, one holds it at the top |
| 2 | `PWM_EN` | Enables the `o_pwm` output |
| 3 | `IRQ_MASK` | Enables the interrupt request on overflow |

| Register | Reset value |
| :--- | :--- |
| `CONFIG`, `COUNT`, `DUTY`, `PRESCALER`, `OVF_STATUS` | 0 |
| `TOP` | `0xFFFFFFFF` |

The bits above 3 in `CONFIG` and above 0 in `OVF_STATUS` and `PWM` read as zero.

## 4. Counting

The prescaler has an internal counter that rises up to the value of `PRESCALER` and returns to zero, and it emits a one-cycle tick every $P + 1$ clock cycles, where $P$ is the value of `PRESCALER`. With $P = 0$ the tick is 1 on every cycle.

The counter advances by one on each tick while `START` is 1. The other rules hold at any time.

| Condition | Effect on the counter |
| :--- | :--- |
| Write to `COUNT` | Loads the data, even with the counting stopped |
| Write to `RESET` | Clears the counter |
| System reset | Clears the counter |
| Counter greater than or equal to `TOP` with `MODE` at 0 | Returns to zero on the next cycle |
| Counter greater than or equal to `TOP` with `MODE` at 1 | Keeps its value and stops advancing |

With `MODE` at 0, `TOP` equal to 5 and `PRESCALER` at 0, the counter goes through 0, 1, 2, 3, 4, 5, 0, 1 and so on. The top value lasts one clock cycle, whatever the prescaler.

## 5. Overflow and interrupt

Overflow is the condition "counter greater than or equal to `TOP`". The overflow status is a one-bit register that turns on at the rising edge of that condition and turns off in only two ways, by reading `OVF_STATUS` or by the system reset. The read returns the value during the read cycle, and the clock edge that ends it clears the bit. An overflow that arrives exactly on that edge is lost, because the clear wins over the set.

$$
\mathtt{o\_irq} = \mathtt{IRQ\_MASK} \wedge \mathtt{OVF\_STATUS}
$$

The interrupt is a level. It rises on overflow with `IRQ_MASK` on, also rises when `IRQ_MASK` is turned on after a pending overflow, and falls when software reads `OVF_STATUS`. With `MODE` at 1 the counter stays at the top, the status does not turn on again after the read, and the interrupt does not repeat.

## 6. PWM

The comparator is 1 while the counter is below `DUTY`.

$$
\mathtt{pwm} = (\mathtt{COUNT} < \mathtt{DUTY})
$$

A read of `PWM` returns this value whether the PWM is enabled or not. The `o_pwm` pin is driven by it only with `PWM_EN` at 1, and stays in high impedance with `PWM_EN` at 0. The PWM repeats on every turn of the counter. With `DUTY` at 0 the output stays at 0, and with `DUTY` greater than `TOP` it stays at 1.

## 7. Drivers

The C23 driver is in `src/timer/soc/driver/c/`, with the `driver.yaml` descriptor (32-byte window, instance `TIMER`), and the Rust driver is in `src/timer/soc/driver/rust/` (see the [Rust driver README](../../../src/timer/soc/driver/rust/README.en.md)). The constructor `Rv32TimerNew` or `Rv32TimerPlatformNew` does not access the hardware.

| C operation | Rust method | Register |
| :--- | :--- | :--- |
| `Rv32TimerStart`, `Rv32TimerStop` | `start`, `stop` | `CONFIG`, bit 0 |
| `Rv32TimerOneShot` | `one_shot` | `CONFIG`, bit 1 |
| `Rv32TimerPwmEnable` | `enable_pwm` | `CONFIG`, bit 2 |
| `Rv32TimerIrqEnable` | `enable_interrupt` | `CONFIG`, bit 3 |
| `Rv32TimerLoad`, `Rv32TimerCount` | `load`, `count` | `COUNT` |
| `Rv32TimerReset` | `reset` | `RESET` |
| `Rv32TimerSetTop` | `set_top` | `TOP` |
| `Rv32TimerSetDuty` | `set_duty` | `DUTY` |
| `Rv32TimerOverflowReadClear` | `take_overflow` | `OVF_STATUS` |
| `Rv32TimerPwmRead` | `pwm_high` | `PWM` |
| `Rv32TimerSetDivider` | `set_divider` | `PRESCALER` |

`Rv32TimerSetDivider` takes the divider in cycles and writes `cycles - 1` to `PRESCALER`, and it rejects zero. The `set_divider` method takes a `NonZeroU32`. The configuration functions read `CONFIG`, change the bit and write it back, so the configuration must be serialized with the interrupt handlers.

## 8. Verification

The entity tests in `tests/python/unittests/timer/` cover the reset state, the write and read of each register, the stopped counter, the return to zero and the saturation at the top, the load and reset of the counter, the prescaler, the PWM and the high impedance of the pin, the overflow that persists until it is read, and the interrupt with its mask. The decoder, the prescaler, the overflow detector and the comparator have their own tests.

The formal proof `formal/timer_props.sv` compares the block with a model of the registers and of the counter, together with the proofs of the prescaler, of the overflow detector and of the comparator; the detail is in [formal.md](../formal/formal.md). See also [bugs](../bugs/README.md), with the overflow status defects found in the first simulation.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
