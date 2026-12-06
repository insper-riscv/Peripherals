"""FIFO assíncrona com código Gray: ordem, capacidade e flags."""

import cocotb
from cocotb.triggers import RisingEdge

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.driver import hold, start_clocks
from tests.python.utils.rng import seeded

WRITE_NS = 7
READ_NS = 11
DEPTH = 8
WORDS = 400
RESET_EDGES = 6
IDLE_LIMIT = 20000


async def start(dut: Dut, write_ns: int, read_ns: int) -> None:
    """Inicia os dois relógios e reinicia os dois lados.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    write_ns : int
        Período do relógio de escrita.
    read_ns : int
        Período do relógio de leitura.
    """
    start_clocks((dut.i_wclk, write_ns), (dut.i_rclk, read_ns))
    dut.i_wr_en.value = 0
    dut.i_rd_en.value = 0
    dut.i_wdata.value = 0
    await hold(dut.i_wclk, [dut.i_wrst, dut.i_rrst], RESET_EDGES)
    for _ in range(RESET_EDGES):
        await RisingEdge(dut.i_rclk)


async def writer(dut: Dut, words: list[int], pace: int, seed: int) -> None:
    """Empurra as palavras em ordem, com pausas aleatórias.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    words : list[int]
        Palavras a escrever.
    pace : int
        Uma em cada tantos ciclos tenta escrever.
    seed : int
        Semente das pausas.
    """
    rng = seeded(seed)
    index = 0
    while index < len(words):
        want = rng.randrange(pace) == 0
        dut.i_wr_en.value = int(want)
        dut.i_wdata.value = words[index]
        await RisingEdge(dut.i_wclk)
        if want and not int(dut.o_full.value):
            index += 1
    dut.i_wr_en.value = 0


async def reader(dut: Dut, count: int, pace: int, seed: int) -> list[int]:
    """Retira palavras com pausas aleatórias.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    count : int
        Quantidade de palavras a coletar.
    pace : int
        Uma em cada tantos ciclos tenta ler.
    seed : int
        Semente das pausas.

    Returns
    -------
    list[int]
        As palavras na ordem em que saíram.
    """
    rng = seeded(seed)
    got: list[int] = []
    for _ in range(IDLE_LIMIT):
        want = rng.randrange(pace) == 0
        dut.i_rd_en.value = int(want)
        await RisingEdge(dut.i_rclk)
        if want and not int(dut.o_empty.value):
            got.append(int(dut.o_rdata.value))
            if len(got) == count:
                break
    dut.i_rd_en.value = 0
    return got


async def transfer(dut: Dut, wpace: int, rpace: int) -> None:
    """Passa uma sequência aleatória pela FIFO e a compara.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    wpace : int
        Ritmo da escrita.
    rpace : int
        Ritmo da leitura.
    """
    rng = seeded(3)
    words = [rng.randrange(256) for _ in range(WORDS)]
    sent = cocotb.start_soon(writer(dut, words, wpace, 11))
    got = await reader(dut, WORDS, rpace, 12)
    await sent
    check_equal(got, words)


@cocotb.test()
async def test_fast_writer(dut: Dut) -> None:
    """Um escritor mais rápido não perde nem reordena nada."""
    await start(dut, WRITE_NS, READ_NS)
    await transfer(dut, 1, 3)


@cocotb.test()
async def test_fast_reader(dut: Dut) -> None:
    """Um leitor mais rápido não perde nem reordena nada."""
    await start(dut, READ_NS, WRITE_NS)
    await transfer(dut, 3, 1)


@cocotb.test()
async def test_capacity(dut: Dut) -> None:
    """Aceita exatamente a profundidade e depois indica cheia."""
    await start(dut, WRITE_NS, READ_NS)
    check_equal(int(dut.o_empty.value), 1)
    accepted = 0
    for value in range(DEPTH + 4):
        dut.i_wr_en.value = 1
        dut.i_wdata.value = value
        await RisingEdge(dut.i_wclk)
        if not int(dut.o_full.value):
            accepted += 1
    dut.i_wr_en.value = 0
    check_equal(accepted, DEPTH)
    check_equal(int(dut.o_full.value), 1)
    got = await reader(dut, DEPTH, 1, 5)
    check_equal(got, list(range(DEPTH)))
    for _ in range(RESET_EDGES * 2):
        await RisingEdge(dut.i_rclk)
    check_equal(int(dut.o_empty.value), 1)
    check_true(not int(dut.o_full.value))
