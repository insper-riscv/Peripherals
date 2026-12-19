"""Produtor e consumidor do fluxo de trace, ciclo a ciclo.

As entradas mudam 1 ns depois da borda e o ready é amostrado 3 ns
depois, com todos os produtores já parados.
"""

from dataclasses import dataclass, field
from random import Random

import cocotb
from cocotb.handle import LogicObject
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.trace.dut import StreamPort
from tests.python.utils.check import check
from tests.python.utils.dut import ClockedDut

TIMEOUT = 20_000  # Ciclos sem ready até desistir
BEAT = 4  # Bytes por transferência


def idle(port: StreamPort) -> None:
    """Ponha o fluxo em repouso."""
    port.valid.value = 0
    port.last.value = 0
    port.bytes.value = 0
    port.data.value = 0


async def send(
    dut: ClockedDut, port: StreamPort, ready: LogicObject, data: bytes
) -> None:
    """Envie um pacote inteiro, com o ready de cada transferência."""
    for start in range(0, len(data), BEAT):
        end = start + BEAT
        chunk = data[start:end]
        port.valid.value = 1
        port.last.value = int(start + BEAT >= len(data))
        port.bytes.value = len(chunk) - 1
        port.data.value = int.from_bytes(chunk, "little")
        for _ in range(TIMEOUT):
            await Timer(2, unit="ns")
            taken = int(ready.value) == 1
            await RisingEdge(dut.i_clk)
            await Timer(1, unit="ns")
            if taken:
                break
        else:
            check(False, "o produtor ficou sem ready")
    port.valid.value = 0


@dataclass(eq=False)
class Consumer:
    """Recebe o fluxo de saída, com pausas aleatórias ou sem elas."""

    dut: ClockedDut
    port: StreamPort
    ready: LogicObject
    pause: float = 0.0
    packets: list[bytes] = field(default_factory=list[bytes])
    partial: bytearray = field(default_factory=bytearray)

    def start(self) -> None:
        """Comece a consumir."""
        cocotb.start_soon(self._run())

    async def _run(self) -> None:
        """Dirige o ready e junta as transferências aceitas."""
        rng = Random(7)
        self.ready.value = 0
        while True:
            await RisingEdge(self.dut.i_clk)
            await Timer(1, unit="ns")
            accept = rng.random() >= self.pause
            self.ready.value = int(accept)
            await Timer(6, unit="ns")
            if accept and int(self.port.valid.value) == 1:
                self._take()

    def _take(self) -> None:
        """Guarde os bytes da transferência corrente."""
        count = int(self.port.bytes.value) + 1
        word = int(self.port.data.value).to_bytes(BEAT, "little")
        self.partial += word[:count]
        if int(self.port.last.value) == 1:
            self.packets.append(bytes(self.partial))
            self.partial.clear()

    def bytes_seen(self) -> bytes:
        """Todos os bytes dos pacotes recebidos."""
        return b"".join(self.packets)
