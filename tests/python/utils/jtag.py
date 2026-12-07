"""O clock de varredura de uma instância Virtual JTAG, no testbench."""

from cocotb.triggers import Timer

from tests.python.utils.dut import JtagDut, JtagScanDut

HALF_TCK_NS = 40


async def tck(dut: JtagDut, state: str = "", ir: int | None = None) -> None:
    """Dá um pulso de TCK em um estado de varredura.

    Parameters
    ----------
    dut : JtagDut
        O projeto sob teste.
    state : str
        Um entre cdr, sdr, udr, ou vazio para nenhum.
    ir : int | None
        Uma instrução a carregar pelo estado update-IR.
    """
    if ir is not None:
        dut.i_ir_in.value = ir
    dut.i_state_cdr.value = int(state == "cdr")
    dut.i_state_sdr.value = int(state == "sdr")
    dut.i_state_udr.value = int(state == "udr")
    dut.i_state_uir.value = int(ir is not None)
    dut.i_tck.value = 0
    await Timer(HALF_TCK_NS, unit="ns")
    dut.i_tck.value = 1
    await Timer(HALF_TCK_NS, unit="ns")
    dut.i_tck.value = 0
    dut.i_state_cdr.value = 0
    dut.i_state_sdr.value = 0
    dut.i_state_udr.value = 0
    dut.i_state_uir.value = 0


async def scan(dut: JtagScanDut, word: int, bits: int) -> int:
    """Desloca um registrador de dados, da captura à atualização.

    Parameters
    ----------
    dut : JtagScanDut
        O projeto sob teste.
    word : int
        Os bits deslocados para dentro, o menos significativo primeiro.
    bits : int
        Comprimento do registrador em bits.

    Returns
    -------
    int
        Os bits deslocados para fora, o primeiro no menos significativo.
    """
    await tck(dut, "cdr")
    out = 0
    for i in range(bits):
        dut.i_tdi.value = (word >> i) & 1
        await Timer(1, unit="ns")
        out |= int(dut.o_tdo.value) << i
        await tck(dut, "sdr")
    await tck(dut, "udr")
    return out
