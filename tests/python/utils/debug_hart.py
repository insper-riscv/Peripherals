"""Modelo de um hart parável, do outro lado da interface de depuração.

Executa só o que os testes do Debug Module entregam: `csrr` e `csrw` do
CSR 0x7B4 (o espelho de data0), `addi`, `lw`, `sw` e `ebreak`. As demais
palavras terminam com erro, como uma instrução ilegal.
"""

from collections.abc import Callable
from dataclasses import dataclass

import cocotb
from cocotb.triggers import ClockCycles, FallingEdge

from tests.python.utils.debug_dut import DebugHartDut

EBREAK = 0x00100073
CSR_DATA = 0x7B4
OP_SYSTEM = 0x73
OP_ADDI = 0x13
OP_LOAD = 0x03
OP_STORE = 0x23
HALT_DELAY = 3


def _signed12(value: int) -> int:
    """Estende o sinal de um imediato de 12 bits.

    Parameters
    ----------
    value : int
        Os 12 bits.

    Returns
    -------
    int
        O valor com sinal.
    """
    return value - 0x1000 if value & 0x800 else value


@dataclass
class _Flight:
    """A instrução em andamento e a contagem até a parada.

    Attributes
    ----------
    halt_wait : int
        Ciclos com haltreq em 1.
    pending : int
        Ciclos que faltam para a instrução terminar.
    instr : int
        A instrução aceita.
    ready : bool
        O modelo ofereceu aceitar uma instrução.
    """

    halt_wait: int = 0
    pending: int = 0
    instr: int = 0
    ready: bool = False


class Hart:
    """O hart e a sua memória.

    Parameters
    ----------
    dut : DebugHartDut
        O Debug Module sob teste.
    """

    def __init__(self, dut: DebugHartDut) -> None:
        self.dut = dut
        self.regs = [0] * 32
        self.memory: dict[int, int] = {}
        self.halted = False
        self.havereset = True
        self.latency = 2
        self.executed: list[int] = []
        self._flight = _Flight()

    def start(self) -> None:
        """Começa a responder à interface."""
        cocotb.start_soon(self._run())

    def reset(self) -> None:
        """Reinicia o hart, como um ndmreset faria."""
        self.halted = bool(self.dut.o_resethaltreq.value)
        self.havereset = True
        self._flight = _Flight()

    def _set(self, rd: int, value: int) -> None:
        """Escreve um registrador, menos x0.

        Parameters
        ----------
        rd : int
            O registrador.
        value : int
            O valor.
        """
        if rd:
            self.regs[rd] = value & 0xFFFFFFFF

    def _csr(self, instr: int) -> bool:
        """Executa csrr e csrw de 0x7B4.

        Parameters
        ----------
        instr : int
            A instrução.

        Returns
        -------
        bool
            Falso se a instrução é ilegal.
        """
        funct3 = (instr >> 12) & 7
        rd = (instr >> 7) & 31
        rs1 = (instr >> 15) & 31
        if instr >> 20 != CSR_DATA or funct3 not in (1, 2):
            return False
        if funct3 == 1:
            self.dut.i_data.value = self.regs[rs1]
            self.dut.i_data_we.value = 1
        else:
            self._set(rd, int(self.dut.o_data.value))
        return True

    def _addi(self, instr: int) -> bool:
        """Executa addi.

        Parameters
        ----------
        instr : int
            A instrução.

        Returns
        -------
        bool
            Sempre verdadeiro.
        """
        base = self.regs[(instr >> 15) & 31]
        self._set((instr >> 7) & 31, base + _signed12(instr >> 20))
        return True

    def _load(self, instr: int) -> bool:
        """Executa lw.

        Parameters
        ----------
        instr : int
            A instrução.

        Returns
        -------
        bool
            Falso num endereço sem memória.
        """
        base = self.regs[(instr >> 15) & 31]
        address = base + _signed12(instr >> 20)
        if address not in self.memory:
            return False
        self._set((instr >> 7) & 31, self.memory[address])
        return True

    def _store(self, instr: int) -> bool:
        """Executa sw.

        Parameters
        ----------
        instr : int
            A instrução.

        Returns
        -------
        bool
            Falso num endereço sem memória.
        """
        base = self.regs[(instr >> 15) & 31]
        offset = (instr >> 25) << 5 | (instr >> 7) & 31
        address = base + _signed12(offset)
        if address not in self.memory:
            return False
        self.memory[address] = self.regs[(instr >> 20) & 31]
        return True

    def _execute(self) -> None:
        """Termina a instrução aceita."""
        instr = self._flight.instr
        self.executed.append(instr)
        ops: dict[int, Callable[[int], bool]] = {
            OP_SYSTEM: self._csr,
            OP_ADDI: self._addi,
            OP_LOAD: self._load,
            OP_STORE: self._store,
        }
        op = ops.get(instr & 0x7F)
        ok = instr == EBREAK or (op is not None and op(instr))
        self.dut.i_instr_done.value = 1
        self.dut.i_instr_err.value = int(not ok)

    def _run_control(self) -> None:
        """Atende parada, retomada e reconhecimento de reset."""
        dut = self.dut
        flight = self._flight
        if dut.o_ackhavereset.value:
            self.havereset = False
        if not self.halted:
            flight.halt_wait = (
                flight.halt_wait + 1 if dut.o_haltreq.value else 0
            )
            self.halted = flight.halt_wait >= HALT_DELAY
        elif dut.o_resumereq.value and not flight.pending:
            self.halted = False
            flight.halt_wait = 0
            dut.i_resumeack.value = 1

    def _cycle(self) -> None:
        """Avança o modelo um ciclo, com as saídas já estáveis."""
        dut = self.dut
        dut.i_instr_done.value = 0
        dut.i_instr_err.value = 0
        dut.i_data_we.value = 0
        dut.i_resumeack.value = 0
        accepted = False
        flight = self._flight
        if flight.pending:
            flight.pending -= 1
            if not flight.pending:
                self._execute()
        elif flight.ready and dut.o_instr_valid.value:
            # A transferência acontece na próxima borda de subida, com
            # ready ainda em 1.
            accepted = True
            flight.instr = int(dut.o_instr.value)
            flight.pending = self.latency
        self._run_control()
        flight.ready = self.halted and not flight.pending
        dut.i_instr_ready.value = int(flight.ready or accepted)
        dut.i_halted.value = int(self.halted)
        dut.i_running.value = int(not self.halted)
        dut.i_havereset.value = int(self.havereset)

    async def _run(self) -> None:
        """Roda o modelo a cada borda de descida do clock."""
        self.dut.i_data.value = 0
        while True:
            self._cycle()
            await FallingEdge(self.dut.i_clk)


async def release(dut: DebugHartDut) -> Hart:
    """Aplica o reset de energização e liga o modelo de hart.

    Parameters
    ----------
    dut : DebugHartDut
        O Debug Module, já com o clock rodando.

    Returns
    -------
    Hart
        O modelo, respondendo à interface.
    """
    hart = Hart(dut)
    dut.i_rst.value = 1
    await ClockCycles(dut.i_clk, 4)
    dut.i_rst.value = 0
    await ClockCycles(dut.i_clk, 1)
    hart.start()
    return hart
