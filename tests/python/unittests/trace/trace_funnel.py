"""Duas fontes saem separadas pela identificação do hart (P1.18)."""

import cocotb

from tests.python.unittests.trace.dut import FunnelDut
from tests.python.unittests.trace.packets import etrace_packet, payload
from tests.python.unittests.trace.stream import Consumer, idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

CONTROL, IMPL, DIS_INPUT = 0, 1, 2
ACTIVE, ENABLE, EMPTY = 1, 2, 8
SOURCES = 2
PACKETS = 30


async def start(dut: FunnelDut, pause: float) -> Consumer:
    """Reinicie, ligue o funil e o consumidor."""
    for port in (dut.i_trace_0, dut.i_trace_1):
        idle(port)
    dut.i_trace_ready.value = 0
    await bus.reset(dut)
    out = Consumer(dut, dut.o_trace, dut.i_trace_ready, pause)
    out.start()
    await bus.write(dut, CONTROL, ACTIVE)
    return out


def packets_of(source: int) -> list[bytes]:
    """Os pacotes de uma fonte, com o srcID dela."""
    return [
        etrace_packet(payload(1 + (i % 13), 7 * i), source + 1)
        for i in range(PACKETS)
    ]


async def feed(dut: FunnelDut, source: int) -> None:
    """Envie os pacotes de uma fonte."""
    port = (dut.i_trace_0, dut.i_trace_1)[source]
    ready = (dut.o_trace_ready_0, dut.o_trace_ready_1)[source]
    for packet in packets_of(source):
        await send(dut, port, ready, packet)


async def feed_all(dut: FunnelDut) -> None:
    """Envie as duas fontes ao mesmo tempo."""
    tasks = [cocotb.start_soon(feed(dut, i)) for i in range(SOURCES)]
    for task in tasks:
        await task
    await bus.cycles(dut, 40)


@cocotb.test()
async def test_two_sources_stay_apart(dut: FunnelDut) -> None:
    """Cada fonte chega inteira, em ordem e com a sua identificação."""
    out = await start(dut, 0.3)
    check_equal(await bus.read(dut, IMPL), 0x801)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    await feed_all(dut)
    for source in range(SOURCES):
        got = [p for p in out.packets if p[1] == source + 1]
        check(got == packets_of(source), f"source {source}")
    order = [packet[1] for packet in out.packets]
    check(order.index(2) < PACKETS, "a source was starved")
    check_equal(await bus.read(dut, CONTROL), ACTIVE | ENABLE | EMPTY)


@cocotb.test()
async def test_disabled_input_is_read_and_discarded(dut: FunnelDut) -> None:
    """A entrada desligada é consumida e não sai."""
    out = await start(dut, 0.0)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    await bus.write(dut, DIS_INPUT, 0xFFFF)
    check_equal(await bus.read(dut, DIS_INPUT), 3)
    await bus.write(dut, DIS_INPUT, 2)
    await feed_all(dut)
    check(out.packets == packets_of(0), "only source 0")
