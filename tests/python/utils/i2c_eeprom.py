"""Modelo comportamental de uma EEPROM I2C (família 24Cxx) para testes.

O modelo observa as linhas resolvidas do testbench uma vez por clock do
sistema e aciona o lado escravo do barramento open-drain, então o clock
do barramento deve ser mais lento que o do sistema por alguns ciclos.
"""

from dataclasses import dataclass, field

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.utils.dut import I2cDut

DEVICE_ADDRESS = 0x50
BYTE_BITS = 8
ACK_END_BIT = BYTE_BITS + 1
MSB = 0x80


@dataclass(frozen=True)
class Geometry:
    """Organização do arranjo.

    Attributes
    ----------
    size : int
        Tamanho do arranjo em bytes.
    page : int
        Tamanho da página em bytes, uma potência de dois.
    addr_bytes : int
        Bytes de endereço do protocolo, 1 ou 2.
    write_cycles : int
        Ciclos de clock do sistema que o ciclo interno de escrita dura.
    """

    size: int = 256
    page: int = 8
    addr_bytes: int = 1
    write_cycles: int = 400


@dataclass
class Counters:
    """Eventos que o modelo viu.

    Attributes
    ----------
    starts : int
        Condições de start e de start repetido.
    stops : int
        Condições de stop.
    nacked_addresses : int
        Bytes de endereço respondidos com NACK.
    """

    starts: int = 0
    stops: int = 0
    nacked_addresses: int = 0


@dataclass
class _Flags:
    """Modo do escravo."""

    receiving: bool = False
    sending: bool = False
    ignoring: bool = True
    writing: bool = False


@dataclass
class _Byte:
    """Progresso dentro do byte na linha."""

    bit_count: int = 0
    shift: int = 0
    byte_index: int = 0
    master_acked: bool = False


@dataclass
class _State:
    """Estado de protocolo do escravo."""

    pointer: int = 0
    staged: list[tuple[int, int]] = field(
        default_factory=list[tuple[int, int]]
    )
    busy_left: int = 0
    stretch_left: int = 0
    sda_low: int = 0
    f: _Flags = field(default_factory=_Flags)
    b: _Byte = field(default_factory=_Byte)


class I2cEeprom:
    """Uma EEPROM com um ou dois bytes de endereço e escrita em página.

    Parameters
    ----------
    dut : I2cDut
        O testbench.
    size : int
        Tamanho do arranjo em bytes.
    page : int
        Tamanho da página em bytes, uma potência de dois.
    addr_bytes : int
        Bytes de endereço do protocolo, 1 ou 2.
    write_cycles : int
        Ciclos de clock do sistema que o ciclo interno de escrita dura.

    Attributes
    ----------
    memory : bytearray
        Conteúdo do arranjo, bytes apagados valem 0xFF.
    stretch_cycles : int
        Ciclos em que o escravo segura SCL em baixo após cada byte, zero
        para nenhum.
    fight_bit : int | None
        Quando definido, o escravo também aciona SDA em baixo na descida
        de SCL que precede este bit do byte de endereço, como um segundo
        mestre faria.
    counts : Counters
        Contagens de start, stop e endereços recusados.
    """

    def __init__(
        self,
        dut: I2cDut,
        size: int = 256,
        page: int = 8,
        addr_bytes: int = 1,
        write_cycles: int = 400,
    ) -> None:
        self.dut = dut
        self.geometry = Geometry(size, page, addr_bytes, write_cycles)
        self.memory = bytearray([0xFF] * size)
        self.stretch_cycles = 0
        self.fight_bit: int | None = None
        self.counts = Counters()
        self._s = _State()

    def start(self) -> None:
        """Inicia o modelo como uma corrotina em segundo plano."""
        cocotb.start_soon(self._run())

    def _next_pointer(self) -> int:
        """Retorna o endereço seguinte ao atual dentro da página."""
        page = self.geometry.page
        base = self._s.pointer & ~(page - 1)
        return base | ((self._s.pointer + 1) & (page - 1))

    def _on_start(self) -> None:
        """Trata uma condição de start ou de start repetido."""
        s = self._s
        self.counts.starts += 1
        s.f.ignoring = False
        s.f.writing = False
        s.b.byte_index = 0
        s.b.bit_count = 0
        s.b.shift = 0
        s.f.sending = False
        s.f.receiving = True
        s.sda_low = 0

    def _on_stop(self) -> None:
        """Trata uma condição de stop e inicia o ciclo de escrita."""
        s = self._s
        self.counts.stops += 1
        if s.f.writing and s.staged:
            for address, value in s.staged:
                self.memory[address] = value
            s.busy_left = self.geometry.write_cycles
        s.staged = []
        s.f.writing = False
        s.f.ignoring = True
        s.f.receiving = False
        s.f.sending = False
        s.sda_low = 0

    def _take_byte(self) -> bool:
        """Processa um byte completo recebido e retorna o ACK."""
        s = self._s
        value = s.b.shift
        if s.b.byte_index == 0:
            if (value >> 1) != DEVICE_ADDRESS or s.busy_left > 0:
                self.counts.nacked_addresses += 1
                s.f.ignoring = True
                s.f.receiving = False
                return False
            s.f.sending = bool(value & 1)
            s.f.writing = not s.f.sending
            return True
        if s.b.byte_index <= self.geometry.addr_bytes:
            if s.b.byte_index == 1:
                s.pointer = 0
            s.pointer = ((s.pointer << 8) | value) % self.geometry.size
            return True
        s.staged.append((s.pointer, value))
        s.pointer = self._next_pointer()
        return True

    def _drive_data_bit(self) -> None:
        """Aciona o próximo bit enviado, ou libera o bit de ACK."""
        s = self._s
        if s.b.bit_count < BYTE_BITS:
            bit = (s.b.shift >> (BYTE_BITS - 1 - s.b.bit_count)) & 1
            s.sda_low = int(bit == 0)
        else:
            s.sda_low = 0
            s.stretch_left = self.stretch_cycles

    def _on_fall(self) -> None:
        """Trata a borda de descida de SCL."""
        s = self._s
        if s.f.ignoring:
            s.sda_low = 0
            return
        if s.f.receiving and s.b.bit_count < BYTE_BITS:
            s.sda_low = 0
        if s.b.bit_count == BYTE_BITS and s.f.receiving:
            s.sda_low = int(self._take_byte())
            s.stretch_left = self.stretch_cycles
        elif s.b.bit_count == ACK_END_BIT:
            self._on_ack_end()
        elif s.f.sending:
            self._drive_data_bit()
        if (
            self.fight_bit == s.b.bit_count
            and s.f.receiving
            and s.b.byte_index == 0
        ):
            s.sda_low = 1

    def _on_ack_end(self) -> None:
        """Trata a descida de SCL que encerra o bit de acknowledge."""
        s = self._s
        s.sda_low = 0
        was_receiving = s.f.receiving
        s.b.bit_count = 0
        if was_receiving:
            s.b.byte_index += 1
            s.b.shift = 0
            if s.f.sending:
                s.f.receiving = False
                self._load_next()
        elif s.b.master_acked:
            self._load_next()
        else:
            s.f.ignoring = True
            s.f.sending = False

    def _load_next(self) -> None:
        """Coloca na linha o próximo byte a enviar, MSB primeiro."""
        s = self._s
        s.b.shift = self.memory[s.pointer]
        s.pointer = (s.pointer + 1) % self.geometry.size
        s.f.sending = True
        s.sda_low = int((s.b.shift & MSB) == 0)

    def _on_rise(self, sda: int) -> None:
        """Trata a borda de subida de SCL."""
        s = self._s
        if s.f.ignoring:
            return
        if s.b.bit_count < BYTE_BITS and s.f.receiving:
            s.b.shift = ((s.b.shift << 1) | sda) & 0xFF
        elif s.b.bit_count == BYTE_BITS and not s.f.receiving:
            s.b.master_acked = sda == 0
        s.b.bit_count += 1

    def _on_scl_high(self, sda: tuple[int, int]) -> None:
        """Detecta um start ou um stop enquanto SCL permanece alto.

        Parameters
        ----------
        sda : tuple[int, int]
            Nível anterior e atual de SDA.
        """
        if sda[0] and not sda[1]:
            self._on_start()
        elif not sda[0] and sda[1]:
            self._on_stop()

    def _dispatch(self, scl: tuple[int, int], sda: tuple[int, int]) -> None:
        """Roda o tratador do evento entre duas amostras do barramento.

        Parameters
        ----------
        scl : tuple[int, int]
            Nível anterior e atual de SCL.
        sda : tuple[int, int]
            Nível anterior e atual de SDA.
        """
        if scl[0] and scl[1]:
            self._on_scl_high(sda)
        elif scl[1] and not scl[0]:
            self._on_rise(sda[1])
        elif scl[0] and not scl[1]:
            self._on_fall()

    async def _run(self) -> None:
        """Acompanha o barramento até o fim da simulação."""
        scl_prev = 1
        sda_prev = 1
        s = self._s
        while True:
            await RisingEdge(self.dut.i_clk)
            await Timer(1, unit="ns")
            scl = int(self.dut.o_scl.value)
            sda = int(self.dut.o_sda.value)
            s.busy_left = max(s.busy_left - 1, 0)
            self._dispatch((scl_prev, scl), (sda_prev, sda))
            s.stretch_left = max(s.stretch_left - 1, 0)
            self.dut.i_slave_scl_low.value = int(s.stretch_left > 0)
            self.dut.i_slave_sda_low.value = s.sda_low
            scl_prev = scl
            sda_prev = sda
