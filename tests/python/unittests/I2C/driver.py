"""Driver de software do mestre I2C escrito para os testes.

As sequências são as mesmas que o exemplo em C do documento executa:
uma escrita no registrador de comando por ação no barramento e uma
consulta do bit de ocupado.
"""

from tests.python.unittests.I2C.registers import (
    BUSY,
    CMD,
    CTRL,
    DIVIDER,
    ENABLE,
    NACK,
    NACKED,
    READ,
    RX,
    START,
    STATUS,
    STOP,
    TX,
    WRITE,
)
from tests.python.utils import bus
from tests.python.utils.dut import I2cDut

POLL_LIMIT = 4000
ONE_BYTE_SIZE = 256
EEPROM_WRITE = 0xA0
EEPROM_READ = 0xA1


async def enable(dut: I2cDut, divider: int = 3) -> None:
    """Reinicia o barramento, ajusta o divisor e liga o mestre.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    divider : int
        Valor do registrador do divisor.
    """
    dut.i_slave_scl_low.value = 0
    dut.i_slave_sda_low.value = 0
    await bus.reset(dut)
    await bus.write(dut, DIVIDER, divider)
    await bus.write(dut, CTRL, ENABLE)


async def wait_idle(dut: I2cDut) -> int:
    """Consulta o estado até o comando terminar.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.

    Returns
    -------
    int
        Palavra de estado lida quando o bit de ocupado estava limpo.

    Raises
    ------
    TimeoutError
        Se o mestre ficar ocupado por tempo demais.
    """
    for _ in range(POLL_LIMIT):
        status = await bus.read(dut, STATUS)
        if not status & BUSY:
            return status
    raise TimeoutError("the I2C master stayed busy")


async def command(dut: I2cDut, flags: int, tx: int | None = None) -> int:
    """Executa um comando e espera o seu fim.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    flags : int
        Bits do registrador de comando.
    tx : int | None
        Byte a carregar antes no registrador de transmissão.

    Returns
    -------
    int
        Palavra de estado ao final.
    """
    if tx is not None:
        await bus.write(dut, TX, tx)
    await bus.write(dut, CMD, flags)
    return await wait_idle(dut)


async def write_bytes(
    dut: I2cDut, device: int, data: list[int], stop: bool = True
) -> bool:
    """Envia um byte de endereço e bytes de dados, como uma escrita.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    device : int
        Byte de endereço com o bit de escrita.
    data : list[int]
        Bytes após o endereço.
    stop : bool
        Termina com uma condição de parada.

    Returns
    -------
    bool
        Verdadeiro quando todos os bytes foram reconhecidos.
    """
    status = await command(dut, START | WRITE, device)
    acked = not status & NACKED
    for index, value in enumerate(data):
        last = index == len(data) - 1
        flags = WRITE | (STOP if last and stop else 0)
        status = await command(dut, flags, value)
        acked = acked and not status & NACKED
    if not data and stop:
        await command(dut, STOP)
    return acked


async def read_bytes(dut: I2cDut, device: int, count: int) -> list[int]:
    """Lê bytes após um início repetido, terminando com NACK e parada.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    device : int
        Byte de endereço com o bit de leitura.
    count : int
        Quantidade de bytes a ler.

    Returns
    -------
    list[int]
        Bytes recebidos.
    """
    await command(dut, START | WRITE, device)
    values: list[int] = []
    for index in range(count):
        last = index == count - 1
        await command(dut, READ | (NACK | STOP if last else 0))
        values.append(await bus.read(dut, RX))
    return values


def address_bytes(address: int, size: int) -> list[int]:
    """Devolve os bytes de endereço de uma EEPROM do tamanho dado.

    Parameters
    ----------
    address : int
        Endereço dentro da matriz.
    size : int
        Tamanho da matriz em bytes.

    Returns
    -------
    list[int]
        Um byte até 256 bytes de matriz, dois bytes acima disso.
    """
    if size <= ONE_BYTE_SIZE:
        return [address & 0xFF]
    return [(address >> 8) & 0xFF, address & 0xFF]


async def eeprom_write(
    dut: I2cDut, address: int, data: list[int], size: int
) -> None:
    """Escreve uma página e espera o ciclo consultando o ACK.

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    address : int
        Endereço do primeiro byte.
    data : list[int]
        Bytes da página.
    size : int
        Tamanho da matriz em bytes.
    """
    await write_bytes(dut, EEPROM_WRITE, address_bytes(address, size) + data)
    for _ in range(200):
        acked = await write_bytes(dut, EEPROM_WRITE, [])
        if acked:
            return
        await bus.write(dut, STATUS, NACKED)
    raise TimeoutError("the write cycle never ended")


async def eeprom_read(
    dut: I2cDut, address: int, count: int, size: int
) -> list[int]:
    """Lê bytes a partir de um endereço dado (leitura aleatória).

    Parameters
    ----------
    dut : I2cDut
        Projeto sob teste.
    address : int
        Endereço do primeiro byte.
    count : int
        Quantidade de bytes a ler.
    size : int
        Tamanho da matriz em bytes.

    Returns
    -------
    list[int]
        Bytes lidos.
    """
    await write_bytes(
        dut, EEPROM_WRITE, address_bytes(address, size), stop=False
    )
    return await read_bytes(dut, EEPROM_READ, count)
