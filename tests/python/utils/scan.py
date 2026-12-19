"""Varredura dos registradores do DTM pelos sinais que o TAP daria."""

from cocotb.triggers import Timer

from tests.python.utils.debug_dut import ScanDut

HALF_TCK_NS = 40


async def pulse(dut: ScanDut, state: str = "") -> None:
    """Dá um pulso de TCK num estado de varredura.

    Parameters
    ----------
    dut : ScanDut
        O projeto.
    state : str, optional
        capture, shift, update ou vazio.
    """
    dut.i_capture.value = int(state == "capture")
    dut.i_shift.value = int(state == "shift")
    dut.i_update.value = int(state == "update")
    await Timer(HALF_TCK_NS, unit="ns")
    dut.i_tck.value = 1
    await Timer(HALF_TCK_NS, unit="ns")
    dut.i_tck.value = 0


async def reset(dut: ScanDut) -> None:
    """Zera os sinais e aplica o reset de teste.

    Parameters
    ----------
    dut : ScanDut
        O projeto.
    """
    dut.i_tck.value = 0
    dut.i_tdi.value = 0
    dut.i_ir.value = 0
    dut.i_trst_n.value = 0
    await pulse(dut)
    dut.i_trst_n.value = 1


async def scan(dut: ScanDut, ir: int, value: int, bits: int) -> int:
    """Captura, desloca e atualiza um registrador.

    Parameters
    ----------
    dut : ScanDut
        O projeto.
    ir : int
        A instrução carregada.
    value : int
        O que entra, o menos significativo primeiro.
    bits : int
        Comprimento do registrador.

    Returns
    -------
    int
        O valor capturado.
    """
    dut.i_ir.value = ir
    await pulse(dut, "capture")
    out = 0
    for i in range(bits):
        dut.i_tdi.value = (value >> i) & 1
        await Timer(1, unit="ns")
        out |= int(dut.o_tdo.value) << i
        await pulse(dut, "shift")
    await pulse(dut, "update")
    return out
