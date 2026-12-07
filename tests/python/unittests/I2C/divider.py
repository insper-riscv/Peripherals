"""Valor de reset do divisor para outras frequências de clock."""

import cocotb

from tests.python.unittests.I2C.registers import DIVIDER
from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import I2cDut

MIN_DIVIDER = 2
STEPS_PER_BIT = 5


def generic(dut: I2cDut, name: str) -> int:
    """Lê o valor de um generic exposto pelo simulador.

    Parameters
    ----------
    dut : I2cDut
        Periférico exercitado.
    name : str
        Nome do generic, que não consta nos sinais do protocolo.

    Returns
    -------
    int
        Valor do generic.
    """
    return int(getattr(dut, name).value)


@cocotb.test()
async def test_reset_divider_follows_generics(dut: I2cDut) -> None:
    """Confira que o divisor inicia em f_clk / (5 * f_scl) - 1."""
    clk_freq = generic(dut, "clk_freq")
    scl_freq = generic(dut, "scl_freq")
    await bus.reset(dut)
    want = max(clk_freq // (STEPS_PER_BIT * scl_freq) - 1, MIN_DIVIDER)
    check(await bus.read(dut, DIVIDER) == want)
