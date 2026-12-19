"""Testa o DTM por JTAG e o Debug Module contra um modelo de hart."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

from tests.python.utils.check import check
from tests.python.utils.debug_dut import JtagDebugDut
from tests.python.utils.debug_hart import EBREAK, Hart, release
from tests.python.utils.jtag_tap import (
    ABITS,
    DMI_BITS,
    DMIRESET,
    IR_BYPASS,
    IR_DMI,
    IR_DTMCS,
    IR_IDCODE,
    OP_READ,
    STAT_BUSY,
    Dmi,
    Tap,
)

DATA0 = 0x04
DMCONTROL = 0x10
DMSTATUS = 0x11
HARTINFO = 0x12
ABSTRACTCS = 0x16
COMMAND = 0x17
ABSTRACTAUTO = 0x18
PROGBUF0 = 0x20
SBCS = 0x38
HALTSUM0 = 0x40

DMACTIVE = 1
NDMRESET = 1 << 1
CLRRESETHALT = 1 << 2
SETRESETHALT = 1 << 3
ACKHAVERESET = 1 << 28
RESUMEREQ = 1 << 30
HALTREQ = 1 << 31
ALLHALTED = 1 << 9
ALLRUNNING = 1 << 11
ALLRESUMEACK = 1 << 17
ALLHAVERESET = 1 << 19
IMPEBREAK = 1 << 22

TRANSFER = 1 << 17
WRITE = 1 << 16
POSTEXEC = 1 << 18
AARSIZE32 = 2 << 20
BUSY = 1 << 12
ERR_BUSY = 1
ERR_NOTSUP = 2
ERR_EXCEPTION = 3
ERR_HALTRESUME = 4

# lw s0, 0(s0), sw s1, 0(s0) e addi s0, s0, 4
LW_S0_S0 = 0x00042403
SW_S1_S0 = 0x00942023
ADDI_S0_4 = 0x00440413
LW_S1_S0 = 0x00042483


async def setup(dut: JtagDebugDut) -> tuple[Tap, Dmi, Hart]:
    """Liga o clock, reseta o bloco e ativa o Debug Module.

    Parameters
    ----------
    dut : JtagDebugDut
        O projeto sob teste.

    Returns
    -------
    tuple of (Tap, Dmi, Hart)
        O TAP com dmi selecionado, os acessos e o hart.
    """
    cocotb.start_soon(Clock(dut.i_clk, 10, unit="ns").start())
    tap = Tap(dut)
    hart = await release(dut)
    await tap.reset()
    await tap.ir(IR_DMI)
    dmi = Dmi(tap)
    await dmi.write(DMCONTROL, DMACTIVE)
    return tap, dmi, hart


async def halt(dmi: Dmi) -> None:
    """Para o hart e confere que parou.

    Parameters
    ----------
    dmi : Dmi
        Os acessos.
    """
    await dmi.write(DMCONTROL, HALTREQ | DMACTIVE)
    status = await dmi.read(DMSTATUS)
    check(status & ALLHALTED != 0, f"hart not halted: {status:#x}")
    await dmi.write(DMCONTROL, DMACTIVE)


def cmderr(value: int) -> int:
    """Devolve o campo cmderr de abstractcs.

    Parameters
    ----------
    value : int
        O registrador lido.

    Returns
    -------
    int
        O código de erro.
    """
    return (value >> 8) & 7


async def read_gpr(dmi: Dmi, reg: int) -> int:
    """Lê um registrador do hart por um comando abstrato.

    Parameters
    ----------
    dmi : Dmi
        Os acessos.
    reg : int
        Número do registrador.

    Returns
    -------
    int
        O valor.
    """
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | 0x1000 | reg)
    return await dmi.read(DATA0)


async def write_gpr(dmi: Dmi, reg: int, value: int) -> None:
    """Escreve um registrador do hart por um comando abstrato.

    Parameters
    ----------
    dmi : Dmi
        Os acessos.
    reg : int
        Número do registrador.
    value : int
        O valor.
    """
    await dmi.write(DATA0, value)
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | WRITE | 0x1000 | reg)


@cocotb.test()
async def tap_registers(dut: JtagDebugDut) -> None:
    """IDCODE, BYPASS, dtmcs e o reset do TAP."""
    tap, _, _ = await setup(dut)
    await tap.reset()
    idcode = await tap.dr(0, 32)
    check(idcode == 0x10000001, f"IDCODE after reset: {idcode:#x}")
    captured = await tap.ir(IR_IDCODE)
    check(captured == 1, f"Capture-IR: {captured:#x}")
    await tap.ir(IR_BYPASS)
    out = await tap.dr(0b1011, 5)
    check(out == 0b10110, f"BYPASS delays one bit: {out:#b}")
    await tap.ir(IR_DTMCS)
    dtmcs = await tap.dr(0, 32)
    check(dtmcs & 0xF == 1, f"dtmcs.version: {dtmcs:#x}")
    check((dtmcs >> 4) & 0x3F == ABITS, f"dtmcs.abits: {dtmcs:#x}")
    dut.i_trst_n.value = 0
    await tap.clock(1)
    dut.i_trst_n.value = 1
    await tap.clock(0)
    check(await tap.dr(0, 32) == 0x10000001, "TRST selects IDCODE again")


@cocotb.test()
async def busy_is_sticky(dut: JtagDebugDut) -> None:
    """Capturar cedo demais responde ocupado até dmireset."""
    tap, dmi, _ = await setup(dut)
    # Uma leitura seguida de capturas sem tempo para a resposta: o
    # clock do sistema fica parado em relação ao TCK com um TCK rápido.
    await dmi.scan(DMSTATUS, 0, OP_READ)
    dut.i_rst.value = 1
    await dmi.scan(DMSTATUS, 0, OP_READ)
    _, status = await dmi.scan(DMSTATUS, 0, 0)
    check(status == STAT_BUSY, f"expected busy, got {status}")
    dut.i_rst.value = 0
    _, status = await dmi.scan(DMSTATUS, 0, 0)
    check(status == STAT_BUSY, "busy stays until dmireset")
    await tap.ir(IR_DTMCS)
    dtmcs = await tap.dr(DMIRESET, 32)
    check((dtmcs >> 10) & 3 == STAT_BUSY, f"dtmcs.dmistat: {dtmcs:#x}")
    await tap.ir(IR_DMI)
    _, status = await dmi.scan(DMSTATUS, 0, 0)
    check(status == 0, f"busy cleared by dmireset, got {status}")
    check(DMI_BITS == ABITS + 34, "dmi width")


@cocotb.test()
async def status_and_control(dut: JtagDebugDut) -> None:
    """Versão, parada, retomada, reset e parada no reset."""
    _, dmi, hart = await setup(dut)
    status = await dmi.read(DMSTATUS)
    check(status & 0xF == 3, f"version 1.0: {status:#x}")
    check(status & IMPEBREAK != 0, "implicit ebreak")
    check(status & ALLRUNNING != 0, "running after reset")
    check(status & ALLHAVERESET != 0, "havereset after reset")
    await dmi.write(DMCONTROL, ACKHAVERESET | DMACTIVE)
    check(await dmi.read(DMSTATUS) & ALLHAVERESET == 0, "acknowledged")
    check(await dmi.read(HARTINFO) == 0x002017B4, "hartinfo")
    check(await dmi.read(SBCS) == 0, "no system bus access")
    await halt(dmi)
    check(await dmi.read(HALTSUM0) == 1, "haltsum0")
    await dmi.write(DMCONTROL, RESUMEREQ | DMACTIVE)
    status = await dmi.read(DMSTATUS)
    check(status & ALLRUNNING != 0, f"resumed: {status:#x}")
    check(status & ALLRESUMEACK != 0, "resumeack")
    await dmi.write(DMCONTROL, SETRESETHALT | DMACTIVE)
    await dmi.write(DMCONTROL, NDMRESET | DMACTIVE)
    check(dut.o_ndmreset.value == 1, "ndmreset reaches the system")
    hart.reset()
    await dmi.write(DMCONTROL, DMACTIVE)
    status = await dmi.read(DMSTATUS)
    check(status & ALLHALTED != 0, f"halted out of reset: {status:#x}")
    await dmi.write(DMCONTROL, CLRRESETHALT | DMACTIVE)
    await dmi.write(DMCONTROL, 0)
    check(await dmi.read(DMSTATUS) == 0, "inactive module reads zero")
    check(await dmi.read(DMCONTROL) == 0, "dmactive reads zero")


@cocotb.test()
async def abstract_commands(dut: JtagDebugDut) -> None:
    """Registradores por comando abstrato e os erros dele."""
    _, dmi, hart = await setup(dut)
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | 0x1008)
    value = await dmi.read(ABSTRACTCS)
    check(cmderr(value) == ERR_HALTRESUME, f"running hart: {value:#x}")
    check(value & 0xF == 1 and (value >> 24) == 8, "datacount, progbufsize")
    await dmi.write(ABSTRACTCS, 7 << 8)
    await halt(dmi)
    for reg, word in ((1, 0x11223344), (8, 0xCAFE0000), (31, 0xFFFFFFFF)):
        await write_gpr(dmi, reg, word)
        check(hart.regs[reg] == word, f"x{reg}: {hart.regs[reg]:#x}")
        check(await read_gpr(dmi, reg) == word, f"read back of x{reg}")
    for command in (
        AARSIZE32 | TRANSFER | 0x07B0,
        3 << 20 | TRANSFER | 0x1008,
        AARSIZE32 | TRANSFER | 1 << 19 | 0x1008,
        2 << 24 | AARSIZE32 | TRANSFER | 0x1008,
    ):
        await dmi.write(COMMAND, command)
        value = await dmi.read(ABSTRACTCS)
        check(cmderr(value) == ERR_NOTSUP, f"{command:#x}: {value:#x}")
        await dmi.write(ABSTRACTCS, 7 << 8)


@cocotb.test()
async def program_buffer(dut: JtagDebugDut) -> None:
    """Memória pelo buffer de programa, abstractauto e exceções."""
    _, dmi, hart = await setup(dut)
    await halt(dmi)
    hart.memory = {0x100 + 4 * i: 0x1000 + i for i in range(8)}
    for index, word in enumerate((LW_S1_S0, ADDI_S0_4, EBREAK)):
        await dmi.write(PROGBUF0 + index, word)
    check(await dmi.read(PROGBUF0 + 1) == ADDI_S0_4, "progbuf reads back")
    await write_gpr(dmi, 8, 0x100)
    await dmi.write(COMMAND, AARSIZE32 | POSTEXEC)
    # Lê s1 e executa o buffer de novo, repetido por abstractauto.
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | POSTEXEC | 0x1009)
    await dmi.write(ABSTRACTAUTO, 1)
    words = [await dmi.read(DATA0) for _ in range(5)]
    check(words == [0x1000 + i for i in range(5)], f"block read: {words}")
    await dmi.write(ABSTRACTAUTO, 0)
    check(cmderr(await dmi.read(ABSTRACTCS)) == 0, "no error in the block")
    # Escrita com impebreak: o buffer cheio não precisa de ebreak.
    for index in range(8):
        await dmi.write(PROGBUF0 + index, SW_S1_S0 if not index else ADDI_S0_4)
    await write_gpr(dmi, 8, 0x100)
    await write_gpr(dmi, 9, 0xAAAA5555)
    hart.executed.clear()
    await dmi.write(COMMAND, AARSIZE32 | POSTEXEC)
    check(cmderr(await dmi.read(ABSTRACTCS)) == 0, "full buffer")
    check(len(hart.executed) == 8, f"eight words: {len(hart.executed)}")
    check(hart.memory[0x100] == 0xAAAA5555, "stored")
    await dmi.write(PROGBUF0, LW_S0_S0)
    await write_gpr(dmi, 8, 0x9000)
    hart.executed.clear()
    await dmi.write(COMMAND, AARSIZE32 | POSTEXEC)
    value = await dmi.read(ABSTRACTCS)
    check(cmderr(value) == ERR_EXCEPTION, f"exception: {value:#x}")
    check(len(hart.executed) == 1, "stops at the failing instruction")


@cocotb.test()
async def busy_command(dut: JtagDebugDut) -> None:
    """Acessos durante um comando marcam cmderr ocupado."""
    _, dmi, hart = await setup(dut)
    await halt(dmi)
    hart.latency = 4000
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | 0x1008)
    check(await dmi.read(ABSTRACTCS) & BUSY != 0, "busy")
    await dmi.write(DATA0, 5)
    await ClockCycles(dut.i_clk, 4200)
    value = await dmi.read(ABSTRACTCS)
    check(value & BUSY == 0, "finished")
    check(cmderr(value) == ERR_BUSY, f"busy error: {value:#x}")
    await dmi.write(COMMAND, AARSIZE32 | TRANSFER | WRITE | 0x1009)
    check(hart.regs[9] == 0, "ignored while cmderr is set")
