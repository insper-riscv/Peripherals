"""GPIO_CELL (via gpio_cell_tb): um pino, seus registradores e a IRQ."""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import GpioCellDut

SYNC_CYCLES = 4
# Bits de habilitação de escrita, na ordem do mapa do decodificador.
DIR, LOAD, BIT_OUT, IRQ_MASK, RISE, FALL, IRQ_CLR, LEVEL = (
    1 << n for n in range(8)
)
# Bits de leitura de o_data_out.
R_DIR, R_OUT, R_PIN, R_MASK, R_RISE, R_FALL, R_STAT, R_LEVEL = range(8)
OP_LOAD, OP_SET, OP_CLEAR, OP_TOGGLE = 0b00, 0b01, 0b10, 0b11


async def setup_cell(dut: GpioCellDut) -> None:
    """Inicia o clock, mantém o pino em zero e reseta a célula.

    Parameters
    ----------
    dut : GpioCellDut
        The design under test.
    """
    dut.i_pin_drive.value = 0
    dut.i_pin_drive_en.value = 1
    dut.i_data_in.value = 0
    dut.i_wr_signals.value = 0
    dut.i_wr_op.value = OP_LOAD
    await bus.hold_reset(dut)
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")


async def write_cell(
    dut: GpioCellDut, enables: int, data: int, op: int = OP_LOAD
) -> None:
    """Pulsa as habilitações de escrita por um ciclo.

    Parameters
    ----------
    dut : GpioCellDut
        The design under test.
    enables : int
        Habilitações de escrita a levantar.
    data : int
        O bit de dado vindo do processador.
    op : int
        A operação de saída.
    """
    dut.i_wr_signals.value = enables
    dut.i_data_in.value = data
    dut.i_wr_op.value = op
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_wr_signals.value = 0
    dut.i_data_in.value = 0


def read_bit(dut: GpioCellDut, index: int) -> int:
    """Retorna um bit do vetor de leitura.

    Parameters
    ----------
    dut : GpioCellDut
        The design under test.
    index : int
        Posição do bit.

    Returns
    -------
    int
        O bit.
    """
    text = str(dut.o_data_out.value)
    return int(text[len(text) - 1 - index])


@cocotb.test()
async def test_reset_state(dut: GpioCellDut) -> None:
    """Todo registrador lê zero e o pino segue o lado de fora."""
    await setup_cell(dut)
    check(int(dut.o_data_out.value) == 0, "registers after reset")
    check(str(dut.o_pin.value) == "0", "pin held low by the outside")
    dut.i_pin_drive_en.value = 0
    await Timer(1, unit="ns")
    check(str(dut.o_pin.value) == "Z", "the cell does not drive the pin")


@cocotb.test()
async def test_direction_gates_the_output(dut: GpioCellDut) -> None:
    """O registrador de saída só chega ao pino como saída."""
    await setup_cell(dut)
    dut.i_pin_drive_en.value = 0
    await write_cell(dut, LOAD, 1)
    check(read_bit(dut, R_OUT) == 1, "output register loaded")
    check(str(dut.o_pin.value) == "Z", "input direction keeps Z")
    await write_cell(dut, DIR, 1)
    check(read_bit(dut, R_DIR) == 1, "direction register")
    check(str(dut.o_pin.value) == "1", "output direction drives 1")
    await write_cell(dut, LOAD, 0)
    check(str(dut.o_pin.value) == "0", "output direction drives 0")
    await write_cell(dut, DIR, 0)
    check(str(dut.o_pin.value) == "Z", "back to input releases the pin")


@cocotb.test()
async def test_bit_operations_act_only_on_a_selected_bit(
    dut: GpioCellDut,
) -> None:
    """Set, clear e toggle exigem o bit de dado em um; load não."""
    await setup_cell(dut)
    await write_cell(dut, BIT_OUT, 0, OP_SET)
    check(read_bit(dut, R_OUT) == 0, "set without the data bit")
    await write_cell(dut, BIT_OUT, 1, OP_SET)
    check(read_bit(dut, R_OUT) == 1, "set")
    await write_cell(dut, BIT_OUT, 0, OP_CLEAR)
    check(read_bit(dut, R_OUT) == 1, "clear without the data bit")
    await write_cell(dut, BIT_OUT, 1, OP_CLEAR)
    check(read_bit(dut, R_OUT) == 0, "clear")
    await write_cell(dut, BIT_OUT, 1, OP_TOGGLE)
    check(read_bit(dut, R_OUT) == 1, "toggle to one")
    await write_cell(dut, BIT_OUT, 1, OP_TOGGLE)
    check(read_bit(dut, R_OUT) == 0, "toggle to zero")
    await write_cell(dut, BIT_OUT, 0, OP_TOGGLE)
    check(read_bit(dut, R_OUT) == 0, "toggle without the data bit")


@cocotb.test()
async def test_pin_is_read_after_the_synchronizer(dut: GpioCellDut) -> None:
    """Um nível externo é lido de volta alguns ciclos depois."""
    await setup_cell(dut)
    dut.i_pin_drive.value = 1
    dut.i_pin_drive_en.value = 1
    check(read_bit(dut, R_PIN) == 0, "not yet visible")
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_PIN) == 1, "high level read")
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_PIN) == 0, "low level read")


@cocotb.test()
async def test_mask_registers_hold_what_was_written(dut: GpioCellDut) -> None:
    """As três máscaras de interrupção são independentes."""
    await setup_cell(dut)
    for enable, bit in ((IRQ_MASK, R_MASK), (RISE, R_RISE), (FALL, R_FALL)):
        await write_cell(dut, enable, 1)
        value = int(dut.o_data_out.value)
        check(value == 1 << bit, f"mask {bit}: {value:07b}")
        await write_cell(dut, enable, 0)
        check(int(dut.o_data_out.value) == 0, f"mask {bit} cleared")


@cocotb.test()
async def test_rising_edge_sets_the_status(dut: GpioCellDut) -> None:
    """Uma borda de subida com as duas máscaras fixa o status."""
    await setup_cell(dut)
    await write_cell(dut, IRQ_MASK, 1)
    await write_cell(dut, RISE, 1)
    dut.i_pin_drive.value = 1
    dut.i_pin_drive_en.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "status after a rising edge")
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "status is sticky")
    await write_cell(dut, IRQ_CLR, 1)
    check(read_bit(dut, R_STAT) == 0, "status cleared by the clear strobe")


@cocotb.test()
async def test_falling_edge_sets_the_status(dut: GpioCellDut) -> None:
    """A descida exige a máscara de descida, não a de subida."""
    await setup_cell(dut)
    dut.i_pin_drive.value = 1
    dut.i_pin_drive_en.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    await write_cell(dut, IRQ_MASK, 1)
    await write_cell(dut, RISE, 1)
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "rise mask ignores a falling edge")
    await write_cell(dut, FALL, 1)
    dut.i_pin_drive.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    await write_cell(dut, IRQ_CLR, 1)
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "falling edge with the fall mask")


@cocotb.test()
async def test_status_needs_the_global_mask(dut: GpioCellDut) -> None:
    """As máscaras de borda sozinhas não levantam o status."""
    await setup_cell(dut)
    await write_cell(dut, RISE | FALL, 1)
    dut.i_pin_drive.value = 1
    dut.i_pin_drive_en.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "no status with the global mask off")


@cocotb.test()
async def test_level_mode_follows_the_pin_level(dut: GpioCellDut) -> None:
    """No modo nível, subida é nível alto e descida é nível baixo."""
    await setup_cell(dut)
    await write_cell(dut, IRQ_MASK, 1)
    await write_cell(dut, LEVEL, 1)
    check(read_bit(dut, R_LEVEL) == 1, "level mode reads back")
    await write_cell(dut, RISE, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "pin low, high-level not met")
    dut.i_pin_drive.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "high level raises the status")
    await write_cell(dut, IRQ_CLR, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "the level still holds: it rises again")
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    await write_cell(dut, IRQ_CLR, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "level gone, the clear holds")


@cocotb.test()
async def test_level_mode_low_level_and_global_mask(dut: GpioCellDut) -> None:
    """A máscara de descida pede nível baixo, e a global libera."""
    await setup_cell(dut)
    await write_cell(dut, LEVEL, 1)
    await write_cell(dut, FALL, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "global mask off")
    await write_cell(dut, IRQ_MASK, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "pin low with the global mask on")
    dut.i_pin_drive.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    await write_cell(dut, IRQ_CLR, 1)
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 0, "pin high, no low level")
    await write_cell(dut, LEVEL, 0)
    await write_cell(dut, RISE, 1)
    dut.i_pin_drive.value = 0
    await bus.cycles(dut, SYNC_CYCLES)
    check(
        read_bit(dut, R_STAT) == 1, "edge mode: the falling edge still counts"
    )


@cocotb.test()
async def test_clear_writes_only_with_the_data_bit_set(
    dut: GpioCellDut,
) -> None:
    """A limpeza é W1C: escrever zero no status não o apaga."""
    await setup_cell(dut)
    await write_cell(dut, IRQ_MASK, 1)
    await write_cell(dut, RISE, 1)
    dut.i_pin_drive.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "status after a rising edge")
    await write_cell(dut, IRQ_CLR, 0)
    check(read_bit(dut, R_STAT) == 1, "writing zero keeps the status")
    await write_cell(dut, IRQ_CLR, 1)
    check(read_bit(dut, R_STAT) == 0, "writing one clears the status")


@cocotb.test()
async def test_event_in_the_clear_cycle_is_not_lost(
    dut: GpioCellDut,
) -> None:
    """Um evento no ciclo da limpeza vence: o set tem prioridade."""
    await setup_cell(dut)
    await write_cell(dut, IRQ_MASK, 1)
    await write_cell(dut, LEVEL, 1)
    await write_cell(dut, RISE, 1)
    dut.i_pin_drive.value = 1
    await bus.cycles(dut, SYNC_CYCLES)
    check(read_bit(dut, R_STAT) == 1, "level raised the status")
    # O nível ainda vale no ciclo da limpeza: o evento chega junto dela.
    await write_cell(dut, IRQ_CLR, 1)
    check(read_bit(dut, R_STAT) == 1, "the event of the clear cycle survives")
