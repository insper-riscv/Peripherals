"""Testa a ordem das instruções de um comando abstrato."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

from tests.python.utils.check import check
from tests.python.utils.debug_dut import DmAbstractDut

CSRW_DATA_X9 = 0x7B449073
CSRR_X9_DATA = 0x7B4024F3
EBREAK = 0x00100073
NOP = 0x00000013


async def run(dut: DmAbstractDut, *, fail_at: int = -1) -> list[int]:
    """Dá um comando e responde como um hart sempre pronto.

    Parameters
    ----------
    dut : DmAbstractDut
        O sequenciador.
    fail_at : int, optional
        Índice da instrução que termina em exceção.

    Returns
    -------
    list of int
        As instruções entregues.
    """
    dut.i_start.value = 1
    await FallingEdge(dut.i_clk)
    dut.i_start.value = 0
    issued: list[int] = []
    while dut.o_busy.value:
        if dut.o_instr_valid.value:
            issued.append(int(dut.o_instr.value))
            await FallingEdge(dut.i_clk)
            dut.i_instr_done.value = 1
            dut.i_instr_err.value = int(len(issued) - 1 == fail_at)
            await FallingEdge(dut.i_clk)
            dut.i_instr_done.value = 0
        else:
            await FallingEdge(dut.i_clk)
    return issued


@cocotb.test()
async def order_and_errors(dut: DmAbstractDut) -> None:
    """Registrador primeiro, buffer até o ebreak, e a exceção."""
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    words = [NOP, EBREAK, NOP, NOP, NOP, NOP, NOP, NOP]
    for index, word in enumerate(words):
        dut.i_progbuf[index].value = word
    idle = (
        (dut.i_start, 0),
        (dut.i_instr_ready, 1),
        (dut.i_instr_done, 0),
        (dut.i_instr_err, 0),
        (dut.i_rst, 1),
    )
    for signal, level in idle:
        signal.value = level
    dut.i_regno.value = 9
    await ClockCycles(dut.i_clk, 3)
    await FallingEdge(dut.i_clk)
    dut.i_rst.value = 0
    dut.i_transfer.value = 1
    dut.i_write.value = 0
    dut.i_postexec.value = 1
    issued = await run(dut)
    check(issued == [CSRW_DATA_X9, NOP, EBREAK], f"read: {issued}")
    dut.i_write.value = 1
    dut.i_postexec.value = 0
    check(await run(dut) == [CSRR_X9_DATA], "write")
    dut.i_postexec.value = 1
    issued = await run(dut, fail_at=1)
    check(issued == [CSRR_X9_DATA, NOP], f"stops at the error: {issued}")
    check(dut.o_busy.value == 0, "idle after the error")
