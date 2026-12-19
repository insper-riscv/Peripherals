"""Testa a travessia da DMI com clocks sem relação de fase."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge

from tests.python.utils.check import check
from tests.python.utils.debug_dut import DmiCdcDut


@cocotb.test()
async def request_and_response(dut: DmiCdcDut) -> None:
    """Cada pedido vira um pulso no sistema e a resposta volta."""
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    cocotb.start_soon(Clock(dut.i_tck, 34, unit="ns").start())
    dut.i_req.value = 0
    dut.i_trst_n.value = 0
    dut.i_rst.value = 1
    await ClockCycles(dut.i_clk, 4)
    dut.i_trst_n.value = 1
    dut.i_rst.value = 0
    for turn in range(4):
        await RisingEdge(dut.i_tck)
        dut.i_req_addr.value = 0x10 + turn
        dut.i_req_wdata.value = 0x1000 + turn
        dut.i_req_write.value = turn & 1
        dut.i_dmi_rdata.value = 0xAB00 + turn
        dut.i_req.value = 1
        await RisingEdge(dut.i_tck)
        dut.i_req.value = 0
        await RisingEdge(dut.o_dmi_valid)
        check(dut.o_dmi_addr.value == 0x10 + turn, "address")
        check(dut.o_dmi_wdata.value == 0x1000 + turn, "data")
        check(dut.o_dmi_write.value == turn & 1, "direction")
        check(dut.o_busy.value == 1, "busy while crossing")
        await ClockCycles(dut.i_tck, 4)
        check(dut.o_busy.value == 0, "done")
        check(dut.o_rdata.value == 0xAB00 + turn, "response")
