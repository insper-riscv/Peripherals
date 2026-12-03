"""Pinos do GPIO: o driver, a soltura e a leitura, na FPGA e no ASIC."""

import cocotb
from cocotb.triggers import Timer

from tests.python.utils.check import check
from tests.python.utils.dut import GpioPadsDut

DATA = 0b1010
ENABLE = 0b0011


async def settle() -> None:
    """Espere o fio assentar."""
    await Timer(1, unit="ns")


@cocotb.test()
async def drives_the_enabled_pins_and_releases_the_others(
    dut: GpioPadsDut,
) -> None:
    """Dirija os pinos habilitados e solte os demais."""
    dut.i_data.value = DATA
    dut.i_enable.value = ENABLE
    await settle()
    check(str(dut.io_pins.value) == "ZZ10", str(dut.io_pins.value))
    check(str(dut.o_data.value) == "ZZ10", str(dut.o_data.value))


@cocotb.test()
async def releases_every_pin_without_enable(dut: GpioPadsDut) -> None:
    """Solte todos os pinos sem habilitação."""
    dut.i_data.value = DATA
    dut.i_enable.value = 0
    await settle()
    check(str(dut.io_pins.value) == "ZZZZ", str(dut.io_pins.value))
