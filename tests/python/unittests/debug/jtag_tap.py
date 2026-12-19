"""Testa o TAP: estados, instrução, TDO e os dois resets."""

import cocotb
from cocotb.triggers import Timer

from tests.python.utils.check import check
from tests.python.utils.debug_dut import JtagTapDut
from tests.python.utils.jtag_tap import IR_DMI, IR_IDCODE, Tap


@cocotb.test()
async def states_and_instruction(dut: JtagTapDut) -> None:
    """Capture, Shift, Update, a instrução e o TDO dos dados."""
    dut.i_dr_tdo.value = 1
    tap = Tap(dut)
    await tap.reset()
    check(dut.o_ir.value == IR_IDCODE, "IDCODE out of reset")
    check(await tap.ir(IR_DMI) == 1, "Capture-IR")
    check(dut.o_ir.value == IR_DMI, "instruction loaded")
    for tms in (1, 0):
        await tap.clock(tms)
    check(dut.o_capture.value == 1, "Capture-DR")
    await tap.clock(0)
    check(dut.o_shift.value == 1, "Shift-DR")
    check(await tap.clock(0) == 1, "TDO follows the data register")
    # Exit1-DR, Pause-DR, Exit2-DR, Shift-DR, Exit1-DR e Update-DR.
    for tms in (1, 0, 1, 0, 1, 1):
        await tap.clock(tms)
    check(dut.o_update.value == 1, "Update-DR")
    for _ in range(5):
        await tap.clock(1)
    await tap.clock(0)
    check(dut.o_ir.value == IR_IDCODE, "reset by TMS")
    await tap.ir(IR_DMI)
    dut.i_trst_n.value = 0
    await Timer(1, unit="ns")
    check(dut.o_ir.value == IR_IDCODE, "reset by TRST")
