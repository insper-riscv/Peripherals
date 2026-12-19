"""O hospedeiro de um TAP JTAG, no testbench."""

from cocotb.triggers import Timer

from tests.python.utils.debug_dut import JtagPinsDut

HALF_TCK_NS = 40
IR_BITS = 5
IR_IDCODE = 0x01
IR_DTMCS = 0x10
IR_DMI = 0x11
IR_BYPASS = 0x1F
ABITS = 7
DMI_BITS = ABITS + 34
OP_READ = 1
OP_WRITE = 2
STAT_BUSY = 3
DMIRESET = 1 << 16
TRIES = 20


class Tap:
    """Move os pinos do JTAG de um projeto.

    Parameters
    ----------
    dut : JtagPinsDut
        O projeto sob teste.
    """

    def __init__(self, dut: JtagPinsDut) -> None:
        self.dut = dut
        dut.i_tck.value = 0
        dut.i_tms.value = 1
        dut.i_tdi.value = 0
        dut.i_trst_n.value = 1

    async def clock(self, tms: int, tdi: int = 0) -> int:
        """Dá um pulso de TCK.

        Parameters
        ----------
        tms : int
            Nível de TMS no pulso.
        tdi : int, optional
            Nível de TDI no pulso.

        Returns
        -------
        int
            O TDO visto antes da borda de subida.
        """
        self.dut.i_tms.value = tms
        self.dut.i_tdi.value = tdi
        await Timer(HALF_TCK_NS, unit="ns")
        tdo = str(self.dut.o_tdo.value)
        self.dut.i_tck.value = 1
        await Timer(HALF_TCK_NS, unit="ns")
        self.dut.i_tck.value = 0
        return 1 if tdo == "1" else 0

    async def reset(self) -> None:
        """Leva o TAP a Run-Test/Idle passando por Test-Logic-Reset."""
        for _ in range(5):
            await self.clock(1)
        await self.clock(0)

    async def _shift(self, value: int, bits: int) -> int:
        """Desloca bits a partir de Shift e volta a Run-Test/Idle.

        Parameters
        ----------
        value : int
            O que entra, o menos significativo primeiro.
        bits : int
            Quantos bits.

        Returns
        -------
        int
            O que saiu.
        """
        out = 0
        for i in range(bits):
            last = int(i == bits - 1)
            out |= await self.clock(last, (value >> i) & 1) << i
        await self.clock(1)
        await self.clock(0)
        return out

    async def ir(self, value: int) -> int:
        """Carrega uma instrução.

        Parameters
        ----------
        value : int
            A instrução.

        Returns
        -------
        int
            O valor capturado em Capture-IR.
        """
        for tms in (1, 1, 0, 0):
            await self.clock(tms)
        return await self._shift(value, IR_BITS)

    async def dr(self, value: int, bits: int) -> int:
        """Faz uma varredura do registrador de dados selecionado.

        Parameters
        ----------
        value : int
            O que entra.
        bits : int
            Comprimento do registrador.

        Returns
        -------
        int
            O valor capturado.
        """
        for tms in (1, 0, 0):
            await self.clock(tms)
        return await self._shift(value, bits)


class Dmi:
    """Acessos à DMI por um TAP, como um depurador os faz.

    Parameters
    ----------
    tap : Tap
        O TAP, já em Run-Test/Idle.
    """

    def __init__(self, tap: Tap) -> None:
        self.tap = tap

    async def scan(self, address: int, data: int, op: int) -> tuple[int, int]:
        """Faz uma varredura de dmi.

        Parameters
        ----------
        address : int
            Endereço do próximo acesso.
        data : int
            Dado do próximo acesso.
        op : int
            Operação do próximo acesso.

        Returns
        -------
        tuple of (int, int)
            O dado e o estado (op) do acesso anterior.
        """
        word = address << 34 | data << 2 | op
        out = await self.tap.dr(word, DMI_BITS)
        return (out >> 2) & 0xFFFFFFFF, out & 3

    async def access(self, address: int, data: int, op: int) -> int:
        """Faz um acesso e espera a resposta.

        Parameters
        ----------
        address : int
            Endereço.
        data : int
            Dado de escrita.
        op : int
            Leitura ou escrita.

        Returns
        -------
        int
            O dado lido.

        Raises
        ------
        TimeoutError
            A DMI continuou ocupada.
        """
        await self.scan(address, data, op)
        for _ in range(TRIES):
            out, status = await self.scan(address, 0, 0)
            if status != STAT_BUSY:
                return out
            await self.tap.ir(IR_DTMCS)
            await self.tap.dr(DMIRESET, 32)
            await self.tap.ir(IR_DMI)
        message = f"the DMI stayed busy at address {address:#x}"
        raise TimeoutError(message)

    async def read(self, address: int) -> int:
        """Lê um registrador do Debug Module.

        Parameters
        ----------
        address : int
            Endereço na DMI.

        Returns
        -------
        int
            O valor.
        """
        return await self.access(address, 0, OP_READ)

    async def write(self, address: int, data: int) -> None:
        """Escreve um registrador do Debug Module.

        Parameters
        ----------
        address : int
            Endereço na DMI.
        data : int
            Valor.
        """
        await self.access(address, data, OP_WRITE)
