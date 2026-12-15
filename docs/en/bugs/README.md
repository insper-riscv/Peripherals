# Bugs found in the peripherals

🌐 [Português](../../pt-br/bugs/README.md) · [English](README.md)

The GPIO and the TIMER came from `insper-riscv/RV32` (`src/GPIO`, `src/timer`).
Until the move to this repository they had only been compiled by Quartus. No
testbench existed and no working SoC top instantiated them (the only top that
did, the deprecated `L2IP`, does not build against the current core). Simulating
them with GHDL for the first time, and writing the first entity tests, turned up
the bugs below. Each document has the symptom, the cause in the code, the fix, and
the tests that catch it.

## 1. Bugs

| Document | Where | Effect |
| :--- | :--- | :--- |
| [GPIO_READ_MAP_SHIFTED.md](GPIO_READ_MAP_SHIFTED.md) | `src/GPIO/soc/gpio_group.vhd` | reading the interrupt status, mask, rising mask or falling mask returned the register after it |
| [READ_TO_CLEAR_RACE.md](READ_TO_CLEAR_RACE.md) | `src/GPIO/soc/gpio_cell.vhd`, `src/timer/soc/timer.vhd` | a status that clears on read vanished while being read |
| [TIMER_OVERFLOW_READBACK_LEVEL.md](TIMER_OVERFLOW_READBACK_LEVEL.md) | `src/timer/soc/timer.vhd` | the overflow register returned the instantaneous level, not the latched status |
| [JTAG_UART_RESPOSTA_PERDIDA.md](JTAG_UART_RESPOSTA_PERDIDA.md) | UART over JTAG | bytes lost or repeated, and a command from before the reset run after it |

The GPIO and TIMER fixes are in one commit (`a206414`, "Fix the read-to-clear statuses and
the GPIO read map; add the entity tests"), apart from the GHDL compatibility
change, so they are easy to review or revert. No code in this project used the
affected registers. The only software that touched a GPIO
(`L2IP/sw/src/gpio.c`) wrote the direction, set and clear registers and read the
pins, none of the affected ones.

## 2. Not a bug, but found on the same day (GHDL and port-map actuals)

The sources used expressions of signals as port-map actuals, for example
`enable => wr_signals(1) OR (wr_signals(2) AND data_in)` or
`source_1 => (0 => data_in)`. Quartus accepts that, but GHDL (VHDL-93 and 2008 mode)
requires a name or a globally static expression there and stops with
`actual expression must be globally static`. `GPIO_CELL`, `TIMER` and
`CLOCK_PRESCALER` now compute those expressions on intermediate signals and map
the signals, and the logic is unchanged (commit `56f524b`).

## 3. How the fixes were verified

With the fixes, the tests pass. Reverting one fix at a time makes exactly
these fail.

| Fix reverted | Tests that fail |
| :--- | :--- |
| GPIO read map | in `GPIO.gpio`, `test_registers_read_back_what_was_written`, `test_rising_edge_interrupt_is_cleared_by_reading_the_status`, `test_falling_edge_interrupt`, `test_an_edge_that_is_not_enabled_raises_nothing` |
| Read-to-clear race | in `GPIO.gpio`, `test_rising_edge_interrupt_is_cleared_by_reading_the_status`, `test_falling_edge_interrupt`, `test_masked_pin_raises_nothing`; in `TIMER.timer`, `test_overflow_is_a_sticky_status_cleared_by_reading_it` |
| TIMER overflow readback | in `TIMER.timer`, `test_overflow_is_a_sticky_status_cleared_by_reading_it` |

The two interrupt tests of the GPIO fail for either of the first two bugs, because
the status is unreachable at the wrong address and it is gone at the right one.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
