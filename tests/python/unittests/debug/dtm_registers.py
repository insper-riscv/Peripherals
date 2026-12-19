"""Testa os registradores IDCODE, dtmcs, dmi e BYPASS do DTM."""

import cocotb

from tests.python.utils.check import check
from tests.python.utils.debug_dut import DtmRegistersDut
from tests.python.utils.jtag_tap import (
    DMI_BITS,
    DMIRESET,
    IR_BYPASS,
    IR_DMI,
    IR_DTMCS,
    IR_IDCODE,
    OP_WRITE,
    STAT_BUSY,
)
from tests.python.utils.scan import reset, scan


@cocotb.test()
async def registers(dut: DtmRegistersDut) -> None:
    """Valores capturados, o pedido à DMI e o estado ocupado."""
    dut.i_busy.value = 0
    dut.i_rdata.value = 0xCAFE0001
    await reset(dut)
    check(await scan(dut, IR_IDCODE, 0, 32) == 0x10000001, "IDCODE")
    check(await scan(dut, IR_DTMCS, 0, 32) == 0x1071, "dtmcs")
    check(await scan(dut, IR_BYPASS, 0b101, 4) == 0b1010, "BYPASS")
    word = 0x17 << 34 | 0x12345678 << 2 | OP_WRITE
    captured = await scan(dut, IR_DMI, word, DMI_BITS)
    check((captured >> 2) & 0xFFFFFFFF == 0xCAFE0001, "response data")
    check(dut.o_req_addr.value == 0x17, "address")
    check(dut.o_req_wdata.value == 0x12345678, "data")
    check(dut.o_req_write.value == 1, "write")
    captured = await scan(dut, IR_DMI, 0, DMI_BITS)
    check(captured >> 34 == 0x17, "last address")
    dut.i_busy.value = 1
    captured = await scan(dut, IR_DMI, word, DMI_BITS)
    check(captured & 3 == STAT_BUSY, "busy")
    dut.i_busy.value = 0
    captured = await scan(dut, IR_DMI, 0, DMI_BITS)
    check(captured & 3 == STAT_BUSY, "busy is sticky")
    await scan(dut, IR_DTMCS, DMIRESET, 32)
    captured = await scan(dut, IR_DMI, 0, DMI_BITS)
    check(captured & 3 == 0, "cleared by dmireset")
