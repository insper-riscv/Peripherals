"""COUNTER_OVERFLOW: estouro quando a contagem atinge o topo."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import Prng
from tests.python.utils.check import check
from tests.python.utils.dut import CounterOverflowDut

WIDTH = 32
MAX = (1 << WIDTH) - 1
RANDOM_VECTORS = 200
SEED = 0xC0DE


async def _overflow(dut: CounterOverflowDut, count: int, top: int) -> int:
    """Aplica uma contagem e um topo e devolve o estouro.

    Parameters
    ----------
    dut : CounterOverflowDut
        Projeto sob teste.
    count : int
        Contagem atual.
    top : int
        Valor de topo.

    Returns
    -------
    int
        Valor da saída de estouro.
    """
    dut.i_counter_value.value = count
    dut.i_top_value.value = top
    await Timer(1, unit="ns")
    return int(dut.o_overflow.value)


@cocotb.test()
async def test_no_overflow_below_the_top(dut: CounterOverflowDut) -> None:
    """Confira que contagem abaixo do topo não estoura."""
    for top in (1, 10, 0x80000000, MAX):
        result = await _overflow(dut, top - 1, top)
        check(result == 0, f"count {top - 1:#x} under top {top:#x}")


@cocotb.test()
async def test_overflow_at_the_top(dut: CounterOverflowDut) -> None:
    """Confira que contagem igual ao topo estoura."""
    for top in (0, 1, 10, 0x80000000, MAX):
        result = await _overflow(dut, top, top)
        check(result == 1, f"count at top {top:#x}")


@cocotb.test()
async def test_overflow_above_the_top(dut: CounterOverflowDut) -> None:
    """Confira que contagem acima do topo também estoura."""
    for top in (0, 1, 10, 0x7FFFFFFF, MAX - 1):
        result = await _overflow(dut, top + 1, top)
        check(result == 1, f"count over top {top:#x}")


@cocotb.test()
async def test_random_pairs_match_the_integer_comparison(
    dut: CounterOverflowDut,
) -> None:
    """Confira que pares pseudoaleatórios batem com count >= top."""
    prng = Prng(SEED)
    for _ in range(RANDOM_VECTORS):
        count = prng.getrandbits(WIDTH)
        top = prng.getrandbits(WIDTH)
        result = await _overflow(dut, count, top)
        check(result == int(count >= top), f"{count:#x} vs {top:#x}")
