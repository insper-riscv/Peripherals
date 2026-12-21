"""Registrador CRC-32: passos por nibble contra o CRC-32 do host."""

import zlib

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.driver import pulse, reset_edges
from tests.python.unittests.ETH.model import fcs, to_nibbles
from tests.python.utils.rng import seeded, session_seed

CLOCK_NS = 10
FINAL_XOR = 0xFFFFFFFF
RESIDUE = 0xDEBB20E3
MESSAGES = 20
WIDE_INPUTS = ("i_clear", "i_enable", "i_nibble", "i_nibble_hi", "i_wide")


async def absorb(dut: Dut, data: bytes) -> None:
    """Alimenta o registrador com os nibbles dos dados.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    data : bytes
        Bytes a absorver.
    """
    for nibble in to_nibbles(data):
        dut.i_nibble.value = nibble
        dut.i_enable.value = 1
        await RisingEdge(dut.i_clk)
    dut.i_enable.value = 0
    await Timer(1, unit="ns")


async def clear(dut: Dut) -> None:
    """Devolve o registrador ao valor inicial.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    """
    await pulse(dut.i_clk, dut.i_clear)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_matches_host_crc(dut: Dut) -> None:
    """O estado iguala o CRC-32 do host; o FCS dá o resíduo."""
    cocotb.start_soon(Clock(dut.i_clk, CLOCK_NS, unit="ns").start())
    dut.i_clear.value = 0
    dut.i_enable.value = 0
    dut.i_nibble.value = 0
    await reset_edges(dut, 1)
    await Timer(1, unit="ns")
    check_equal(int(dut.o_crc.value), FINAL_XOR)
    rng = seeded(7)
    for length in range(1, MESSAGES + 1):
        data = rng.randbytes(length * 5)
        await clear(dut)
        await absorb(dut, data)
        check_equal(int(dut.o_crc.value) ^ FINAL_XOR, zlib.crc32(data))
        check_equal(int(dut.o_residue_ok.value), 0)
        await absorb(dut, fcs(data))
        check_equal(int(dut.o_crc.value), RESIDUE)
        check_equal(int(dut.o_residue_ok.value), 1)


async def absorb_bytes(dut: Dut, data: bytes) -> None:
    """Alimenta o registrador com os bytes, um por ciclo.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    data : bytes
        Bytes a absorver.
    """
    dut.i_wide.value = 1
    for byte in data:
        dut.i_nibble.value = byte & 0xF
        dut.i_nibble_hi.value = byte >> 4
        dut.i_enable.value = 1
        await RisingEdge(dut.i_clk)
    dut.i_enable.value = 0
    dut.i_wide.value = 0
    await Timer(1, unit="ns")


@cocotb.test()
async def test_wide_matches_host_crc(dut: Dut) -> None:
    """Um byte por ciclo dá o CRC-32 do host."""
    cocotb.start_soon(Clock(dut.i_clk, CLOCK_NS, unit="ns").start())
    for name in WIDE_INPUTS:
        getattr(dut, name).value = 0
    await reset_edges(dut, 1)
    await Timer(1, unit="ns")
    rng = seeded(11)
    for length in range(1, MESSAGES + 1):
        data = rng.randbytes(length * 5)
        await clear(dut)
        await absorb_bytes(dut, data)
        check_equal(int(dut.o_crc.value) ^ FINAL_XOR, zlib.crc32(data))
        check_equal(int(dut.o_residue_ok.value), 0)
        await absorb_bytes(dut, fcs(data))
        check_equal(int(dut.o_crc.value), RESIDUE)
        check_equal(int(dut.o_residue_ok.value), 1)
        await clear(dut)
        half = len(data) // 2
        await absorb_bytes(dut, data[:half])
        await absorb(dut, data[half:])
        check_equal(int(dut.o_crc.value) ^ FINAL_XOR, zlib.crc32(data))


RANDOM_MESSAGES = 60
MAX_RANDOM_LENGTH = 200


@cocotb.test()
async def test_random_lengths_match_host_crc(dut: Dut) -> None:
    """Comprimentos e conteúdo aleatórios dão o CRC-32 e o resíduo do host.

    A semente vem de ``TEST_SEED`` ou é sorteada, e vai para o log.
    """
    rng = session_seed("EthCrc32 random")
    cocotb.start_soon(Clock(dut.i_clk, CLOCK_NS, unit="ns").start())
    for name in WIDE_INPUTS:
        getattr(dut, name).value = 0
    await reset_edges(dut, 1)
    await Timer(1, unit="ns")
    for _ in range(RANDOM_MESSAGES):
        data = rng.randbytes(rng.randint(1, MAX_RANDOM_LENGTH))
        await clear(dut)
        await absorb(dut, data)
        check_equal(int(dut.o_crc.value) ^ FINAL_XOR, zlib.crc32(data))
        await absorb(dut, fcs(data))
        check_equal(int(dut.o_crc.value), RESIDUE)
