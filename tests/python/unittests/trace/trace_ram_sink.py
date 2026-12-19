"""O destino em RAM guarda o fluxo e o entrega por trRamData.

A leitura segue a ordem do riscv-tools: ponteiro de escrita, volta e
palavras a partir do mais antigo. A RAM do teste tem 64 bytes.
"""

import cocotb

from tests.python.unittests.trace.dut import SinkDut
from tests.python.unittests.trace.packets import (
    etrace_packet,
    etrace_packets,
    has_sync,
    payload,
)
from tests.python.unittests.trace.stream import idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

CONTROL, IMPL = 0, 1
LIMIT, WP, RP, DATA = 0x18 // 4, 0x20 // 4, 0x28 // 4, 0x40 // 4
ACTIVE, ENABLE, EMPTY, STOP_ON_WRAP = 1, 2, 8, 0x100
ASYNC_DEFAULT = 1 << 12
SIZE = 64


async def start(dut: SinkDut) -> None:
    """Reinicie, ligue o componente e o destino."""
    idle(dut.i_trace)
    await bus.reset(dut)
    await bus.write(dut, CONTROL, ACTIVE)


async def capture(dut: SinkDut, packets: list[bytes]) -> None:
    """Envie os pacotes ao destino."""
    for packet in packets:
        await send(dut, dut.i_trace, dut.o_trace_ready, packet)


async def collect(dut: SinkDut) -> tuple[bytes, bool]:
    """Desligue e leia o trace, como o riscv-tools."""
    control = await bus.read(dut, CONTROL)
    await bus.write(dut, CONTROL, control & ~ENABLE)
    await bus.cycles(dut, 40)
    check(await bus.read(dut, CONTROL) & EMPTY != 0, "not empty")
    pointer = await bus.read(dut, WP)
    wrapped = bool(pointer & 1)
    write = pointer & ~3
    spans = [(write, SIZE), (0, write)] if wrapped else [(0, write)]
    data = bytearray()
    for first, end in spans:
        await bus.write(dut, RP, first)
        for _ in range(first, end, 4):
            word = await bus.read(dut, DATA)
            data += word.to_bytes(4, "little")
    return bytes(data), wrapped


@cocotb.test()
async def test_registers(dut: SinkDut) -> None:
    """Cheque implementação, limite e o estado depois de ligar."""
    idle(dut.i_trace)
    await bus.reset(dut)
    check_equal(await bus.read(dut, CONTROL), EMPTY | ASYNC_DEFAULT)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    check_equal(await bus.read(dut, CONTROL), ACTIVE | EMPTY | ASYNC_DEFAULT)
    check_equal(await bus.read(dut, IMPL), 0x1901)
    check_equal(await bus.read(dut, LIMIT), SIZE - 4)
    await bus.write(dut, CONTROL, ACTIVE)
    check_equal(await bus.read(dut, CONTROL), ACTIVE | EMPTY | ASYNC_DEFAULT)
    await bus.write(dut, CONTROL, 0)
    check_equal(await bus.read(dut, CONTROL), EMPTY | ASYNC_DEFAULT)


@cocotb.test()
async def test_packets_are_stored_after_a_sync(dut: SinkDut) -> None:
    """O conteúdo tem a sincronização, os pacotes e o enchimento."""
    await start(dut)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    packets = [etrace_packet(payload(n, n)) for n in (5, 9)]
    await capture(dut, packets)
    data, wrapped = await collect(dut)
    check(not wrapped, "no wrap expected")
    check_equal(len(data), 48)  # 32 de sincronização e 16 de pacotes
    check(has_sync(data, 32), data.hex())
    check(etrace_packets(data) == packets, data.hex())


@cocotb.test()
async def test_wrap_keeps_the_newest_bytes(dut: SinkDut) -> None:
    """Depois da volta ficam os bytes mais novos, em ordem."""
    await start(dut)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    packets = [etrace_packet(payload(7, 4 * i)) for i in range(20)]
    await capture(dut, packets)
    data, wrapped = await collect(dut)
    check(wrapped, "wrap expected")
    check_equal(len(data), SIZE)
    sent = b"".join(packets)
    check_equal(
        int.from_bytes(data, "big"), int.from_bytes(sent[-SIZE:], "big")
    )


@cocotb.test()
async def test_stop_on_wrap_keeps_the_oldest_bytes(dut: SinkDut) -> None:
    """Com trRamStopOnWrap o destino para com a RAM cheia."""
    await start(dut)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE | STOP_ON_WRAP)
    packets = [etrace_packet(payload(7, 4 * i)) for i in range(20)]
    await capture(dut, packets)
    check(await bus.read(dut, CONTROL) & ENABLE == 0, "still enabled")
    data, wrapped = await collect(dut)
    check(wrapped, "wrap expected")
    check(has_sync(data, 32), data.hex())
    check(etrace_packets(data)[:3] == packets[:3], data.hex())


@cocotb.test()
async def test_disabled_sink_drops_and_does_not_stall(dut: SinkDut) -> None:
    """Desligado, o fluxo é consumido e nada é gravado."""
    await start(dut)
    await capture(dut, [etrace_packet(payload(20, 1))] * 3)
    check_equal(await bus.read(dut, WP), 0)
    check_equal(await bus.read(dut, CONTROL), ACTIVE | EMPTY | ASYNC_DEFAULT)
