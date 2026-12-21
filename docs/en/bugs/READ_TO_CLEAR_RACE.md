# GPIO and TIMER: a status that clears on read vanished while being read

## 1. Symptom

Two registers are documented as read-to-clear: the GPIO interrupt status
(address 8) and the TIMER overflow status (address 5). Reading them returned 0
even when the event had happened, and the interrupt line dropped as soon as the
read began. Software could never see the pending bit it was supposed to
acknowledge.

## 2. Cause

The decoders raise a clear strobe while the read is in progress:

```vhdl
-- GPIO_OPERATION_DECODER
wr_en(IRQ_CLR_I) <= read when address = ADDR_IRQ_STAT else '0';
-- TIMER_OPERATION_DECODER
wr_en(WR_OVF_CLR_I) <= read when address = ADDR_OVF_STATUS else '0';
```

and the status flip-flop used `FlipFlop`, whose clear is **asynchronous**:

```vhdl
process(clock, clear)
begin
  if clear = '1' then
    destination <= '0';
  elsif rising_edge(clock) then ...
```

With `read` asserted, the clear acted immediately, so `data_out`, a combinational
multiplexer over the register, showed 0 for the whole cycle of the read. A bus
master samples `data_out` at the clock edge at the end of that cycle: it always
saw the already-cleared value.

## 3. Fix

The status flip-flops use `clearable_register`, whose clear is **synchronous**, so the read returns the
status during the cycle and the clock edge that ends the read clears it:

```vhdl
-- src/GPIO/soc/gpio_cell.vhd
inst_irq_status : entity work.clearable_register
-- src/timer/soc/timer.vhd
inst_irq_status_reg : entity work.clearable_register
```

`clearable_register` lives in Common-Components. Two consequences, both acceptable: the
global `clear` of these two flip-flops is now also synchronous (a reset needs a
clock edge, and the testbenches hold it for three), and an event that arrives on
the very edge a read clears the status is lost (the clear wins over the set).

## 4. Tests

- `GPIO.gpio.test_rising_edge_interrupt_is_cleared_by_reading_the_status`
  and `test_falling_edge_interrupt`: the read returns the pending pin, the
  interrupt line is low afterwards, and a second read returns 0.
- `GPIO.gpio.test_masked_pin_raises_nothing`: the status read returns only the
  unmasked pin.
- `timer.timer.test_overflow_is_a_sticky_status_cleared_by_reading_it` and
  `test_interrupt_needs_the_mask_and_is_cleared_by_reading`: the read
  returns 1, clears it, and drops the interrupt.

Reverting only this fix makes the first three and the sticky-status TIMER test fail.

## 5. W1C clear with event priority

`clearable_register` gives the clear priority over the set, so the fix of
section 3 still lost the event that landed on the edge of the read. Both
statuses are now W1C, like the rest of the peripherals: writing 1 to the bit
(`IRQ_STAT` in the GPIO and bit 0 of `OVF_STATUS` in the TIMER) clears it, a
read has no side effect, and the next value of the register is `event OR (status
AND NOT clear)`, so the event wins over the clear of the same cycle. The drivers
`Rv32GpioIrqReadClear` and `Rv32TimerOverflowReadClear` read the status and
write back only what they read.

The tests `GPIO.gpio_cell.test_clear_writes_only_with_the_data_bit_set` and
`test_event_in_the_clear_cycle_is_not_lost`, `GPIO.gpio.test_status_is_write_one_to_clear_and_a_read_keeps_it`
and `timer.timer.test_overflow_status_is_write_one_to_clear` fail on the previous RTL.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
