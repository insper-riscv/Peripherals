"""Testa o DTM ligado ao Debug Module pelos sinais de varredura."""

import cocotb
from cocotb.clock import Clock

from tests.python.utils.check import check
from tests.python.utils.debug_dut import DebugScanDut
from tests.python.utils.debug_hart import release
from tests.python.utils.jtag_tap import (
    DMI_BITS,
    IR_DMI,
    OP_READ,
    OP_WRITE,
)
from tests.python.utils.scan import pulse, reset, scan

DMCONTROL = 0x10
DMSTATUS = 0x11
ALLHALTED = 1 << 9


@cocotb.test()
async def halt_through_the_scan(dut: DebugScanDut) -> None:
    """Ativa o Debug Module, para o hart e lê dmstatus."""
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    await reset(dut)
    hart = await release(dut)
    for data in (1, 1 << 31 | 1):
        word = DMCONTROL << 34 | data << 2 | OP_WRITE
        await scan(dut, IR_DMI, word, DMI_BITS)
        for _ in range(3):
            await pulse(dut)
    await scan(dut, IR_DMI, DMSTATUS << 34 | OP_READ, DMI_BITS)
    for _ in range(3):
        await pulse(dut)
    captured = await scan(dut, IR_DMI, 0, DMI_BITS)
    check((captured >> 2) & ALLHALTED != 0, f"halted: {captured:#x}")
    check(hart.halted, "the hart saw haltreq")
