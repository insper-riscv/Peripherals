"""A fila só oferece um pacote inteiro, ou quando enche."""

import cocotb

from tests.python.unittests.trace.dut import FifoDut
from tests.python.unittests.trace.packets import payload
from tests.python.unittests.trace.stream import Consumer, idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

DEPTH_BYTES = 64


async def start(dut: FifoDut) -> None:
    """Reinicie a fila."""
    idle(dut.i_trace)
    dut.i_trace_ready.value = 0
    await bus.hold_reset(dut)


@cocotb.test()
async def test_packet_waits_until_complete(dut: FifoDut) -> None:
    """Meio pacote não sai."""
    await start(dut)
    packet = payload(12, 1)
    dut.i_trace.valid.value = 1
    dut.i_trace.bytes.value = 3
    dut.i_trace.data.value = int.from_bytes(packet[:4], "little")
    await bus.cycles(dut, 1)
    idle(dut.i_trace)
    await bus.cycles(dut, 3)
    check_equal(int(dut.o_trace.valid.value), 0)
    check_equal(int(dut.o_empty.value), 0)


@cocotb.test()
async def test_packets_come_out_in_order(dut: FifoDut) -> None:
    """Pacotes maiores que a fila também atravessam."""
    await start(dut)
    out = Consumer(dut, dut.o_trace, dut.i_trace_ready, 0.5)
    out.start()
    packets = [payload(n, n) for n in (3, 40, DEPTH_BYTES + 20, 8)]
    for packet in packets:
        await send(dut, dut.i_trace, dut.o_trace_ready, packet)
    await bus.cycles(dut, 80)
    check(out.packets == packets, f"{out.packets}")
    check_equal(int(dut.o_empty.value), 1)
