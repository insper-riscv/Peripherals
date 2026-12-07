"""Armazém de quadros isolado: FIFO na entrada, buffer e eventos."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.driver import MAC_ADDRESS, pulse
from tests.python.unittests.ETH.frames_rx import (
    BROADCAST,
    GROUP,
    OTHER,
    make_frame,
)

CLOCK_NS = 10
LAST = 0x100
EVENTS = (
    "o_ev_frame",
    "o_ev_crc",
    "o_ev_phy",
    "o_ev_dropped",
    "o_ev_filtered",
)
BUFFER_BYTES = 16 * 4
FLAG_CRC = 0x01
FLAG_RUNT = 0x08
FLAG_OVERFLOW = 0x10
MAC_VALUE = int.from_bytes(MAC_ADDRESS, "little")


class Store:
    """Bancada do armazém: alimentação da FIFO, buffer e eventos.

    Inicia o relógio, reinicia o armazém e observa suas saídas.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.

    Attributes
    ----------
    memory : dict[int, int]
        Palavras escritas no buffer, por endereço.
    events : dict[str, int]
        Contagem de cada pulso de evento.
    """

    def __init__(self, dut: Dut) -> None:
        self.memory: dict[int, int] = {}
        self.events = dict.fromkeys(EVENTS, 0)
        self._dut = dut
        self._queue: list[int] = []
        cocotb.start_soon(Clock(dut.i_clk, CLOCK_NS, unit="ns").start())
        dut.i_rst.value = 1
        dut.i_empty.value = 1
        dut.i_word.value = 0
        dut.i_mac_addr.value = MAC_VALUE
        dut.i_enable.value = 1
        dut.i_promiscuous.value = 0
        dut.i_broadcast.value = 1
        dut.i_multicast.value = 0
        dut.i_accept_errors.value = 0
        dut.i_release.value = 0
        cocotb.start_soon(self._fifo())
        cocotb.start_soon(self._watch())

    async def _fifo(self) -> None:
        """Apresenta a cabeça da fila e a retira quando o armazém lê."""
        dut = self._dut
        while True:
            dut.i_empty.value = int(not self._queue)
            dut.i_word.value = self._queue[0] if self._queue else 0
            await RisingEdge(dut.i_clk)
            if self._queue and int(dut.o_rd_en.value):
                self._queue.pop(0)

    async def _watch(self) -> None:
        """Registra as escritas no buffer e os pulsos de evento."""
        dut = self._dut
        while True:
            await RisingEdge(dut.i_clk)
            if int(dut.o_ram_we.value):
                self.memory[int(dut.o_ram_addr.value)] = int(
                    dut.o_ram_data.value
                )
            for name in EVENTS:
                self.events[name] += int(getattr(dut, name).value)

    async def release_reset(self) -> None:
        """Segura o reset por alguns ciclos e o libera."""
        for _ in range(3):
            await RisingEdge(self._dut.i_clk)
        self._dut.i_rst.value = 0

    async def send(self, frame: bytes, flags: int = 0) -> None:
        """Enfileira os bytes de um quadro e a palavra final, e espera.

        Parameters
        ----------
        frame : bytes
            Quadro sem FCS.
        flags : int
            Flags da palavra final.
        """
        self._queue.extend(frame)
        self._queue.append(LAST | flags)
        for _ in range(len(frame) + 20):
            await RisingEdge(self._dut.i_clk)
        await Timer(1, unit="ns")

    def stored(self, length: int) -> bytes:
        """Devolve os primeiros bytes do buffer.

        Parameters
        ----------
        length : int
            Quantidade de bytes a devolver.

        Returns
        -------
        bytes
            Os bytes das palavras do buffer, o primeiro byte primeiro.
        """
        words = [self.memory.get(i, 0) for i in range((length + 3) // 4)]
        data = b"".join(word.to_bytes(4, "little") for word in words)
        return data[:length]


@cocotb.test()
async def test_accepts_own_frame(dut: Dut) -> None:
    """Um quadro para este MAC enche o buffer e fica pronto."""
    store = Store(dut)
    await store.release_reset()
    frame = make_frame(MAC_ADDRESS, 30, 1)
    await store.send(frame)
    check_equal(int(dut.o_frame_ready.value), 1)
    check_equal(int(dut.o_frame_len.value), len(frame))
    check_equal(store.stored(len(frame)), frame)
    check_equal(store.events["o_ev_frame"], 1)
    await pulse(dut.i_clk, dut.i_release)
    await Timer(1, unit="ns")
    check_equal(int(dut.o_frame_ready.value), 0)


@cocotb.test()
async def test_filter(dut: Dut) -> None:
    """Destinos de outros, grupo e broadcast seguem o filtro."""
    store = Store(dut)
    await store.release_reset()
    await store.send(make_frame(OTHER, 30, 2))
    check_equal(store.events["o_ev_filtered"], 1)
    await store.send(make_frame(GROUP, 30, 3))
    check_equal(store.events["o_ev_filtered"], 2)
    check_equal(int(dut.o_frame_ready.value), 0)
    dut.i_multicast.value = 1
    await store.send(make_frame(GROUP, 30, 4))
    check_equal(int(dut.o_frame_ready.value), 1)
    await pulse(dut.i_clk, dut.i_release)
    dut.i_multicast.value = 0
    dut.i_broadcast.value = 0
    await store.send(make_frame(BROADCAST, 30, 5))
    check_equal(store.events["o_ev_filtered"], 3)
    dut.i_promiscuous.value = 1
    await store.send(make_frame(OTHER, 30, 6))
    check_equal(int(dut.o_frame_ready.value), 1)


@cocotb.test()
async def test_errors(dut: Dut) -> None:
    """Flags contam como erros; aceitar-erros entrega o quadro."""
    store = Store(dut)
    await store.release_reset()
    frame = make_frame(MAC_ADDRESS, 30, 7)
    await store.send(frame, FLAG_CRC)
    check_equal(store.events["o_ev_crc"], 1)
    await store.send(frame, FLAG_RUNT)
    check_equal(store.events["o_ev_phy"], 1)
    check_equal(int(dut.o_frame_ready.value), 0)
    dut.i_accept_errors.value = 1
    await store.send(frame, FLAG_CRC)
    check_equal(int(dut.o_frame_ready.value), 1)
    check_equal(store.stored(len(frame)), frame)


@cocotb.test()
async def test_drops(dut: Dut) -> None:
    """Quadro com buffer ocupado, longo ou perdido é descartado."""
    store = Store(dut)
    await store.release_reset()
    frame = make_frame(MAC_ADDRESS, 30, 8)
    await store.send(frame)
    await store.send(make_frame(MAC_ADDRESS, 30, 9))
    check_equal(store.events["o_ev_dropped"], 1)
    check_equal(store.stored(len(frame)), frame)
    await pulse(dut.i_clk, dut.i_release)
    await store.send(make_frame(MAC_ADDRESS, BUFFER_BYTES + 8, 3))
    check_equal(store.events["o_ev_dropped"], 2)
    check_equal(int(dut.o_frame_ready.value), 0)
    await store.send(frame, FLAG_OVERFLOW)
    check_equal(store.events["o_ev_dropped"], 3)
