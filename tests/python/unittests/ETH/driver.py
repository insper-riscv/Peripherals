"""Auxiliares de relógio, reset e registradores dos testes Ethernet."""

from itertools import batched

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.dut import Dut, Signal
from tests.python.unittests.ETH import registers as reg
from tests.python.utils import bus

SYSTEM_NS = 10
MII_100_NS = 40
MII_10_NS = 400
RESET_WAIT = 400
POLL_LIMIT = 40000
MAC_ADDRESS = bytes((0x02, 0x11, 0x22, 0x33, 0x44, 0x55))
WORD_BYTES = 4
IDLE_INPUTS = {
    "i_write": 0,
    "i_read": 0,
    "i_address": 0,
    "i_data_in": 0,
    "i_mii_rxd": 0,
    "i_mii_rx_dv": 0,
    "i_mii_rx_er": 0,
    "i_mdio": 1,
    "i_phy_int_n": 1,
}


async def start(
    dut: Dut, rx_ns: int = MII_100_NS, tx_ns: int = MII_100_NS
) -> None:
    """Inicia os três relógios, reinicia o projeto e o libera.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    rx_ns : int
        Período de RX_CLK em nanossegundos.
    tx_ns : int
        Período de TX_CLK em nanossegundos.
    """
    start_clocks(
        (dut.i_clk, SYSTEM_NS),
        (dut.i_mii_rx_clk, rx_ns),
        (dut.i_mii_tx_clk, tx_ns),
    )
    for name, value in IDLE_INPUTS.items():
        getattr(dut, name).value = value
    dut.i_rst.value = 1
    await bus.cycles(dut, 4)
    dut.i_rst.value = 0
    await bus.cycles(dut, RESET_WAIT)


async def configure(dut: Dut, ctrl: int = reg.CTRL_ENABLE) -> None:
    """Programa o endereço MAC e o registrador de controle.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    ctrl : int
        Valor do registrador de controle, por padrão com enable.
    """
    low = int.from_bytes(MAC_ADDRESS[:4], "little")
    high = int.from_bytes(MAC_ADDRESS[4:], "little")
    await bus.write(dut, reg.MAC_LO, low)
    await bus.write(dut, reg.MAC_HI, high)
    await bus.write(dut, reg.CTRL, ctrl | reg.CTRL_BROADCAST)


def pack_words(data: bytes) -> list[int]:
    """Empacota bytes em palavras little-endian, completando com zeros.

    Parameters
    ----------
    data : bytes
        Bytes a empacotar.

    Returns
    -------
    list[int]
        As palavras de 32 bits, com o primeiro byte nos bits baixos.
    """
    padded = data + bytes(-len(data) % WORD_BYTES)
    return [
        int.from_bytes(bytes(chunk), "little")
        for chunk in batched(padded, WORD_BYTES, strict=True)
    ]


async def send_frame(dut: Dut, frame: bytes) -> None:
    """Preenche o buffer de transmissão e inicia a transmissão.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    frame : bytes
        Quadro sem FCS.
    """
    await bus.write(dut, reg.TX_CMD, reg.TX_RESET_POINTER)
    for word in pack_words(frame):
        await bus.write(dut, reg.TX_DATA, word)
    await bus.write(dut, reg.TX_LEN, len(frame))
    await bus.write(dut, reg.TX_CMD, reg.TX_START)


async def wait_status(dut: Dut, mask: int, want: int) -> None:
    """Consulta STATUS até os bits mascarados valerem o valor desejado.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    mask : int
        Bits de STATUS a observar.
    want : int
        Valor que esses bits devem atingir.

    Raises
    ------
    TimeoutError
        Se o valor não for atingido dentro do limite de consultas.
    """
    for _ in range(POLL_LIMIT):
        if await bus.read(dut, reg.STATUS) & mask == want:
            return
    message = f"STATUS & {mask:#x} never became {want:#x}"
    raise TimeoutError(message)


async def read_frame(dut: Dut) -> bytes:
    """Lê o quadro pronto por RX_DATA e libera o buffer.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.

    Returns
    -------
    bytes
        O quadro sem FCS.
    """
    length = await bus.read(dut, reg.RX_LEN)
    data = bytearray()
    for _ in range((length + WORD_BYTES - 1) // WORD_BYTES):
        word = await bus.read(dut, reg.RX_DATA)
        data.extend(word.to_bytes(WORD_BYTES, "little"))
    await bus.write(dut, reg.RX_CMD, reg.RX_RELEASE)
    return bytes(data[:length])


async def settle(dut: Dut, microseconds: int) -> None:
    """Deixa a simulação rodar por um tempo.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    microseconds : int
        Tempo de execução.
    """
    await Timer(microseconds, unit="us")
    await RisingEdge(dut.i_clk)


async def start_and_wait_done(dut: Dut) -> None:
    """Pulsa i_start por um ciclo e espera o pulso de o_done.

    Parameters
    ----------
    dut : Dut
        Entidade com as portas de início e fim de um sequenciador.
    """
    await pulse(dut.i_clk, dut.i_start)
    while True:
        await RisingEdge(dut.i_clk)
        if int(dut.o_done.value):
            break


async def pulse(clock: Signal, signal: Signal) -> None:
    """Levanta um sinal por exatamente uma borda de um relógio.

    Parameters
    ----------
    clock : Signal
        Relógio que marca o tempo do pulso.
    signal : Signal
        Sinal a levantar e baixar.
    """
    signal.value = 1
    await RisingEdge(clock)
    signal.value = 0


async def reset_edges(dut: Dut, edges: int) -> None:
    """Segura i_rst por algumas bordas de i_clk e o libera.

    Parameters
    ----------
    dut : Dut
        Entidade com as portas i_clk e i_rst.
    edges : int
        Bordas de i_clk com o reset levantado.
    """
    dut.i_rst.value = 1
    for _ in range(edges):
        await RisingEdge(dut.i_clk)
    dut.i_rst.value = 0
    await RisingEdge(dut.i_clk)


def start_clocks(*clocks: tuple[Signal, int]) -> None:
    """Inicia relógios de execução livre.

    Parameters
    ----------
    *clocks : tuple[Signal, int]
        Cada sinal de relógio com seu período em nanossegundos.
    """
    for signal, period in clocks:
        cocotb.start_soon(Clock(signal, period, unit="ns").start())


async def hold(clock: Signal, signals: list[Signal], edges: int) -> None:
    """Mantém sinais em nível alto por algumas bordas e depois os baixa.

    Parameters
    ----------
    clock : Signal
        Relógio que marca o tempo da retenção.
    signals : list[Signal]
        Sinais a levantar e baixar juntos.
    edges : int
        Bordas do relógio com os sinais em nível alto.
    """
    for signal in signals:
        signal.value = 1
    for _ in range(edges):
        await RisingEdge(clock)
    for signal in signals:
        signal.value = 0
