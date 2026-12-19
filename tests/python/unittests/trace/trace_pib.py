"""O PIB leva os pacotes aos pinos em todos os modos (P1.18 e 1.23)."""

import itertools

import cocotb

from tests.python.unittests.trace.dut import PibDut
from tests.python.unittests.trace.packets import etrace_packet, payload
from tests.python.unittests.trace.probe import (
    WIDTHS,
    Probe,
    etrace_from_bits,
    manchester_messages,
    parallel_bits,
    uart_bytes,
)
from tests.python.unittests.trace.stream import idle, send
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal

CONTROL, IMPL = 0, 1
ACTIVE, ENABLE, EMPTY = 1, 2, 8
CENTER, CALIBRATE = 1 << 8, 1 << 9
MODE_LSB, DIVIDER_LSB = 4, 16
MANCHESTER, UART = 4, 5
SERIAL_DIVIDER = 3
CALIBRATION = {
    8: bytes.fromhex("aa5500ff"),
    9: bytes.fromhex("6666cc33"),
    10: bytes.fromhex("5a5af00f"),
    11: bytes.fromhex("aa5500ff"),
    12: bytes.fromhex("aaaa55550000ffff"),
}
PACKETS = [etrace_packet(payload(n, 5 * n)) for n in (1, 6, 11, 4, 30)]


def control(mode: int, divider: int = 0, extra: int = 0) -> int:
    """Monte o trPibControl."""
    return ACTIVE | (mode << MODE_LSB) | (divider << DIVIDER_LSB) | extra


async def start(dut: PibDut) -> Probe:
    """Reinicie, ligue o componente e a sonda."""
    idle(dut.i_trace)
    await bus.reset(dut)
    await bus.write(dut, CONTROL, ACTIVE)
    probe = Probe(dut)
    probe.start()
    return probe


def usable_modes(dut: PibDut) -> list[tuple[int, int]]:
    """Os modos paralelos (modo, largura) que os pinos comportam."""
    pins = len(dut.o_trc_data)
    return [(m, w) for m, w in WIDTHS.items() if w <= pins]


async def restart(dut: PibDut, mode: int) -> None:
    """Religue o componente já no modo, sem habilitar a saída."""
    await bus.write(dut, CONTROL, 0)
    await bus.write(dut, CONTROL, ACTIVE)
    await bus.write(dut, CONTROL, control(mode))


async def drain(dut: PibDut) -> None:
    """Espere o PIB esvaziar."""
    for _ in range(4000):
        await bus.cycles(dut, 4)
        if await bus.read(dut, CONTROL) & EMPTY:
            return
    check(False, "o PIB não esvaziou")


async def transmit(dut: PibDut, setting: int) -> None:
    """Configure, ligue, envie os pacotes e espere."""
    await bus.write(dut, CONTROL, setting)
    await bus.write(dut, CONTROL, setting | ENABLE)
    for index, packet in enumerate(PACKETS):
        await send(dut, dut.i_trace, dut.o_trace_ready, packet)
        if index == 1:  # Uma pausa longa, para haver ociosidade
            await drain(dut)
    await drain(dut)
    await bus.cycles(dut, 80)


@cocotb.test()
async def test_registers_follow_the_pins(dut: PibDut) -> None:
    """Só os modos que os pinos comportam são aceitos."""
    await start(dut)
    check_equal(await bus.read(dut, IMPL), 0xA01)
    pins = len(dut.o_trc_data)
    for mode in (MANCHESTER, UART, 8, 9, 10, 11, 12):
        await bus.write(dut, CONTROL, control(0))
        await bus.write(dut, CONTROL, control(mode))
        read = (await bus.read(dut, CONTROL) >> MODE_LSB) & 0xF
        exists = mode < 8 or WIDTHS[mode] <= pins
        check_equal(read, mode if exists else 0)
    await bus.write(dut, CONTROL, control(1))
    check(await bus.read(dut, CONTROL) & EMPTY != 0, "not empty")


@cocotb.test()
async def test_parallel_modes(dut: PibDut) -> None:
    """A sonda recebe os pacotes em cada largura e alinhamento."""
    probe = await start(dut)
    for mode, width in usable_modes(dut):
        for setting in (control(mode), control(mode, 2, CENTER)):
            await restart(dut, mode)
            first = len(probe.samples)
            await transmit(dut, setting)
            bits = parallel_bits(probe.samples[first:], width)
            got = etrace_from_bits(bits)
            check(got == PACKETS, f"mode {mode} {setting:#x}: {got}")


@cocotb.test()
async def test_clock_center_is_in_the_middle(dut: PibDut) -> None:
    """Com trPibClkCenter o dado não muda junto com TRC_CLK."""
    probe = await start(dut)
    await transmit(dut, control(8, 0, CENTER))
    pairs = itertools.pairwise(probe.samples)
    for before, now in pairs:
        check(before[0] == now[0] or before[1] == now[1], "moved at edge")


@cocotb.test()
async def test_serial_modes(dut: PibDut) -> None:
    """A sonda recebe os pacotes em UART e Manchester."""
    probe = await start(dut)
    period = SERIAL_DIVIDER + 1
    await transmit(dut, control(UART, SERIAL_DIVIDER))
    levels = [data & 1 for _, data in probe.samples]
    idle_at = levels.index(1)
    got = uart_bytes(levels[idle_at:], period)
    check(got == b"".join(PACKETS), got.hex())
    await bus.write(dut, CONTROL, 0)
    await bus.write(dut, CONTROL, ACTIVE)
    first = len(probe.samples)
    await transmit(dut, control(MANCHESTER, SERIAL_DIVIDER))
    levels = [data & 1 for _, data in probe.samples[first:]]
    messages = manchester_messages([0, 0, *levels], period)
    check(messages == PACKETS, f"{messages}")


@cocotb.test()
async def test_calibration_patterns(dut: PibDut) -> None:
    """Cada largura repete o padrão da norma sem consumir o fluxo."""
    probe = await start(dut)
    for mode, width in usable_modes(dut):
        await restart(dut, mode)
        await bus.cycles(dut, 4)
        first = len(probe.samples)
        await bus.write(dut, CONTROL, control(mode, 0, CALIBRATE) | ENABLE)
        await bus.cycles(dut, 200)
        bits = parallel_bits(probe.samples[first:], width)
        pattern = CALIBRATION[mode]
        wanted = [(b >> i) & 1 for b in pattern for i in range(8)]
        text = "".join(map(str, bits))
        check("".join(map(str, wanted * 3)) in text, f"mode {mode}: {text}")
