"""Testa o receptor infravermelho.

Cobre quadros NEC, repeats, ruído, larguras brutas e IRQ.
"""

import cocotb
from cocotb.triggers import Timer

from tests.python.unittests.IR import nec
from tests.python.unittests.IR.registers import (
    CTRL,
    CTRL_DEFAULT,
    CTRL_EN,
    CTRL_FLUSH,
    CTRL_FRAME_IE,
    DATA,
    FRAME_EXT,
    FRAME_REPEAT,
    RAW_MARK,
    RAW_SPACE,
    STAT_FRAME_ERR,
    STAT_LEVEL_SHIFT,
    STAT_NOT_EMPTY,
    STAT_RAW_NEW,
    STATUS,
)
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal
from tests.python.utils.dut import IrDut
from tests.python.utils.rng import seeded

PERIOD_NS = 1000
GAP_US = 20000.0
SETTLE = 100
WIDTH_TOL = 3


def eq(actual: int, expected: int, message: str = "") -> None:
    """Falha o teste em andamento se dois valores diferem.

    Parameters
    ----------
    actual : int
        O valor observado.
    expected : int
        O valor esperado.
    message : str
        Texto da falha.
    """
    try:
        check_equal(actual, expected)
    except AssertionError as error:
        raise AssertionError(f"{message}: {error}") from error


async def start(dut: IrDut, ctrl: int = CTRL_DEFAULT) -> None:
    """Reinicia o projeto, deixa o pino ocioso e habilita o receptor.

    Parameters
    ----------
    dut : IrDut
        O projeto sob teste.
    ctrl : int
        Valor escrito no registrador de controle.
    """
    dut.i_irda_rxd.value = 1
    await bus.reset(dut, period_ns=PERIOD_NS)
    await bus.write(dut, CTRL, ctrl)
    await bus.cycles(dut, 10)


def word(address: int, command: int, flags: int = 0) -> int:
    """Empacota um quadro como o registrador de dados o mostra.

    Parameters
    ----------
    address : int
        Endereço de 16 bits.
    command : int
        Comando de 8 bits.
    flags : int
        Bits de repeat e extended.

    Returns
    -------
    int
        O valor do registrador de dados.
    """
    return address | (command << 16) | flags


async def send(dut: IrDut, levels: list[nec.Level]) -> None:
    """Toca os níveis, espera o intervalo e deixa a lógica assentar.

    Parameters
    ----------
    dut : IrDut
        O projeto sob teste.
    levels : list[nec.Level]
        Níveis a tocar.
    """
    await nec.play(dut, levels, GAP_US)
    await bus.cycles(dut, SETTLE)


async def level(dut: IrDut) -> int:
    """Devolve o nível da FIFO a partir do registrador de status.

    Parameters
    ----------
    dut : IrDut
        O projeto sob teste.

    Returns
    -------
    int
        Número de quadros guardados.
    """
    status = await bus.read(dut, STATUS)
    return (status >> STAT_LEVEL_SHIFT) & 0xFF


@cocotb.test()
async def test_reset_state(dut: IrDut) -> None:
    """Verifica o receptor desligado, vazio e quieto após o reset."""
    await start(dut, 0)
    eq(await bus.read(dut, CTRL), 0, "ctrl")
    eq(int(dut.o_irq.value), 0, "irq")
    eq(await bus.read(dut, DATA), 0, "data")
    eq(await level(dut), 0, "level")


@cocotb.test()
async def test_standard_frame(dut: IrDut) -> None:
    """Verifica a decodificação do quadro com complemento."""
    await start(dut)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False)))
    status = await bus.read(dut, STATUS)
    check(status & STAT_NOT_EMPTY != 0, "not empty")
    eq(int(dut.o_irq.value), 1, "irq")
    eq(await bus.read(dut, DATA), word(0x0004, 0xA5), "frame")
    eq(await level(dut), 0, "popped")
    eq(await bus.read(dut, DATA), 0, "empty reads zero")
    eq(int(dut.o_irq.value), 0, "irq cleared")


@cocotb.test()
async def test_extended_frame(dut: IrDut) -> None:
    """Verifica que o endereço de 16 bits sai como estendido."""
    await start(dut)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x1234, 0x0F, True)))
    eq(await bus.read(dut, DATA), word(0x1234, 0x0F, FRAME_EXT), "frame")


@cocotb.test()
async def test_extended_disabled(dut: IrDut) -> None:
    """Verifica que, sem o modo estendido, o quadro é um erro."""
    await start(dut, CTRL_EN | CTRL_FRAME_IE)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x1234, 0x0F, True)))
    eq(await level(dut), 0, "no frame")
    status = await bus.read(dut, STATUS)
    check(status & STAT_FRAME_ERR != 0, "error flag")


@cocotb.test()
async def test_repeat(dut: IrDut) -> None:
    """Verifica que os repeats repetem endereço e comando do quadro."""
    await start(dut)
    levels = nec.frame_levels(nec.frame_bytes(0x40, 0x12, False))
    await nec.play(dut, levels, 40000.0)
    for _ in range(3):
        await nec.play(dut, nec.repeat_levels(), 96000.0)
    await bus.cycles(dut, SETTLE)
    eq(await level(dut), 4, "level")
    eq(await bus.read(dut, DATA), word(0x40, 0x12), "first")
    for index in range(3):
        eq(
            await bus.read(dut, DATA),
            word(0x40, 0x12, FRAME_REPEAT),
            f"repeat {index}",
        )


@cocotb.test()
async def test_repeat_without_frame(dut: IrDut) -> None:
    """Verifica que um repeat sem quadro anterior é um erro."""
    await start(dut)
    await send(dut, nec.repeat_levels())
    eq(await level(dut), 0, "level")
    status = await bus.read(dut, STATUS)
    check(status & STAT_FRAME_ERR != 0, "error flag")


@cocotb.test()
async def test_bad_complement(dut: IrDut) -> None:
    """Verifica que um comando de complemento errado é descartado."""
    await start(dut)
    data = nec.frame_bytes(0x04, 0xA5, False)
    data[3] ^= 0x01
    await send(dut, nec.frame_levels(data))
    eq(await level(dut), 0, "level")
    status = await bus.read(dut, STATUS)
    check(status & STAT_FRAME_ERR != 0, "error flag")
    await bus.write(dut, STATUS, STAT_FRAME_ERR)
    status = await bus.read(dut, STATUS)
    eq(status & STAT_FRAME_ERR, 0, "flag cleared by writing one")
    await send(dut, nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False)))
    eq(await bus.read(dut, DATA), word(0x0004, 0xA5), "next frame")


@cocotb.test()
async def test_truncated_frame_recovers(dut: IrDut) -> None:
    """Verifica que um quadro truncado expira e o próximo funciona."""
    await start(dut)
    levels = nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False))
    await send(dut, levels[:30])
    status = await bus.read(dut, STATUS)
    check(status & STAT_FRAME_ERR != 0, "error flag")
    eq(await level(dut), 0, "level")
    await send(dut, levels)
    eq(await bus.read(dut, DATA), word(0x0004, 0xA5), "next frame")


@cocotb.test()
async def test_wrong_widths(dut: IrDut) -> None:
    """Verifica que um espaço fora das duas faixas malforma o quadro."""
    await start(dut)
    levels = nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False))
    levels[7] = (False, 1100.0)
    await send(dut, levels)
    eq(await level(dut), 0, "level")
    status = await bus.read(dut, STATUS)
    check(status & STAT_FRAME_ERR != 0, "error flag")


@cocotb.test()
async def test_jitter_and_glitches(dut: IrDut) -> None:
    """Verifica a decodificação com jitter na tolerância e glitches."""
    await start(dut)
    rng = seeded(0x1CE)
    for index in range(4):
        data = nec.frame_bytes(index * 17 + 1, 0xFF - index * 31, False)
        levels = nec.frame_levels(data, rng, 0.12)
        # Glitches de 8 us, abaixo do filtro, num mark e num espaço.
        mark = levels[6]
        space = levels[7]
        noisy = levels[:6]
        noisy += [(True, mark[1] / 2), (False, 8.0), (True, mark[1] / 2)]
        noisy += [(False, space[1] / 2), (True, 8.0), (False, space[1] / 2)]
        noisy += levels[8:]
        await send(dut, noisy)
        eq(
            await bus.read(dut, DATA),
            word(index * 17 + 1, 0xFF - index * 31),
            f"frame {index}",
        )


@cocotb.test()
async def test_noise_outside_frame(dut: IrDut) -> None:
    """Verifica que pulsos que não são líder são ignorados sem erro."""
    await start(dut)
    for width in (300.0, 1500.0, 3000.0, 20000.0):
        await send(dut, [(True, width)])
    eq(await level(dut), 0, "level")
    status = await bus.read(dut, STATUS)
    eq(status & STAT_FRAME_ERR, 0, "no error flag")
    await send(dut, nec.frame_levels(nec.frame_bytes(0x07, 0x09, False)))
    eq(await bus.read(dut, DATA), word(0x07, 0x09), "frame after noise")


@cocotb.test()
async def test_disabled_ignores_frames(dut: IrDut) -> None:
    """Verifica que, com o bit enable desligado, nada é decodificado."""
    await start(dut, 0)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False)))
    eq(await level(dut), 0, "level")
    await bus.write(dut, CTRL, CTRL_DEFAULT)
    await bus.cycles(dut, 10)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False)))
    eq(await bus.read(dut, DATA), word(0x0004, 0xA5), "enabled")


@cocotb.test()
async def test_flush_and_irq_mask(dut: IrDut) -> None:
    """Verifica o flush da FIFO e a máscara da interrupção."""
    await start(dut, CTRL_EN)
    await send(dut, nec.frame_levels(nec.frame_bytes(0x04, 0xA5, False)))
    eq(await level(dut), 1, "level")
    eq(int(dut.o_irq.value), 0, "masked")
    await bus.write(dut, CTRL, CTRL_EN | CTRL_FRAME_IE)
    await bus.cycles(dut, 2)
    eq(int(dut.o_irq.value), 1, "unmasked")
    await bus.write(dut, CTRL, CTRL_EN | CTRL_FRAME_IE | CTRL_FLUSH)
    await bus.cycles(dut, 2)
    eq(await level(dut), 0, "flushed")
    eq(int(dut.o_irq.value), 0, "irq off")
    eq(await bus.read(dut, CTRL), CTRL_EN | CTRL_FRAME_IE, "flush reads 0")


@cocotb.test()
async def test_raw_widths(dut: IrDut) -> None:
    """Verifica que os registradores brutos guardam mark e espaço."""
    await start(dut)
    await bus.write(dut, STATUS, STAT_RAW_NEW)
    await nec.play(dut, [(True, 1000.0), (False, 2500.0), (True, 700.0)])
    await bus.cycles(dut, 60)
    status = await bus.read(dut, STATUS)
    check(status & STAT_RAW_NEW != 0, "raw new")
    mark = await bus.read(dut, RAW_MARK)
    space = await bus.read(dut, RAW_SPACE)
    check(abs(mark - 700) <= WIDTH_TOL, f"mark {mark}")
    check(abs(space - 2500) <= WIDTH_TOL, f"space {space}")
    await bus.write(dut, STATUS, STAT_RAW_NEW)
    status = await bus.read(dut, STATUS)
    eq(status & STAT_RAW_NEW, 0, "raw new cleared")
    await Timer(1, unit="us")
