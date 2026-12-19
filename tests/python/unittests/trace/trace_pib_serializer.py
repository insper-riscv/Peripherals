"""O serializador sozinho: tempo base, pinos parados e um byte."""

import itertools

import cocotb

from tests.python.unittests.trace.dut import SerializerDut
from tests.python.unittests.trace.probe import Probe
from tests.python.unittests.trace.stream import idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

PARALLEL_4 = 10
DIVIDER = 4


async def start(dut: SerializerDut, mode: int) -> Probe:
    """Reinicie com o modo e o divisor."""
    idle(dut.i_trace)
    dut.i_mode.value = mode
    dut.i_clk_center.value = 0
    dut.i_calibrate.value = 0
    dut.i_divider.value = DIVIDER
    await bus.hold_reset(dut)
    probe = Probe(dut)
    probe.start()
    return probe


@cocotb.test()
async def test_clock_follows_the_divider(dut: SerializerDut) -> None:
    """TRC_CLK muda a cada divisor mais um ciclos."""
    probe = await start(dut, PARALLEL_4)
    await bus.cycles(dut, 60)
    clock = [c for c, _ in probe.samples]
    edges = [i for i in range(1, len(clock)) if clock[i] != clock[i - 1]]
    gaps = {b - a for a, b in itertools.pairwise(edges)}
    check(gaps == {DIVIDER + 1}, f"{gaps}")


@cocotb.test()
async def test_off_mode_takes_nothing(dut: SerializerDut) -> None:
    """Com o modo desligado os pinos ficam parados."""
    probe = await start(dut, 0)
    dut.i_trace.valid.value = 1
    dut.i_trace.last.value = 1
    await bus.cycles(dut, 40)
    check_equal(int(dut.o_trace_ready.value), 0)
    check(set(probe.samples) == {(0, 0)}, f"{set(probe.samples)}")


@cocotb.test()
async def test_packet_keeps_it_busy(dut: SerializerDut) -> None:
    """o_busy sobe com o pacote e desce depois do último símbolo."""
    await start(dut, PARALLEL_4)
    await send(dut, dut.i_trace, dut.o_trace_ready, b"\x03abc")
    check_equal(int(dut.o_busy.value), 1)
    await bus.cycles(dut, 80)
    check_equal(int(dut.o_busy.value), 0)
