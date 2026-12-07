"""Testa o PLIC_ARBITER: maior prioridade acima do limiar, menor id."""

import itertools

import cocotb
from cocotb.triggers import Timer

from tests.python.utils.check import check
from tests.python.utils.dut import PlicArbiterDut
from tests.python.utils.rng import seeded

SOURCES = 6
BITS = 3
RANDOM_STEPS = 3000
SEED = 0xA2B1


def expected(
    pending: int, enable: int, levels: list[int], threshold: int
) -> int:
    """Devolve o id que o árbitro deve escolher.

    Parameters
    ----------
    pending : int
        Máscara pending, o bit n - 1 é a fonte n.
    enable : int
        Máscara enable, o bit n - 1 é a fonte n.
    levels : list[int]
        Prioridade da fonte n no índice n - 1.
    threshold : int
        Limiar do contexto.

    Returns
    -------
    int
        O vencedor, ou 0 sem candidato.
    """
    best, winner = threshold, 0
    for n in range(1, SOURCES + 1):
        live = (pending >> (n - 1)) & (enable >> (n - 1)) & 1
        if live and levels[n - 1] > best:
            best, winner = levels[n - 1], n
    return winner


async def apply(
    dut: PlicArbiterDut,
    pending: int,
    enable: int,
    levels: list[int],
    threshold: int,
) -> tuple[int, int]:
    """Conduz o árbitro e devolve a sua resposta.

    Parameters
    ----------
    dut : PlicArbiterDut
        O projeto sob teste.
    pending : int
        Máscara pending.
    enable : int
        Máscara enable.
    levels : list[int]
        Prioridade de cada fonte.
    threshold : int
        Limiar.

    Returns
    -------
    tuple[int, int]
        O id e a saída valid.
    """
    dut.i_pending.value = pending
    dut.i_enable.value = enable
    dut.i_priorities.value = sum(p << (BITS * k) for k, p in enumerate(levels))
    dut.i_threshold.value = threshold
    await Timer(1, unit="ns")
    return int(dut.o_id.value), int(dut.o_valid.value)


@cocotb.test()
async def test_no_candidate(dut: PlicArbiterDut) -> None:
    """Verifica id 0 sem pending, enable ou com prioridade 0."""
    levels = [1] * SOURCES
    check(await apply(dut, 0, 0x3F, levels, 0) == (0, 0), "nothing pending")
    check(await apply(dut, 0x3F, 0, levels, 0) == (0, 0), "nothing enabled")
    check(
        await apply(dut, 0x3F, 0x3F, [0] * SOURCES, 0) == (0, 0),
        "priority zero",
    )


@cocotb.test()
async def test_threshold_is_strict(dut: PlicArbiterDut) -> None:
    """Verifica que uma prioridade igual ao limiar não qualifica."""
    levels = [3] * SOURCES
    check(await apply(dut, 0x20, 0x20, levels, 3) == (0, 0))
    check(await apply(dut, 0x20, 0x20, levels, 2) == (6, 1))


@cocotb.test()
async def test_tie_lowest_id(dut: PlicArbiterDut) -> None:
    """Verifica o menor id no empate e a maior prioridade."""
    levels = [2] * SOURCES
    check(await apply(dut, 0b101100, 0x3F, levels, 0) == (3, 1))
    levels[5] = 7
    check(await apply(dut, 0b101100, 0x3F, levels, 0) == (6, 1))


@cocotb.test()
async def test_exhaustive_masks(dut: PlicArbiterDut) -> None:
    """Verifica todo par pending e enable com prioridades fixas."""
    levels = [3, 5, 5, 1, 7, 5]
    for pending, enable in itertools.product(range(1 << SOURCES), repeat=2):
        for threshold in (0, 5):
            got = await apply(dut, pending, enable, levels, threshold)
            want = expected(pending, enable, levels, threshold)
            check(
                got == (want, int(want != 0)),
                f"{pending:b} {enable:b} {threshold}: {got} != {want}",
            )


@cocotb.test()
async def test_random(dut: PlicArbiterDut) -> None:
    """Verifica que prioridades aleatórias seguem a referência."""
    rng = seeded(SEED)
    for _ in range(RANDOM_STEPS):
        pending = rng.getrandbits(SOURCES)
        enable = rng.getrandbits(SOURCES)
        levels = [rng.randrange(1 << BITS) for _ in range(SOURCES)]
        threshold = rng.randrange(1 << BITS)
        got = await apply(dut, pending, enable, levels, threshold)
        want = expected(pending, enable, levels, threshold)
        check(got == (want, int(want != 0)), f"{got} != {want}")
