"""A sonda: amostra os pinos e reconstrói os pacotes de cada modo."""

import itertools
from dataclasses import dataclass, field

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.trace.dut import PinsDut
from tests.python.unittests.trace.packets import (
    IDLE_NTRACE,
    LENGTH_MASK,
    MSEO_END,
    NULL_ALIGN,
)

WIDTHS = {8: 1, 9: 2, 10: 4, 11: 8, 12: 16}
UART_FRAME = 10


@dataclass(eq=False)
class Probe:
    """Guarda (TRC_CLK, TRC_DATA) a cada ciclo do clock."""

    dut: PinsDut
    samples: list[tuple[int, int]] = field(
        default_factory=list[tuple[int, int]]
    )

    def start(self) -> None:
        """Comece a amostrar."""
        cocotb.start_soon(self._run())

    async def _run(self) -> None:
        """Amostre depois de cada borda."""
        while True:
            await RisingEdge(self.dut.i_clk)
            await Timer(8, unit="ns")
            clock = int(self.dut.o_trc_clk.value)
            self.samples.append((clock, int(self.dut.o_trc_data.value)))


def parallel_bits(samples: list[tuple[int, int]], width: int) -> list[int]:
    """Bits amostrados nas duas bordas de TRC_CLK, na ordem de envio."""
    bits: list[int] = []
    for before, now in itertools.pairwise(samples):
        if before[0] != now[0]:
            bits += [(now[1] >> i) & 1 for i in range(width)]
    return bits


def _byte(bits: list[int], at: int) -> int:
    """O byte a partir do bit at."""
    end = at + 8
    return sum(bit << i for i, bit in enumerate(bits[at:end]))


def etrace_from_bits(bits: list[int], source_bytes: int = 0) -> list[bytes]:
    """Ache o alinhamento e devolva os pacotes da E-Trace."""
    found: list[bytes] = []
    at, aligned = 0, False
    while at + 8 <= len(bits):
        if not aligned:
            if bits[at]:
                aligned = True
            at += 1
            continue
        header = _byte(bits, at)
        length = header & LENGTH_MASK
        if header == NULL_ALIGN:
            at += 8
        elif not length:
            aligned = False
            at += 8
        else:
            size = 1 + source_bytes + length
            found.append(bytes(_byte(bits, at + 8 * i) for i in range(size)))
            at += 8 * size
    return found


def ntrace_from_bits(bits: list[int]) -> list[bytes]:
    """Ache o começo de cada mensagem da N-Trace e devolva os bytes."""
    found: list[bytes] = []
    current = bytearray()
    at = 0
    while at + 8 <= len(bits):
        if not current and bits[at]:
            at += 1
            continue
        byte = _byte(bits, at)
        at += 8
        if not current and byte == IDLE_NTRACE:
            continue
        current.append(byte)
        if byte & MSEO_END == MSEO_END:
            found.append(bytes(current))
            current.clear()
    return found


def uart_bytes(levels: list[int], period: int) -> bytes:
    """Decodifique os bytes 8N1 com period ciclos por bit."""
    found = bytearray()
    at = 1
    while at + UART_FRAME * period <= len(levels):
        if not (levels[at - 1] == 1 and levels[at] == 0):
            at += 1
            continue
        bits = [levels[at + period // 2 + i * period] for i in range(9)]
        found.append(sum(bit << i for i, bit in enumerate(bits[1:])))
        at += period // 2 + 9 * period
    return bytes(found)


def manchester_messages(levels: list[int], period: int) -> list[bytes]:
    """Decodifique as mensagens entre início e parada."""
    found: list[bytes] = []
    at = 1
    while at < len(levels):
        if not (levels[at - 1] == 0 and levels[at] == 1):
            at += 1
            continue
        bits: list[int] = []
        cell = at + period // 2 + 2 * period
        while cell + period < len(levels):
            first, second = levels[cell], levels[cell + period]
            if first == second:
                break
            bits.append(first)
            cell += 2 * period
        data = bytes(_byte(bits, i) for i in range(0, len(bits), 8))
        found.append(data)
        at = cell + period  # Segunda metade da parada
    return found
