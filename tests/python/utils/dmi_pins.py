"""O lado da DMI do Debug Module, sem o DTM."""

from cocotb.triggers import FallingEdge

from tests.python.utils.debug_dut import DebugModuleDut


async def dmi(
    dut: DebugModuleDut, address: int, data: int = 0, *, write: bool = False
) -> int:
    """Faz um acesso de um ciclo à DMI.

    Parameters
    ----------
    dut : DebugModuleDut
        O Debug Module.
    address : int
        Endereço.
    data : int, optional
        Dado de escrita.
    write : bool, optional
        O acesso é uma escrita.

    Returns
    -------
    int
        O valor lido no endereço.
    """
    await FallingEdge(dut.i_clk)
    dut.i_dmi_addr.value = address
    dut.i_dmi_wdata.value = data
    dut.i_dmi_write.value = int(write)
    dut.i_dmi_valid.value = 1
    await FallingEdge(dut.i_clk)
    value = int(dut.o_dmi_rdata.value)
    dut.i_dmi_valid.value = 0
    return value
