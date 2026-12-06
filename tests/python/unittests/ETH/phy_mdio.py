"""Lado MDIO comportamental de um PHY, para os testes do mestre MDIO."""

import cocotb
from cocotb.triggers import RisingEdge

from tests.python.unittests.dut import Dut

PREAMBLE_ONES = 32
OPCODE_READ = 2
OPCODE_WRITE = 1
FIELD_BITS = 12
DATA_BITS = 16


class MdioPhy:
    """PHY que responde a quadros Clause 22 em um dado endereço.

    Inicia o modelo nos pinos MDC e MDIO do projeto.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    address : int
        Endereço de PHY ao qual o modelo responde.
    regs : dict[int, int]
        Banco de registradores inicial.

    Attributes
    ----------
    regs : dict[int, int]
        Banco de registradores do PHY.
    frames : list[tuple[int, int, int]]
        Cada quadro visto como (opcode, endereço do PHY, endereço do
        registrador).
    """

    def __init__(self, dut: Dut, address: int, regs: dict[int, int]) -> None:
        self.regs = regs
        self.frames: list[tuple[int, int, int]] = []
        self._dut = dut
        self._address = address
        self._phy_out = 1
        dut.i_mdio.value = 1
        cocotb.start_soon(self._line())
        cocotb.start_soon(self._protocol())

    async def _line(self) -> None:
        """Resolve o MDIO: o mestre quando ele conduz, senão o PHY."""
        while True:
            await RisingEdge(self._dut.i_clk)
            if int(self._dut.o_mdio_oe.value):
                self._dut.i_mdio.value = int(self._dut.o_mdio_out.value)
            else:
                self._dut.i_mdio.value = self._phy_out

    async def _sample(self) -> int:
        """Devolve o bit do mestre na próxima borda de subida de MDC.

        Returns
        -------
        int
            O nível da linha que o mestre conduz, 1 se estiver solto.
        """
        await RisingEdge(self._dut.o_mdc)
        if int(self._dut.o_mdio_oe.value):
            return int(self._dut.o_mdio_out.value)
        return 1

    async def _header(self) -> tuple[int, int, int]:
        """Espera o início de um quadro e lê o opcode e os endereços.

        Returns
        -------
        tuple[int, int, int]
            Opcode, endereço do PHY e endereço do registrador.
        """
        ones = 0
        while True:
            bit = await self._sample()
            if bit:
                ones += 1
            elif ones >= PREAMBLE_ONES and await self._sample():
                break
            else:
                ones = 0
        fields = 0
        for _ in range(FIELD_BITS):
            fields = (fields << 1) | await self._sample()
        return fields >> 10, (fields >> 5) & 0x1F, fields & 0x1F

    async def _read_reply(self, reg: int) -> None:
        """Conduz o turnaround e os dados de uma leitura."""
        value = self.regs.get(reg, 0)
        # O PHY conduz após uma borda de subida; o mestre amostra após.
        await RisingEdge(self._dut.o_mdc)
        self._phy_out = 0
        for index in range(DATA_BITS):
            await RisingEdge(self._dut.o_mdc)
            self._phy_out = (value >> (DATA_BITS - 1 - index)) & 1
        await RisingEdge(self._dut.o_mdc)
        self._phy_out = 1

    async def _write_frame(self, phy: int, reg: int) -> None:
        """Recebe o turnaround e os dados de uma escrita.

        Parameters
        ----------
        phy : int
            Endereço do PHY do quadro.
        reg : int
            Endereço do registrador do quadro.
        """
        await self._sample()
        await self._sample()
        value = 0
        for _ in range(DATA_BITS):
            value = (value << 1) | await self._sample()
        if phy == self._address:
            self.regs[reg] = value

    async def _protocol(self) -> None:
        """Atende quadros para sempre."""
        while True:
            opcode, phy, reg = await self._header()
            self.frames.append((opcode, phy, reg))
            if opcode == OPCODE_READ and phy == self._address:
                await self._read_reply(reg)
            elif opcode == OPCODE_WRITE:
                await self._write_frame(phy, reg)
