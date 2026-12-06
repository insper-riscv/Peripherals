"""Testa o decodificador NEC, conduzido por medidas de pulso."""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.dut import Dut
from tests.python.unittests.IR import nec
from tests.python.utils import bus
from tests.python.utils.check import check

UNIT = 562
TWO_ERRORS = 2


class Seen:
    """Guarda os quadros e os erros que o decodificador reportou.

    Attributes
    ----------
    frames : list[tuple[int, int, int, int]]
        Cada quadro como (endereço, comando, repeat, extended).
    errors : int
        Número de pulsos de erro.
    """

    def __init__(self) -> None:
        self.frames: list[tuple[int, int, int, int]] = []
        self.errors = 0


async def start(dut: Dut) -> Seen:
    """Reinicia o decodificador e inicia o monitor.

    Parameters
    ----------
    dut : Dut
        O projeto sob teste.

    Returns
    -------
    Seen
        O que o monitor coleta.
    """
    seen = Seen()
    dut.i_event.value = 0
    dut.i_event_mark.value = 0
    dut.i_width.value = 0
    dut.i_timeout.value = 0
    dut.i_ext_en.value = 1
    await bus.hold_reset(dut)

    async def monitor() -> None:
        while True:
            await RisingEdge(dut.i_clk)
            await Timer(1, unit="ns")
            if int(dut.o_frame_valid.value) == 1:
                seen.frames.append(
                    (
                        int(dut.o_address.value),
                        int(dut.o_command.value),
                        int(dut.o_repeat.value),
                        int(dut.o_extended.value),
                    )
                )
            seen.errors += int(dut.o_error.value)

    cocotb.start_soon(monitor())
    return seen


async def feed(dut: Dut, levels: list[nec.Level]) -> None:
    """Envia cada nível como evento de medida e deixa a lógica assentar.

    Parameters
    ----------
    dut : Dut
        O projeto sob teste.
    levels : list[nec.Level]
        Níveis como (mark, largura em ciclos); o primeiro é um evento
        de espaço da linha ociosa, como o medidor reporta após o reset.
    """
    for mark, width in levels:
        dut.i_event.value = 1
        dut.i_event_mark.value = 1 if mark else 0
        dut.i_width.value = round(width)
        await RisingEdge(dut.i_clk)
        await Timer(1, unit="ns")
        dut.i_event.value = 0
        await RisingEdge(dut.i_clk)
        await Timer(1, unit="ns")
    for _ in range(4):
        await RisingEdge(dut.i_clk)


@cocotb.test()
async def test_frames(dut: Dut) -> None:
    """Verifica a decodificação dos quadros padrão e repeat."""
    seen = await start(dut)
    await feed(dut, [(False, 50000)])
    await feed(dut, nec.frame_levels(nec.frame_bytes(0x20, 0x3C, False)))
    await feed(dut, [(False, 40000)])
    await feed(dut, nec.repeat_levels())
    await feed(dut, [(False, 90000)])
    await feed(dut, nec.frame_levels(nec.frame_bytes(0xBEEF, 0x01, True)))
    check(
        seen.frames
        == [
            (0x20, 0x3C, 0, 0),
            (0x20, 0x3C, 1, 0),
            (0xBEEF, 0x01, 0, 1),
        ],
        f"frames {seen.frames}",
    )
    check(seen.errors == 0, "no errors")


@cocotb.test()
async def test_tolerance_edges(dut: Dut) -> None:
    """Verifica o espaço no limite da tolerância e além dela."""
    seen = await start(dut)
    data = nec.frame_bytes(0x20, 0x3C, False)
    levels = nec.frame_levels(data)
    # O primeiro espaço de bit é um zero de uma unidade; limite de 25 %.
    levels[3] = (False, UNIT * 1.24)
    await feed(dut, levels)
    check(len(seen.frames) == 1 and seen.errors == 0, "inside")
    levels[3] = (False, UNIT * 1.4)
    await feed(dut, levels)
    check(len(seen.frames) == 1 and seen.errors == 1, "outside")


@cocotb.test()
async def test_timeout_and_recovery(dut: Dut) -> None:
    """Verifica o timeout em quadro como erro e a recuperação."""
    seen = await start(dut)
    levels = nec.frame_levels(nec.frame_bytes(0x20, 0x3C, False))
    await feed(dut, levels[:20])
    dut.i_timeout.value = 1
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_timeout.value = 0
    await feed(dut, [(False, 90000)])
    await feed(dut, levels)
    check(seen.errors == 1, f"errors {seen.errors}")
    check(seen.frames == [(0x20, 0x3C, 0, 0)], f"frames {seen.frames}")


@cocotb.test()
async def test_extended_off_and_bad_command(dut: Dut) -> None:
    """Verifica o enable do endereço estendido e o complemento."""
    seen = await start(dut)
    dut.i_ext_en.value = 0
    await feed(dut, nec.frame_levels(nec.frame_bytes(0x1234, 0x01, True)))
    check(seen.errors == 1 and not seen.frames, "extended refused")
    data = nec.frame_bytes(0x20, 0x3C, False)
    data[3] ^= 0x80
    await feed(dut, nec.frame_levels(data))
    check(seen.errors == TWO_ERRORS and not seen.frames, "bad command refused")
    data = nec.frame_bytes(0x20, 0x3C, False)
    await feed(dut, nec.frame_levels(data))
    check(len(seen.frames) == 1, "good frame still decodes")
