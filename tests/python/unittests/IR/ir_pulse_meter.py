"""Testa o medidor de pulsos do receptor: larguras, filtro e timeout."""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.dut import Dut
from tests.python.utils import bus
from tests.python.utils.check import check

TIMEOUT = 200
TIMED_OUT = 2
EVENT_COUNT = 4
TOL = 4


async def start(dut: Dut) -> list[tuple[int, int]]:
    """Reinicia o medidor e registra seus eventos e timeouts.

    Parameters
    ----------
    dut : Dut
        O projeto sob teste.

    Returns
    -------
    list[tuple[int, int]]
        Preenchida pelo monitor com (tipo, largura); o tipo 1 é um
        mark, 0 um espaço e 2 um timeout.
    """
    seen: list[tuple[int, int]] = []
    dut.i_line.value = 1
    await bus.hold_reset(dut)

    async def monitor() -> None:
        while True:
            await RisingEdge(dut.i_clk)
            await Timer(1, unit="ns")
            if int(dut.o_event.value) == 1:
                seen.append(
                    (int(dut.o_event_mark.value), int(dut.o_width.value))
                )
            if int(dut.o_timeout.value) == 1:
                seen.append((TIMED_OUT, 0))

    cocotb.start_soon(monitor())
    return seen


async def hold(dut: Dut, level: int, cycles: int) -> None:
    """Mantém a linha num nível por um número de ciclos.

    Parameters
    ----------
    dut : Dut
        O projeto sob teste.
    level : int
        Valor da linha.
    cycles : int
        Número de bordas de clock em que o nível é mantido.
    """
    dut.i_line.value = level
    for _ in range(cycles):
        await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_widths(dut: Dut) -> None:
    """Verifica mark e espaço reportados com a largura em ciclos."""
    seen = await start(dut)
    await hold(dut, 1, 40)
    await hold(dut, 0, 100)
    await hold(dut, 1, 60)
    await hold(dut, 0, 10)
    await hold(dut, 1, 5)
    check(len(seen) == EVENT_COUNT, f"events {seen}")
    check(seen[0][0] == 0, "first event ends the idle space")
    check(seen[1][0] == 1 and abs(seen[1][1] - 100) <= TOL, f"mark {seen[1]}")
    check(seen[2][0] == 0 and abs(seen[2][1] - 60) <= TOL, f"space {seen[2]}")
    check(int(dut.o_active.value) == 0, "line high is idle")


@cocotb.test()
async def test_glitch_filter(dut: Dut) -> None:
    """Verifica que uma mudança menor que o filtro não é um evento."""
    seen = await start(dut)
    await hold(dut, 1, 30)
    await hold(dut, 0, 1)
    await hold(dut, 1, 30)
    check(len(seen) == 0, f"glitch produced {seen}")
    await hold(dut, 0, 50)
    await hold(dut, 1, 1)
    await hold(dut, 0, 50)
    await hold(dut, 1, 10)
    marks = [event for event in seen if event[0] == 1]
    check(len(marks) == 1 and abs(marks[0][1] - 101) <= TOL, f"{seen}")


@cocotb.test()
async def test_timeout_once(dut: Dut) -> None:
    """Verifica que um nível longo demais levanta um único timeout."""
    seen = await start(dut)
    await hold(dut, 1, 5)
    await hold(dut, 0, 3 * TIMEOUT)
    timeouts = [event for event in seen if event[0] == TIMED_OUT]
    check(len(timeouts) == 1, f"timeouts {seen}")
    await hold(dut, 1, 10)
    check(
        len([event for event in seen if event[0] == TIMED_OUT]) == 1,
        "no second timeout",
    )
