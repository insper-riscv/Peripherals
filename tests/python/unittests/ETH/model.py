"""Modelos de quadros e de PHY dos testes do MAC Ethernet."""

import zlib

import cocotb
from cocotb.triggers import RisingEdge

from tests.python.unittests.dut import Dut

PREAMBLE_NIBBLES = 15
SFD_HIGH = 0xD
PREAMBLE_NIBBLE = 0x5
MIN_PAYLOAD = 60
FCS_LEN = 4
GAP_NIBBLES = 24
MDIO_PREAMBLE = 32
BAD_FCS_MASK = 0x01
RX_PINS = ("i_mii_rx_clk", "i_mii_rxd", "i_mii_rx_dv", "i_mii_rx_er")
TX_PINS = ("i_mii_tx_clk", "o_mii_tx_en", "o_mii_txd")


def fcs(frame: bytes) -> bytes:
    """Calcula o FCS de um quadro com o CRC-32 da biblioteca do host.

    Parameters
    ----------
    frame : bytes
        Quadro do endereço de destino ao último byte de carga útil.

    Returns
    -------
    bytes
        Os quatro bytes do FCS na ordem de transmissão.
    """
    return zlib.crc32(frame).to_bytes(FCS_LEN, "little")


def to_nibbles(data: bytes) -> list[int]:
    """Divide bytes em nibbles, com o nibble baixo de cada byte antes.

    Parameters
    ----------
    data : bytes
        Bytes a dividir.

    Returns
    -------
    list[int]
        Os nibbles na ordem MII.
    """
    result: list[int] = []
    for byte in data:
        result.extend((byte & 0xF, byte >> 4))
    return result


def from_nibbles(nibbles: list[int]) -> bytes:
    """Junta nibbles em bytes, com o nibble baixo de cada byte primeiro.

    Parameters
    ----------
    nibbles : list[int]
        Os nibbles na ordem MII, em quantidade par.

    Returns
    -------
    bytes
        Os bytes juntados.
    """
    return bytes(
        nibbles[i] | (nibbles[i + 1] << 4)
        for i in range(0, len(nibbles) - 1, 2)
    )


def wire_nibbles(frame: bytes, *, bad_fcs: bool = False) -> list[int]:
    """Monta os nibbles que um PHY entrega para um quadro.

    Parameters
    ----------
    frame : bytes
        Quadro sem FCS.
    bad_fcs : bool
        Corrompe um bit do FCS.

    Returns
    -------
    list[int]
        Preâmbulo, SFD, quadro e FCS como nibbles MII.
    """
    check = bytearray(fcs(frame))
    if bad_fcs:
        check[-1] ^= BAD_FCS_MASK
    head = [PREAMBLE_NIBBLE] * PREAMBLE_NIBBLES + [SFD_HIGH]
    return head + to_nibbles(frame + bytes(check))


async def drive_rx(
    dut: Dut,
    nibbles: list[int],
    error_at: int | None = None,
    gap: int = GAP_NIBBLES,
    pins: tuple[str, str, str, str] = RX_PINS,
) -> None:
    """Conduz nibbles ao receptor como um PHY faz.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    nibbles : list[int]
        Nibbles a apresentar, um por RX_CLK.
    error_at : int | None
        Índice do nibble que leva RX_ER, se houver.
    gap : int
        Ciclos ociosos de RX_CLK após o quadro.
    pins : tuple[str, str, str, str]
        Nomes das portas de relógio, dados, válido e erro.
    """
    clock, data, valid, error = (getattr(dut, name) for name in pins)
    for index, nibble in enumerate(nibbles):
        await RisingEdge(clock)
        data.value = nibble
        valid.value = 1
        error.value = int(index == error_at)
    for _ in range(gap):
        await RisingEdge(clock)
        valid.value = 0
        error.value = 0
        data.value = 0


class TxMonitor:
    """Captura os quadros que o transmissor põe na MII.

    Inicia a captura no TX_CLK do projeto.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    pins : tuple[str, str, str]
        Nomes das portas de relógio, habilitação e dados.

    Attributes
    ----------
    frames : list[list[int]]
        Nibbles de cada quadro, colhidos com TX_EN alto.
    starts : list[int]
        Ciclo de TX_CLK em que cada quadro começou.
    ends : list[int]
        Ciclo de TX_CLK após o último nibble de cada quadro.
    """

    def __init__(self, dut: Dut, pins: tuple[str, str, str] = TX_PINS) -> None:
        self._clock, self._enable, self._data = (
            getattr(dut, name) for name in pins
        )
        self.frames: list[list[int]] = []
        self.starts: list[int] = []
        self.ends: list[int] = []
        cocotb.start_soon(self._run())

    async def _run(self) -> None:
        """Amostra TXD e TX_EN em toda borda de subida de TX_CLK."""
        current: list[int] = []
        cycle = 0
        while True:
            await RisingEdge(self._clock)
            cycle += 1
            if int(self._enable.value):
                if not current:
                    self.starts.append(cycle)
                current.append(int(self._data.value))
            elif current:
                self.frames.append(current)
                self.ends.append(cycle)
                current = []

    def decode(self, index: int) -> bytes:
        """Devolve os bytes de um quadro capturado após preâmbulo e SFD.

        Parameters
        ----------
        index : int
            Posição do quadro na captura.

        Returns
        -------
        bytes
            O quadro com seu FCS.

        Raises
        ------
        AssertionError
            Se o preâmbulo ou o SFD estiver errado.
        """
        nibbles = self.frames[index]
        head = nibbles[: PREAMBLE_NIBBLES + 1]
        want = [PREAMBLE_NIBBLE] * PREAMBLE_NIBBLES + [SFD_HIGH]
        if head != want:
            message = f"bad preamble or SFD: {head}"
            raise AssertionError(message)
        start = PREAMBLE_NIBBLES + 1
        return from_nibbles(nibbles[start:])
