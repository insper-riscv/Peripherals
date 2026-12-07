"""GPIO_CELL com direção fixa (gpio_cell_tb com dir_mode 1 ou 2).

O teste roda nos dois modos: o modo é lido do bit DIR após
uma escrita de um e uma escrita de zero.
"""

import cocotb

from tests.python.unittests.GPIO.gpio_cell import (
    read_bit,
    setup_cell,
    write_cell,
)
from tests.python.utils.check import check
from tests.python.utils.dut import GpioCellDut

DIR, LOAD = 1, 2
R_DIR = 0


@cocotb.test()
async def test_fixed_direction_ignores_the_write(dut: GpioCellDut) -> None:
    """O DIR lê o valor fixo após uma escrita de um e de zero."""
    await setup_cell(dut)
    dut.i_pin_drive_en.value = 0
    fixed = read_bit(dut, R_DIR)
    await write_cell(dut, DIR, 1)
    check(read_bit(dut, R_DIR) == fixed, "a write of one does not change DIR")
    await write_cell(dut, DIR, 0)
    check(read_bit(dut, R_DIR) == fixed, "a write of zero does not change DIR")
    await write_cell(dut, LOAD, 1)
    pin = str(dut.o_pin.value)
    check(
        pin == ("1" if fixed else "Z"),
        f"pin {pin} with fixed direction {fixed}",
    )
