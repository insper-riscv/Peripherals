"""Transmissor MAC: preâmbulo, SFD, preenchimento, FCS e intervalo."""

import cocotb

from tests.python.unittests.checks import check_equal, check_true
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH import driver
from tests.python.unittests.ETH import registers as reg
from tests.python.unittests.ETH.model import (
    GAP_NIBBLES,
    MIN_PAYLOAD,
    TxMonitor,
    fcs,
)
from tests.python.utils import bus
from tests.python.utils.rng import seeded

LONG_LENGTH = 301
SHORT_LENGTH = 20
MAX_LENGTH = 2048


def make_frame(length: int, seed: int) -> bytes:
    """Monta um quadro com conteúdo pseudoaleatório.

    Parameters
    ----------
    length : int
        Tamanho do quadro em bytes.
    seed : int
        Semente do conteúdo.

    Returns
    -------
    bytes
        O quadro.
    """
    return seeded(seed).randbytes(length)


@cocotb.test()
async def test_long_frame(dut: Dut) -> None:
    """Um quadro de 301 bytes sai com o FCS correto."""
    await driver.start(dut)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    frame = make_frame(LONG_LENGTH, 1)
    await driver.send_frame(dut, frame)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    check_equal(len(monitor.frames), 1)
    check_equal(monitor.decode(0), frame + fcs(frame))
    check_equal(await bus.read(dut, reg.CNT_TX), 1)
    check_equal(await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_TX_DONE, 2)


@cocotb.test()
async def test_padding(dut: Dut) -> None:
    """Um quadro curto é preenchido com zeros até 60 bytes."""
    await driver.start(dut)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    frame = make_frame(SHORT_LENGTH, 2)
    await driver.send_frame(dut, frame)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    padded = frame + bytes(MIN_PAYLOAD - SHORT_LENGTH)
    check_equal(monitor.decode(0), padded + fcs(padded))


@cocotb.test()
async def test_back_to_back_gap(dut: Dut) -> None:
    """Dois quadros seguidos saem com ao menos 96 bits de intervalo."""
    await driver.start(dut)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    for seed in (3, 4):
        frame = make_frame(64 + seed, seed)
        await driver.send_frame(dut, frame)
        await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
        check_equal(
            monitor.decode(len(monitor.frames) - 1), frame + fcs(frame)
        )
    gap = monitor.starts[1] - monitor.ends[0]
    check_true(gap >= GAP_NIBBLES, f"gap of {gap} nibbles")
    check_equal(await bus.read(dut, reg.CNT_TX), 2)


@cocotb.test()
async def test_slow_clock(dut: Dut) -> None:
    """O mesmo quadro sai no relógio de 10 Mbit/s de 2,5 MHz."""
    await driver.start(dut, tx_ns=driver.MII_10_NS)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    frame = make_frame(70, 5)
    await driver.send_frame(dut, frame)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    check_equal(monitor.decode(0), frame + fcs(frame))


@cocotb.test()
async def test_bad_start(dut: Dut) -> None:
    """Um início com tamanho zero, ou ocupado, levanta o erro."""
    await driver.start(dut)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    await bus.write(dut, reg.TX_CMD, reg.TX_START)
    check_equal(await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_ERROR, 4)
    await driver.settle(dut, 5)
    check_equal(len(monitor.frames), 0)
    frame = make_frame(100, 6)
    await driver.send_frame(dut, frame)
    await bus.write(dut, reg.IRQ_STATUS, reg.IRQ_ERROR)
    await bus.write(dut, reg.TX_CMD, reg.TX_START)
    check_equal(await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_ERROR, 4)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    check_equal(len(monitor.frames), 1)


@cocotb.test()
async def test_largest_frame(dut: Dut) -> None:
    """Um quadro que enche o buffer de 2 KiB sai inteiro."""
    await driver.start(dut)
    await driver.configure(dut)
    monitor = TxMonitor(dut)
    frame = make_frame(MAX_LENGTH, 7)
    await driver.send_frame(dut, frame)
    await driver.wait_status(dut, reg.STATUS_TX_BUSY, 0)
    check_equal(monitor.decode(0), frame + fcs(frame))
