"""ALU_GE_UNSIGNED: o comparador sem sinal maior ou igual."""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.checks import Prng
from tests.python.utils.check import check
from tests.python.utils.dut import AluGeDut

WIDTH = 32
MAX = (1 << WIDTH) - 1
RANDOM_VECTORS = 200
SEED = 0x5EED


async def _compare(dut: AluGeDut, left: int, right: int) -> int:
    """Aplica dois operandos e devolve o resultado da comparação.

    Parameters
    ----------
    dut : AluGeDut
        Projeto sob teste.
    left : int
        Primeiro operando.
    right : int
        Segundo operando.

    Returns
    -------
    int
        Valor da saída maior ou igual.
    """
    dut.i_source_1.value = left
    dut.i_source_2.value = right
    await Timer(1, unit="ns")
    return int(dut.o_ge.value)


@cocotb.test()
async def test_equal_operands_are_greater_or_equal(dut: AluGeDut) -> None:
    """Confira que operandos iguais dão um, inclusive nos extremos."""
    for value in (0, 1, 0x7FFFFFFF, 0x80000000, MAX):
        result = await _compare(dut, value, value)
        check(result == 1, f"{value:#x} >= {value:#x}")


@cocotb.test()
async def test_neighbours_across_the_boundary(dut: AluGeDut) -> None:
    """Confira que um acima dá um e um abaixo dá zero."""
    for value in (1, 0x100, 0x7FFFFFFF, 0x80000000, MAX):
        above = await _compare(dut, value, value - 1)
        below = await _compare(dut, value - 1, value)
        check(above == 1, f"{value:#x} >= {value - 1:#x}")
        check(below == 0, f"{value - 1:#x} >= {value:#x}")


@cocotb.test()
async def test_comparison_is_unsigned(dut: AluGeDut) -> None:
    """Confira que o bit mais significativo ligado torna o maior."""
    check(await _compare(dut, 0x80000000, 1) == 1, "0x80000000 >= 1")
    check(await _compare(dut, 1, 0x80000000) == 0, "1 >= 0x80000000")
    check(await _compare(dut, MAX, 0) == 1, "MAX >= 0")
    check(await _compare(dut, 0, MAX) == 0, "0 >= MAX")


@cocotb.test()
async def test_single_bit_decides(dut: AluGeDut) -> None:
    """Confira que o bit mais alto que difere decide o resultado."""
    for bit in range(WIDTH):
        high = 1 << bit
        low = high - 1
        check(await _compare(dut, high, low) == 1, f"bit {bit}: high")
        check(await _compare(dut, low, high) == 0, f"bit {bit}: low")


@cocotb.test()
async def test_random_pairs_match_the_integer_comparison(
    dut: AluGeDut,
) -> None:
    """Confira que pares pseudoaleatórios batem com a comparação."""
    prng = Prng(SEED)
    for _ in range(RANDOM_VECTORS):
        left = prng.getrandbits(WIDTH)
        right = prng.getrandbits(WIDTH)
        result = await _compare(dut, left, right)
        check(result == int(left >= right), f"{left:#x} vs {right:#x}")
