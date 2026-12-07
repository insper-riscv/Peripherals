"""Quadros seriais da UART com paridade e um ou dois bits de parada.

Os testes usam ``BAUD_FREQ=1`` e ``BAUD_LIMIT=0``, então cada bit serial
dura dezesseis ciclos de clock.
"""

from dataclasses import dataclass

from cocotb.triggers import FallingEdge, with_timeout

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import UartDut

BIT_CYCLES = 16
DATA_BITS = 8
STOP_MARGIN_CYCLES = 4
FRAME_TIMEOUT_US = 20
STATUS = 2
TX_IDLE = 1 << 6
IDLE_POLL_LIMIT = BIT_CYCLES * 14


@dataclass(frozen=True)
class Format:
    """Formato de um quadro serial.

    Attributes
    ----------
    parity : str
        ``"none"``, ``"even"`` ou ``"odd"``.
    stop_bits : int
        Número de bits de parada, um ou dois.
    """

    parity: str = "none"
    stop_bits: int = 1

    @property
    def control(self) -> int:
        """Bits 5:3 de CONTROL (parada, paridade ímpar e ativa)."""
        value = 0
        if self.parity != "none":
            value |= 1 << 3
        if self.parity == "odd":
            value |= 1 << 4
        if self.stop_bits == 2:
            value |= 1 << 5
        return value


def parity_bit(value: int, parity: str) -> int:
    """Retorna o bit de paridade que um byte pede.

    Parameters
    ----------
    value : int
        Byte de dados.
    parity : str
        ``"even"`` ou ``"odd"``.

    Returns
    -------
    int
        Bit que torna par ou ímpar o número de uns.
    """
    ones = value.bit_count() & 1
    return ones ^ (1 if parity == "odd" else 0)


async def send_frame(
    dut: UartDut,
    value: int,
    fmt: Format,
    *,
    bad_parity: bool = False,
    bad_stop: bool = False,
) -> None:
    """Envia um quadro pela entrada serial, com as falhas pedidas.

    Parameters
    ----------
    dut : UartDut
        UART exercitada pelo teste.
    value : int
        Byte enviado.
    fmt : Format
        Formato do quadro.
    bad_parity : bool
        Inverte o bit de paridade.
    bad_stop : bool
        Envia o primeiro bit de parada em zero.
    """
    bits = [0] + [(value >> bit) & 1 for bit in range(DATA_BITS)]
    if fmt.parity != "none":
        bits.append(parity_bit(value, fmt.parity) ^ int(bad_parity))
    bits.append(0 if bad_stop else 1)
    bits.extend([1] * (fmt.stop_bits - 1))
    for level in bits:
        dut.i_uart_rx.value = level
        await bus.cycles(dut, BIT_CYCLES)
    dut.i_uart_rx.value = 1
    await bus.cycles(dut, STOP_MARGIN_CYCLES)


async def receive_frame(dut: UartDut, fmt: Format) -> int:
    """Decodifica um quadro da saída serial e confere seu formato.

    Parameters
    ----------
    dut : UartDut
        UART exercitada pelo teste.
    fmt : Format
        Formato que o quadro deve ter.

    Returns
    -------
    int
        Byte de dados observado.
    """
    await with_timeout(FallingEdge(dut.o_uart_tx), FRAME_TIMEOUT_US, "us")
    await bus.cycles(dut, BIT_CYCLES // 2)
    check(int(dut.o_uart_tx.value) == 0, "start bit low")
    value = 0
    for bit in range(DATA_BITS):
        await bus.cycles(dut, BIT_CYCLES)
        value |= int(dut.o_uart_tx.value) << bit
    if fmt.parity != "none":
        await bus.cycles(dut, BIT_CYCLES)
        check(
            int(dut.o_uart_tx.value) == parity_bit(value, fmt.parity),
            f"parity bit of {value:#04x}",
        )
    for index in range(fmt.stop_bits):
        await bus.cycles(dut, BIT_CYCLES)
        check(int(dut.o_uart_tx.value) == 1, f"stop bit {index}")
    return value


async def reset_idle(dut: UartDut) -> None:
    """Deixa a linha serial ociosa e reinicia a UART.

    Parameters
    ----------
    dut : UartDut
        UART exercitada pelo teste.
    """
    dut.i_uart_rx.value = 1
    await bus.reset(dut)


async def wait_tx_idle(dut: UartDut) -> None:
    """Espera até que a fila e o transmissor fiquem ociosos.

    Parameters
    ----------
    dut : UartDut
        UART exercitada pelo teste.

    Raises
    ------
    AssertionError
        Se o transmissor não ficar ocioso dentro do limite.
    """
    for _ in range(IDLE_POLL_LIMIT):
        if await bus.read(dut, STATUS) & TX_IDLE:
            return
    message = "the transmitter did not become idle"
    raise AssertionError(message)
