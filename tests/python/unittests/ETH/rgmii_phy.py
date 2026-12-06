"""Lado RGMII de um PHY."""

from collections import deque
from dataclasses import dataclass, field

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer, Trigger
from cocotb.utils import get_sim_time

from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.model import (
    GAP_NIBBLES,
    fcs,
    from_nibbles,
    to_nibbles,
)

PREAMBLE_BYTES = 7
PREAMBLE_BYTE = 0x55
SFD_BYTE = 0xD5
GAP_BYTES = 12
NIBBLE_MASK = 0xF
NIBBLE_BITS = 4
CLOCK_DELAY_NS = 2
SPEED_PERIOD_NS = {1000: 8, 100: 40, 10: 400}
RX_PINS = ("i_rgmii_rxc", "i_rgmii_rxd", "i_rgmii_rx_ctl")
TX_PINS = ("o_rgmii_txc", "o_rgmii_txd", "o_rgmii_tx_ctl")


@dataclass(frozen=True)
class RxCycle:
    """Um ciclo de RXC do barramento de recepção RGMII.

    Attributes
    ----------
    rise : int
        Nibble de dados na borda de subida de RXC.
    fall : int
        Nibble de dados na borda de descida de RXC.
    valid : int
        RX_DV do ciclo.
    error : int
        RX_ER do ciclo.
    """

    rise: int
    fall: int
    valid: int
    error: int


IDLE_CYCLE = RxCycle(0, 0, 0, 0)


def wire_bytes(frame: bytes, *, bad_fcs: bool = False) -> bytes:
    """Monta os bytes que um PHY GMII entrega para um quadro.

    Parameters
    ----------
    frame : bytes
        Quadro sem FCS.
    bad_fcs : bool
        Corrompe um bit do FCS.

    Returns
    -------
    bytes
        Preâmbulo, SFD, quadro e FCS.
    """
    check = bytearray(fcs(frame))
    if bad_fcs:
        check[-1] ^= 1
    head = bytes((PREAMBLE_BYTE,) * PREAMBLE_BYTES + (SFD_BYTE,))
    return head + frame + bytes(check)


@dataclass
class TxCapture:
    """O que os pinos de transmissão mostraram.

    Attributes
    ----------
    frames : list[bytes]
        Quadros com o FCS, a partir do preâmbulo.
    gaps : list[int]
        Ciclos de TXC em que TX_CTL ficou baixo após cada quadro.
    rise_times : list[int]
        Tempo em nanossegundos de cada borda de subida de TXC.
    fall_times : list[int]
        Tempo em nanossegundos de cada borda de descida de TXC.
    """

    frames: list[bytes] = field(default_factory=list[bytes])
    gaps: list[int] = field(default_factory=list[int])
    rise_times: list[int] = field(default_factory=list[int])
    fall_times: list[int] = field(default_factory=list[int])


class RgmiiPhy:
    """Pinos RGMII de um PHY em uma velocidade.

    O lado de recepção gera RXC na velocidade do enlace e conduz RXD e
    RX_CTL um atraso fixo antes de cada borda, como um PHY que atrasa o
    relógio. O lado de transmissão amostra TXD e TX_CTL nas duas bordas
    de TXC e decodifica os quadros. O construtor inicia o relógio de
    recepção e a captura de transmissão.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    speed : int
        Velocidade do enlace em Mbit/s: 10, 100 ou 1000.
    tx_sample_delay_ns : int
        Atraso após cada borda de TXC em que TXD é amostrado, que é o
        atraso de relógio de um PHY que o insere.

    Attributes
    ----------
    speed : int
        Velocidade do enlace em Mbit/s.
    period_ns : int
        Período de RXC e TXC em nanossegundos.
    tx : TxCapture
        O que os pinos de transmissão mostraram.
    fall_noise : bool
        Conduz ruído na outra borda de um ciclo de 10 ou 100 Mbit/s.
    """

    def __init__(
        self, dut: Dut, speed: int, tx_sample_delay_ns: int = CLOCK_DELAY_NS
    ) -> None:
        self.speed = speed
        self.period_ns = SPEED_PERIOD_NS[speed]
        self.tx = TxCapture()
        self.fall_noise = False
        self._dut = dut
        self._queue: deque[RxCycle] = deque()
        self._delay = tx_sample_delay_ns
        cocotb.start_soon(self._receive_clock())
        cocotb.start_soon(self._capture())

    @property
    def wide(self) -> bool:
        """Informa se um byte trafega por ciclo (1000 Mbit/s)."""
        return self.speed == 1000

    @property
    def idle(self) -> bool:
        """Informa se a fila de recepção está vazia."""
        return not self._queue

    def _cycles_of(self, data: bytes, error_at: int | None) -> list[RxCycle]:
        """Transforma bytes nos ciclos de RXC que os carregam.

        Parameters
        ----------
        data : bytes
            Bytes do fio, do preâmbulo ao FCS.
        error_at : int | None
            Índice do ciclo que leva RX_ER, se houver.

        Returns
        -------
        list[RxCycle]
            Um ciclo por byte a 1000 Mbit/s, um por nibble abaixo disso.
        """
        if self.wide:
            units = [
                (byte & NIBBLE_MASK, byte >> NIBBLE_BITS) for byte in data
            ]
        else:
            units = [
                (nibble, nibble ^ NIBBLE_MASK if self.fall_noise else nibble)
                for nibble in to_nibbles(data)
            ]
        return [
            RxCycle(rise, fall, 1, int(index == error_at))
            for index, (rise, fall) in enumerate(units)
        ]

    def send(
        self,
        data: bytes,
        error_at: int | None = None,
        gap: int | None = None,
    ) -> None:
        """Enfileira bytes para o receptor, seguidos de um intervalo.

        Parameters
        ----------
        data : bytes
            Bytes do fio, do preâmbulo ao FCS.
        error_at : int | None
            Índice do ciclo que leva RX_ER, se houver.
        gap : int | None
            Ciclos ociosos de RXC após os dados, por padrão o intervalo.
        """
        self._queue.extend(self._cycles_of(data, error_at))
        idle = gap if gap is not None else self._gap_cycles()
        self._queue.extend([IDLE_CYCLE] * idle)

    def _gap_cycles(self) -> int:
        """Devolve o intervalo entre quadros em ciclos de RXC."""
        return GAP_BYTES if self.wide else GAP_NIBBLES

    async def drain(self) -> None:
        """Espera até os dados enfileirados saírem dos pinos."""
        while self._queue:
            await Timer(self.period_ns, unit="ns")
        await Timer(self.period_ns, unit="ns")

    async def _receive_clock(self) -> None:
        """Gera RXC e conduz RXD e RX_CTL antes de cada borda."""
        clock, data, control = (getattr(self._dut, n) for n in RX_PINS)
        half = self.period_ns // 2
        data.value = 0
        control.value = 0
        clock.value = 0
        while True:
            cycle = self._queue.popleft() if self._queue else IDLE_CYCLE
            data.value = cycle.rise
            control.value = cycle.valid
            await Timer(CLOCK_DELAY_NS, unit="ns")
            clock.value = 1
            await Timer(half - CLOCK_DELAY_NS, unit="ns")
            data.value = cycle.fall
            control.value = cycle.valid ^ cycle.error
            await Timer(CLOCK_DELAY_NS, unit="ns")
            clock.value = 0
            await Timer(half - CLOCK_DELAY_NS, unit="ns")

    async def _sample(self, edge: Trigger) -> tuple[int, int]:
        """Espera uma borda de TXC e amostra os pinos de dados.

        Parameters
        ----------
        edge : Trigger
            O gatilho do cocotb da borda.

        Returns
        -------
        tuple[int, int]
            TXD and TX_CTL.
        """
        await edge
        if self._delay:
            await Timer(self._delay, unit="ns")
        data = getattr(self._dut, TX_PINS[1])
        control = getattr(self._dut, TX_PINS[2])
        return int(data.value), int(control.value)

    async def _capture(self) -> None:
        """Decodifica os quadros dos pinos de transmissão."""
        clock = getattr(self._dut, TX_PINS[0])
        units: list[int] = []
        gap = 0
        while True:
            rise_data, rise_ctl = await self._sample(RisingEdge(clock))
            self.tx.rise_times.append(int(get_sim_time("ns")))
            fall_data, fall_ctl = await self._sample(FallingEdge(clock))
            self.tx.fall_times.append(int(get_sim_time("ns")))
            if rise_ctl:
                if gap and self.tx.frames:
                    self.tx.gaps.append(gap)
                gap = 0
                units.append(self._unit(rise_data, fall_data, fall_ctl))
            elif units:
                self._finish(units)
                units = []
                gap = 1
            elif gap:
                gap += 1

    def _unit(self, rise: int, fall: int, fall_ctl: int) -> int:
        """Devolve a unidade que um ciclo de TXC carrega.

        Parameters
        ----------
        rise : int
            Dados amostrados na borda de subida.
        fall : int
            Dados amostrados na borda de descida.
        fall_ctl : int
            TX_CTL amostrado na borda de descida, TX_EN xor TX_ER.

        Returns
        -------
        int
            O byte a 1000 Mbit/s, senão o nibble.

        Raises
        ------
        AssertionError
            Se TX_ER estiver ligado, ou o nibble não se repetir.
        """
        if fall_ctl != 1:
            message = "TX_ER is not zero while TX_EN is high"
            raise AssertionError(message)
        if self.wide:
            return rise | (fall << NIBBLE_BITS)
        if fall != rise:
            message = f"nibble not repeated: {rise:#x} then {fall:#x}"
            raise AssertionError(message)
        return rise

    def decode(self, index: int) -> bytes:
        """Devolve um quadro capturado após o preâmbulo e o SFD.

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
        data = self.tx.frames[index]
        head = data[: PREAMBLE_BYTES + 1]
        want = bytes((PREAMBLE_BYTE,) * PREAMBLE_BYTES + (SFD_BYTE,))
        if head != want:
            message = f"bad preamble or SFD: {head.hex()}"
            raise AssertionError(message)
        start = PREAMBLE_BYTES + 1
        return data[start:]

    def _finish(self, units: list[int]) -> None:
        """Guarda um quadro cujo TX_CTL foi a baixo.

        Parameters
        ----------
        units : list[int]
            Bytes a 1000 Mbit/s, senão nibbles.
        """
        data = bytes(units) if self.wide else from_nibbles(units)
        self.tx.frames.append(data)
