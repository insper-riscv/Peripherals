"""GPIO (8 bits, via gpio_tb): direção, saída, pinos e IRQ."""

import cocotb

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import GpioDut

DIR, OUT_LOAD, OUT_SET, OUT_CLR, OUT_TGL = 0, 1, 2, 3, 4
IRQ_MASK, RISE_MASK, FALL_MASK, IRQ_STAT, PINS, LEVEL_MASK = 5, 6, 7, 8, 9, 10
UNMAPPED = (11, 12, 13, 14, 15)
ALL_PINS = 0xFF
SYNC_CYCLES = 3
EDGE_CYCLES = 4
AFTER_SET = 0xAF
AFTER_CLEAR = 0x2E
AFTER_TOGGLE = 0xD1
PINS_FIRST = 0x3C
PINS_SECOND = 0xC3
RISING_PIN = 0b100
FALLING_PIN = 0b010
UNMASKED_PIN = 0b010
LEVEL_PINS = 0b0000_0110
HIGH_LEVEL_PIN = 0b0000_0100


async def setup(dut: GpioDut) -> None:
    """Solta os pinos e reseta o projeto.

    Parameters
    ----------
    dut : GpioDut
        O projeto sob teste.
    """
    dut.i_pin_drive.value = 0
    dut.i_pin_drive_en.value = 0
    await bus.reset(dut)


@cocotb.test()
async def test_reset_state(dut: GpioDut) -> None:
    """Todo registrador é zero após o reset."""
    await setup(dut)
    registers = (
        DIR,
        OUT_LOAD,
        IRQ_MASK,
        RISE_MASK,
        FALL_MASK,
        IRQ_STAT,
        LEVEL_MASK,
    )
    for address in registers:
        value = await bus.read(dut, address)
        check(value == 0, f"register {address} after reset")
    check(int(dut.o_irq.value) == 0)


@cocotb.test()
async def test_registers_read_back_what_was_written(dut: GpioDut) -> None:
    """Cada registrador responde no próprio endereço."""
    await setup(dut)
    values = {
        DIR: 0xF0,
        OUT_LOAD: 0xA5,
        IRQ_MASK: 0x0F,
        RISE_MASK: 0x33,
        FALL_MASK: 0x55,
    }
    for address, value in values.items():
        await bus.write(dut, address, value)
    for address, value in values.items():
        read_back = await bus.read(dut, address)
        check(read_back == value, f"register {address}")


@cocotb.test()
async def test_pins_follow_the_output_where_the_direction_says_output(
    dut: GpioDut,
) -> None:
    """Os pinos de saída são acionados e os de entrada ficam soltos."""
    await setup(dut)
    await bus.write(dut, OUT_LOAD, 0b10100101)
    await bus.write(dut, DIR, 0b00001111)
    pins = str(dut.o_pins.value)
    check(pins == "ZZZZ0101", f"low nibble driven, high released: {pins}")
    await bus.write(dut, DIR, ALL_PINS)
    check(str(dut.o_pins.value) == "10100101")
    await bus.write(dut, DIR, 0x00)
    check(str(dut.o_pins.value) == "Z" * 8)


@cocotb.test()
async def test_set_clear_toggle_touch_only_the_bits_written_as_one(
    dut: GpioDut,
) -> None:
    """Set, clear e toggle atuam só nos bits escritos como um."""
    await setup(dut)
    await bus.write(dut, OUT_LOAD, 0xA5)
    await bus.write(dut, OUT_SET, 0x0F)
    check(await bus.read(dut, OUT_LOAD) == AFTER_SET)
    await bus.write(dut, OUT_CLR, 0x81)
    check(await bus.read(dut, OUT_LOAD) == AFTER_CLEAR)
    await bus.write(dut, OUT_TGL, ALL_PINS)
    check(await bus.read(dut, OUT_LOAD) == AFTER_TOGGLE)
    await bus.write(dut, OUT_TGL, 0x00)
    check(await bus.read(dut, OUT_LOAD) == AFTER_TOGGLE)


@cocotb.test()
async def test_pins_read_is_the_synchronized_input(dut: GpioDut) -> None:
    """O registrador de pinos devolve a entrada sincronizada."""
    await setup(dut)
    dut.i_pin_drive.value = PINS_FIRST
    dut.i_pin_drive_en.value = ALL_PINS
    await bus.cycles(dut, SYNC_CYCLES)
    check(await bus.read(dut, PINS) == PINS_FIRST)
    dut.i_pin_drive.value = PINS_SECOND
    await bus.cycles(dut, SYNC_CYCLES)
    check(await bus.read(dut, PINS) == PINS_SECOND)


async def _edge(
    dut: GpioDut, before: int, after: int, enable: dict[int, int]
) -> None:
    """Configura os registradores de interrupção e move os pinos.

    Parameters
    ----------
    dut : GpioDut
        O projeto sob teste.
    before : int
        Níveis dos pinos antes da borda.
    after : int
        Níveis dos pinos após a borda.
    enable : dict[int, int]
        Registradores a escrever, por endereço, antes de mover os pinos.
    """
    dut.i_pin_drive_en.value = ALL_PINS
    dut.i_pin_drive.value = before
    await bus.cycles(dut, EDGE_CYCLES)
    for address, value in enable.items():
        await bus.write(dut, address, value)
    dut.i_pin_drive.value = after
    await bus.cycles(dut, EDGE_CYCLES)


@cocotb.test()
async def test_rising_edge_interrupt_is_cleared_by_reading_the_status(
    dut: GpioDut,
) -> None:
    """Uma borda de subida fica pendente até a leitura do status."""
    await setup(dut)
    await _edge(dut, 0b000, 0b100, {IRQ_MASK: ALL_PINS, RISE_MASK: ALL_PINS})
    check(int(dut.o_irq.value) == 1)
    pending = await bus.read_clear(dut, IRQ_STAT)
    check(pending == RISING_PIN, "the read returns the pending bit")
    check(int(dut.o_irq.value) == 0, "and clears it")
    check(await bus.read_clear(dut, IRQ_STAT) == 0)


@cocotb.test()
async def test_falling_edge_interrupt(dut: GpioDut) -> None:
    """Uma borda de descida levanta a interrupção quando habilitada."""
    await setup(dut)
    await _edge(dut, 0b010, 0b000, {IRQ_MASK: ALL_PINS, FALL_MASK: ALL_PINS})
    check(int(dut.o_irq.value) == 1)
    check(await bus.read_clear(dut, IRQ_STAT) == FALLING_PIN)


@cocotb.test()
async def test_an_edge_that_is_not_enabled_raises_nothing(
    dut: GpioDut,
) -> None:
    """Uma borda de subida com só a de descida habilitada é ignorada."""
    await setup(dut)
    await _edge(dut, 0b000, 0b100, {IRQ_MASK: ALL_PINS, FALL_MASK: ALL_PINS})
    check(int(dut.o_irq.value) == 0)
    check(await bus.read_clear(dut, IRQ_STAT) == 0)


@cocotb.test()
async def test_masked_pin_raises_nothing(dut: GpioDut) -> None:
    """Só o pino sem máscara informa uma borda."""
    await setup(dut)
    await _edge(dut, 0b000, 0b110, {IRQ_MASK: 0b010, RISE_MASK: ALL_PINS})
    pending = await bus.read_clear(dut, IRQ_STAT)
    check(pending == UNMASKED_PIN, "only the unmasked pin")


@cocotb.test()
async def test_level_mode_is_per_pin_and_o_irq_is_a_level(
    dut: GpioDut,
) -> None:
    """Um pino em modo nível mantém a interrupção enquanto vale."""
    await setup(dut)
    for address in UNMAPPED:
        check(await bus.read(dut, address) == 0, f"address {address}")
    dut.i_pin_drive_en.value = ALL_PINS
    dut.i_pin_drive.value = 0b0000_0000
    await bus.write(dut, IRQ_MASK, ALL_PINS)
    await bus.write(dut, RISE_MASK, 0b0000_0100)
    await bus.write(dut, FALL_MASK, 0b0000_0010)
    await bus.write(dut, LEVEL_MASK, LEVEL_PINS)
    check(await bus.read(dut, LEVEL_MASK) == LEVEL_PINS)
    await bus.cycles(dut, EDGE_CYCLES)
    check(int(dut.o_irq.value) == 1, "pin 1 is low and wants the low level")
    dut.i_pin_drive.value = 0b0000_0010
    await bus.cycles(dut, EDGE_CYCLES)
    await bus.read_clear(dut, IRQ_STAT)
    await bus.cycles(dut, EDGE_CYCLES)
    check(int(dut.o_irq.value) == 0, "no pin meets its level")
    dut.i_pin_drive.value = 0b0000_0110
    await bus.cycles(dut, EDGE_CYCLES)
    pending = await bus.read_clear(dut, IRQ_STAT)
    check(pending == HIGH_LEVEL_PIN, f"only pin 2 (high level): {pending:#x}")
    await bus.cycles(dut, EDGE_CYCLES)
    check(int(dut.o_irq.value) == 1, "the high level still holds")
    await bus.write(dut, RISE_MASK, 0)
    await bus.read_clear(dut, IRQ_STAT)
    await bus.cycles(dut, EDGE_CYCLES)
    check(int(dut.o_irq.value) == 0, "mask off, the line drops")


@cocotb.test()
async def test_status_is_write_one_to_clear_and_a_read_keeps_it(
    dut: GpioDut,
) -> None:
    """Ler o status não o limpa; só escrever 1 no bit o limpa."""
    await setup(dut)
    await _edge(dut, 0b000, 0b100, {IRQ_MASK: ALL_PINS, RISE_MASK: ALL_PINS})
    check(await bus.read(dut, IRQ_STAT) == RISING_PIN, "pending")
    check(await bus.read(dut, IRQ_STAT) == RISING_PIN, "a read keeps it")
    await bus.write(dut, IRQ_STAT, ALL_PINS & ~RISING_PIN)
    check(await bus.read(dut, IRQ_STAT) == RISING_PIN, "other bits keep it")
    check(int(dut.o_irq.value) == 1, "the interrupt stays up")
    await bus.write(dut, IRQ_STAT, RISING_PIN)
    check(await bus.read(dut, IRQ_STAT) == 0, "writing one clears it")
    check(int(dut.o_irq.value) == 0, "and drops the interrupt")
