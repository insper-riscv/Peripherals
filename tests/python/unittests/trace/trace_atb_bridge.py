"""A ponte leva cada transferência ao ATB com o identificador."""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.trace.dut import AtbDut
from tests.python.unittests.trace.packets import (
    etrace_packet,
    has_sync,
    payload,
)
from tests.python.unittests.trace.stream import idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

CONTROL, IMPL = 0, 1
ACTIVE, ENABLE, EMPTY = 1, 2, 8
ID_LSB = 8


async def monitor(dut: AtbDut, seen: bytearray, ids: list[int]) -> None:
    """Junte o que o ATB aceita."""
    while True:
        await RisingEdge(dut.i_clk)
        await Timer(7, unit="ns")
        if int(dut.o_atvalid.value) == 1 and int(dut.i_atready.value) == 1:
            count = int(dut.o_atbytes.value) + 1
            word = int(dut.o_atdata.value).to_bytes(4, "little")
            seen.extend(word[:count])
            ids.append(int(dut.o_atid.value))


async def start(dut: AtbDut) -> tuple[bytearray, list[int]]:
    """Reinicie, ligue a ponte e o monitor."""
    idle(dut.i_trace)
    dut.i_atready.value = 1
    dut.i_afvalid.value = 0
    await bus.reset(dut)
    seen, ids = bytearray(), list[int]()
    cocotb.start_soon(monitor(dut, seen, ids))
    await bus.write(dut, CONTROL, ACTIVE)
    return seen, ids


@cocotb.test()
async def test_registers_refuse_reserved_ids(dut: AtbDut) -> None:
    """Os identificadores reservados não entram."""
    await start(dut)
    check_equal(await bus.read(dut, IMPL), 0xE01)
    for wanted, kept in ((0x23, 0x23), (0, 0x23), (0x70, 0x23)):
        await bus.write(dut, CONTROL, ACTIVE | (wanted << ID_LSB))
        value = await bus.read(dut, CONTROL)
        check_equal(value, ACTIVE | EMPTY | (kept << ID_LSB))


@cocotb.test()
async def test_transfers_reach_the_atb(dut: AtbDut) -> None:
    """Ligada passa tudo; desligada descarta."""
    seen, ids = await start(dut)
    first = etrace_packet(payload(10, 1))
    await send(dut, dut.i_trace, dut.o_trace_ready, first)
    check_equal(len(seen), 0)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE | (0x11 << ID_LSB))
    await send(dut, dut.i_trace, dut.o_trace_ready, first)
    await bus.cycles(dut, 2)
    check(bytes(seen) == first, seen.hex())
    check(set(ids) == {0x11}, f"{ids}")
    dut.i_afvalid.value = 1
    await bus.cycles(dut, 1)
    check_equal(int(dut.o_afready.value), 1)


@cocotb.test()
async def test_backpressure_and_sync(dut: AtbDut) -> None:
    """Sem ATREADY o produtor espera; com AsyncFreq há sincronização."""
    seen, _ = await start(dut)
    await bus.write(dut, IMPL, 1 << 12)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE)
    dut.i_atready.value = 0
    packet = etrace_packet(payload(10, 2))
    task = cocotb.start_soon(send(dut, dut.i_trace, dut.o_trace_ready, packet))
    await bus.cycles(dut, 10)
    check_equal(len(seen), 0)
    dut.i_atready.value = 1
    await task
    await bus.cycles(dut, 2)
    check(has_sync(bytes(seen), 32), seen.hex())
    check(bytes(seen[32:]) == packet, seen.hex())
