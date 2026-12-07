"""Gera quadros NEC que conduzem o pino do receptor infravermelho.

O clock dos testes é de 1 MHz, então um ciclo vale um microssegundo e
as larguras abaixo estão em microssegundos. O pino é ativo em baixo,
como o módulo demodulador da placa.
"""

import random

from cocotb.triggers import Timer

from tests.python.utils.dut import IrDut

UNIT_US = 562.5
LEAD_MARK_US = 9000.0
LEAD_SPACE_US = 4500.0
REPEAT_SPACE_US = 2250.0

type Level = tuple[bool, float]


def frame_bytes(address: int, command: int, extended: bool) -> list[int]:
    """Devolve os quatro bytes de um quadro NEC.

    Parameters
    ----------
    address : int
        Endereço, de 8 bits ou 16 bits se estendido.
    command : int
        Comando, de 8 bits.
    extended : bool
        Se o endereço ocupa os dois bytes.

    Returns
    -------
    list[int]
        Endereço, endereço alto ou invertido, comando, comando
        invertido.
    """
    low = address & 0xFF
    high = (address >> 8) & 0xFF if extended else ~address & 0xFF
    return [low, high, command & 0xFF, ~command & 0xFF]


def frame_levels(
    data: list[int],
    rng: random.Random | None = None,
    jitter: float = 0.0,
    stop: bool = True,
) -> list[Level]:
    """Devolve os níveis (mark, largura) de um quadro.

    Parameters
    ----------
    data : list[int]
        Os quatro bytes, enviados do bit menos significativo ao mais.
    rng : random.Random | None
        Fonte do jitter das larguras.
    jitter : float
        Erro relativo máximo de cada largura.
    stop : bool
        Se o mark final é enviado.

    Returns
    -------
    list[Level]
        Cada nível como (verdadeiro para mark, largura em
        microssegundos).
    """

    def w(width: float) -> float:
        if rng is None or jitter == 0.0:
            return width
        return width * (1.0 + rng.uniform(-jitter, jitter))

    levels: list[Level] = [
        (True, w(LEAD_MARK_US)),
        (False, w(LEAD_SPACE_US)),
    ]
    for byte in data:
        for bit in range(8):
            levels.append((True, w(UNIT_US)))
            space = 3 * UNIT_US if (byte >> bit) & 1 else UNIT_US
            levels.append((False, w(space)))
    if stop:
        levels.append((True, w(UNIT_US)))
    return levels


def repeat_levels() -> list[Level]:
    """Devolve os níveis de um código de repeat NEC.

    Returns
    -------
    list[Level]
        Mark de 9 ms, espaço de 2,25 ms e o mark final.
    """
    return [
        (True, LEAD_MARK_US),
        (False, REPEAT_SPACE_US),
        (True, UNIT_US),
    ]


async def play(dut: IrDut, levels: list[Level], gap_us: float = 0.0) -> None:
    """Conduz o pino por uma sequência de níveis e volta ao repouso.

    Parameters
    ----------
    dut : IrDut
        O projeto sob teste.
    levels : list[Level]
        Níveis a tocar.
    gap_us : float
        Tempo ocioso após o último nível.
    """
    for mark, width in levels:
        dut.i_irda_rxd.value = 0 if mark else 1
        await Timer(round(width * 1000), unit="ns")
    dut.i_irda_rxd.value = 1
    if gap_us:
        await Timer(round(gap_us * 1000), unit="ns")
