"""A porta só liga e desliga o fluxo entre dois pacotes."""

import cocotb

from tests.python.unittests.trace.dut import GateDut
from tests.python.unittests.trace.packets import payload
from tests.python.unittests.trace.stream import Consumer, idle, send
from tests.python.utils import bus
from tests.python.utils.check import check


async def start(dut: GateDut, pause: float = 0.0) -> Consumer:
    """Reinicie e ligue o consumidor."""
    idle(dut.i_trace)
    dut.i_open.value = 1
    dut.i_trace_ready.value = 0
    await bus.hold_reset(dut)
    out = Consumer(dut, dut.o_trace, dut.i_trace_ready, pause)
    out.start()
    return out


@cocotb.test()
async def test_open_passes_and_closed_drops(dut: GateDut) -> None:
    """Aberta passa, fechada consome e descarta."""
    out = await start(dut, 0.4)
    first, second, third = (payload(n, n) for n in (9, 6, 11))
    await send(dut, dut.i_trace, dut.o_trace_ready, first)
    dut.i_open.value = 0
    await send(dut, dut.i_trace, dut.o_trace_ready, second)
    dut.i_open.value = 1
    await send(dut, dut.i_trace, dut.o_trace_ready, third)
    await bus.cycles(dut, 4)
    check(out.packets == [first, third], f"{out.packets}")


@cocotb.test()
async def test_change_waits_for_the_packet_end(dut: GateDut) -> None:
    """Fechar no meio de um pacote não o corta."""
    out = await start(dut)
    packet = payload(12, 3)
    task = cocotb.start_soon(send(dut, dut.i_trace, dut.o_trace_ready, packet))
    await bus.cycles(dut, 2)  # A primeira transferência já passou
    dut.i_open.value = 0
    check(int(dut.o_busy.value) == 1, "um pacote está pela metade")
    await task
    await bus.cycles(dut, 2)
    check(out.packets == [packet], f"{out.packets}")
    check(int(dut.o_busy.value) == 0, "o pacote acabou")
