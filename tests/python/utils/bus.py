"""O protocolo de barramento dos periféricos, do lado do testbench.

Uma escrita é um ciclo com write=1: o registrador muda na borda do
clock. Uma leitura é um ciclo com read=1: data_out é amostrado antes da
borda. A leitura não tem efeito colateral; um status W1C é limpo por
uma escrita.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.utils.dut import (
    BusDut,
    ClockedDut,
    DecoderDut,
    ResettableDut,
)


def _set_read(dut: BusDut, value: int) -> None:
    """Aciona o strobe de leitura quando o periférico tem um.

    O CLINT não tem strobe de leitura, pois uma leitura não tem efeito
    colateral.

    Parameters
    ----------
    dut : BusDut
        O projeto sob teste.
    value : int
        Valor do strobe de leitura.
    """
    if hasattr(dut, "i_read"):
        dut.i_read.value = value


async def hold_reset(
    dut: ResettableDut, hold: int = 3, period_ns: int = 10
) -> None:
    """Inicia o clock, segura o reset por algumas bordas e o libera.

    Parameters
    ----------
    dut : ResettableDut
        O projeto sob teste.
    hold : int
        Número de bordas de clock em que o reset é mantido.
    period_ns : int
        Período do clock em nanossegundos.
    """
    cocotb.start_soon(Clock(dut.i_clk, period_ns, unit="ns").start())
    dut.i_rst.value = 1
    for _ in range(hold):
        await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_rst.value = 0


async def reset(dut: BusDut, hold: int = 3, period_ns: int = 10) -> None:
    """Inicia o clock e segura o clear por algumas bordas.

    Alguns registradores limpam na borda, então o clear é mantido por
    várias.

    Parameters
    ----------
    dut : BusDut
        O projeto sob teste.
    hold : int
        Número de bordas de clock em que o reset é mantido.
    period_ns : int
        Período do clock em nanossegundos.
    """
    set_inputs(dut, i_write=0, i_address=0, i_data_in=0)
    _set_read(dut, 0)
    await hold_reset(dut, hold, period_ns)
    await cycles(dut, 1)


def set_inputs(dut: ClockedDut, **values: int) -> None:
    """Aciona várias entradas do projeto de uma vez.

    Parameters
    ----------
    dut : ClockedDut
        O projeto sob teste.
    **values : int
        Valor de cada entrada, pelo nome da porta.
    """
    for name, value in values.items():
        getattr(dut, name).value = value


async def pulse(dut: ClockedDut, *names: str) -> None:
    """Levanta entradas por exatamente uma borda de clock.

    Parameters
    ----------
    dut : ClockedDut
        O projeto sob teste.
    *names : str
        Nomes das portas de entrada.
    """
    for name in names:
        getattr(dut, name).value = 1
    await cycles(dut, 1)
    for name in names:
        getattr(dut, name).value = 0


async def drive(
    dut: DecoderDut, address: int, write_strobe: int, read_strobe: int
) -> None:
    """Aciona as entradas de barramento de um decodificador.

    Parameters
    ----------
    dut : DecoderDut
        O projeto sob teste.
    address : int
        Endereço do registrador.
    write_strobe : int
        Valor do strobe de escrita.
    read_strobe : int
        Valor do strobe de leitura.
    """
    dut.i_address.value = address
    dut.i_write.value = write_strobe
    read_pin = getattr(dut, "i_read", None)
    if read_pin is not None:
        read_pin.value = read_strobe
    await Timer(1, unit="ns")


async def write(dut: BusDut, address: int, value: int) -> None:
    """Escreve um registrador em um ciclo.

    Parameters
    ----------
    dut : BusDut
        O projeto sob teste.
    address : int
        Endereço do registrador.
    value : int
        Valor a escrever.
    """
    dut.i_address.value = address
    dut.i_data_in.value = value
    dut.i_write.value = 1
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_write.value = 0


async def read(dut: BusDut, address: int) -> int:
    """Lê um registrador em um ciclo.

    Parameters
    ----------
    dut : BusDut
        O projeto sob teste.
    address : int
        Endereço do registrador.

    Returns
    -------
    int
        O valor amostrado antes da borda de clock.
    """
    dut.i_address.value = address
    _set_read(dut, 1)
    await Timer(1, unit="ns")
    value = int(dut.o_data_out.value)
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    _set_read(dut, 0)
    return value


async def read_clear(dut: BusDut, address: int) -> int:
    """Lê um registrador de status W1C e escreve de volta o que leu.

    Reproduz o "ler e limpar" de um registrador W1C: só os bits vistos
    na leitura são limpos, e um evento posterior não se perde.

    Parameters
    ----------
    dut : BusDut
        O projeto sob teste.
    address : int
        Endereço do registrador de status.

    Returns
    -------
    int
        O valor lido antes da limpeza.
    """
    value = await read(dut, address)
    await write(dut, address, value)
    return value


async def cycles(dut: ClockedDut, n: int) -> None:
    """Espera um número de bordas de clock.

    Parameters
    ----------
    dut : ClockedDut
        O projeto sob teste.
    n : int
        Número de bordas de clock a esperar.
    """
    for _ in range(n):
        await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
