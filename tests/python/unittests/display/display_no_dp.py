"""O display padrão (has_dp falso) não muda.

o_hex mantém 7 bits por dígito, a palavra 1 de um grupo lê zero e ignora
escritas, e o_dp fica em zero.
"""

import cocotb

from tests.python.unittests.checks import check_equal
from tests.python.unittests.display.patterns import PATTERNS
from tests.python.unittests.display.seg_display import (
    core_read,
    core_write,
    start,
)
from tests.python.unittests.dut import Dut

DIGITS = 6


@cocotb.test()
async def test_without_dp_the_display_is_unchanged(dut: Dut) -> None:
    """Sete bits por dígito; a palavra do ponto fica muda."""
    await start(dut)
    check_equal(len(dut.o_hex), 7 * DIGITS, "o_hex width")
    await core_write(dut, 0x543210)
    before = int(dut.o_hex.value)
    expected = 0
    for n in range(DIGITS):
        expected |= PATTERNS[n] << (7 * n)
    check_equal(before, expected, "segments")
    await core_write(dut, 0x3F, 1)
    check_equal(await core_read(dut, 1), 0, "word 1 reads zero")
    check_equal(int(dut.o_hex.value), before, "write to word 1 ignored")
    check_equal(int(dut.o_dp.value), 0, "o_dp stays zero")
