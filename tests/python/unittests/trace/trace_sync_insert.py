"""A sequência de sincronização entra no intervalo pedido."""

import itertools

import cocotb

from tests.python.unittests.trace.dut import SyncDut
from tests.python.unittests.trace.packets import (
    SYNC_NULLS,
    etrace_packet,
    has_sync,
    payload,
    split_etrace,
)
from tests.python.unittests.trace.stream import Consumer, idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

INTERVAL = 512  # Bytes com i_interval em 1
PACKETS = 80
PACKET_BYTES = 15
# Pacotes entre duas sequências: os que somam o intervalo.
PER_SYNC = -(-INTERVAL // PACKET_BYTES)


async def run(dut: SyncDut, interval: int, pause: float) -> bytes:
    """Envie PACKETS pacotes e devolva os bytes da saída."""
    idle(dut.i_trace)
    dut.i_interval.value = interval
    dut.i_trace_ready.value = 0
    await bus.hold_reset(dut)
    out = Consumer(dut, dut.o_trace, dut.i_trace_ready, pause)
    out.start()
    for i in range(PACKETS):
        packet = etrace_packet(payload(14, i))
        await send(dut, dut.i_trace, dut.o_trace_ready, packet)
    await bus.cycles(dut, 40)
    return out.bytes_seen()


@cocotb.test()
async def test_sync_first_and_then_every_interval(dut: SyncDut) -> None:
    """Há uma sequência antes do primeiro pacote e a cada 512 bytes."""
    data = await run(dut, 1, 0.3)
    found = split_etrace(data)
    check_equal(len(found), PACKETS)
    synced = [index for index, _ in found if has_sync(data, index)]
    check(synced[0] == SYNC_NULLS + 1, f"{synced}")
    check_equal(len(synced), 1 + (PACKETS - 1) // PER_SYNC)
    for before, after in itertools.pairwise(synced):
        check(after - before >= INTERVAL, f"{synced}")


@cocotb.test()
async def test_zero_interval_leaves_the_stream(dut: SyncDut) -> None:
    """Com o intervalo em zero nada é inserido."""
    data = await run(dut, 0, 0.0)
    check_equal(len(data), PACKETS * PACKET_BYTES)
