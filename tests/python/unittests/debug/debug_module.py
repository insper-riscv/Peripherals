"""Testa o Debug Module direto pela DMI, contra o modelo de hart."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

from tests.python.utils.check import check
from tests.python.utils.debug_dut import DebugModuleDut
from tests.python.utils.debug_hart import release
from tests.python.utils.dmi_pins import dmi

DATA0 = 0x04
DMCONTROL = 0x10
ABSTRACTCS = 0x16
COMMAND = 0x17
AUTHDATA = 0x30
TRANSFER_X5 = 0x00221005
WRITE_X5 = 0x00231005


@cocotb.test()
async def command_and_errors(dut: DebugModuleDut) -> None:
    """Parada, escrita e leitura de x5 e o erro de hart rodando."""
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    dut.i_dmi_valid.value = 0
    hart = await release(dut)
    await dmi(dut, DMCONTROL, 1, write=True)
    await dmi(dut, COMMAND, TRANSFER_X5, write=True)
    value = await dmi(dut, ABSTRACTCS)
    check((value >> 8) & 7 == 4, f"running hart: {value:#x}")
    await dmi(dut, ABSTRACTCS, 7 << 8, write=True)
    await dmi(dut, DMCONTROL, 1 << 31 | 1, write=True)
    await ClockCycles(dut.i_clk, 8)
    await dmi(dut, DATA0, 0x5A5A0005, write=True)
    await dmi(dut, COMMAND, WRITE_X5, write=True)
    await ClockCycles(dut.i_clk, 8)
    check(hart.regs[5] == 0x5A5A0005, f"x5: {hart.regs[5]:#x}")
    await dmi(dut, DATA0, 0, write=True)
    await dmi(dut, COMMAND, TRANSFER_X5, write=True)
    await ClockCycles(dut.i_clk, 8)
    check(await dmi(dut, DATA0) == 0x5A5A0005, "read back")
    check(await dmi(dut, AUTHDATA) == 0, "no authentication")
