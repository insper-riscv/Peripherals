"""Mestre I2C contra uma EEPROM comportamental: ações e registros."""

from itertools import pairwise

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.I2C.driver import (
    EEPROM_WRITE,
    command,
    eeprom_read,
    eeprom_write,
    enable,
    wait_idle,
    write_bytes,
)
from tests.python.unittests.I2C.registers import (
    ABORT,
    ARB_LOST,
    BUS_ACTIVE,
    CMD,
    CTRL,
    DIVIDER,
    DONE,
    ENABLE,
    IRQ_DONE,
    IRQ_ERR,
    NACKED,
    READ,
    REJECTED,
    RX,
    START,
    STATUS,
    STOP,
    TX,
    WRITE,
)
from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import I2cDut
from tests.python.utils.i2c_eeprom import I2cEeprom

SMALL = 256
LARGE = 8192
RESET_DIVIDER = 199
WIDE_DIVIDER = 0x1234
TX_VALUE = 0xA5
BYTE_VALUE = 0x5C
MIN_DIVIDER = 2
MIN_EDGES = 8
STARTS = 2


@cocotb.test()
async def test_reset_state(dut: I2cDut) -> None:
    """Confira os valores de reset e as linhas livres."""
    await bus.reset(dut)
    check(await bus.read(dut, CTRL) == 0)
    check(await bus.read(dut, DIVIDER) == RESET_DIVIDER)
    check(await bus.read(dut, STATUS) == 0)
    check(await bus.read(dut, RX) == 0)
    check(int(dut.o_irq.value) == 0)
    check(int(dut.o_scl.value) == 1 and int(dut.o_sda.value) == 1)


@cocotb.test()
async def test_registers_read_back(dut: I2cDut) -> None:
    """Confira que controle, divisor e transmissão devolvem o valor."""
    await bus.reset(dut)
    await bus.write(dut, CTRL, IRQ_DONE | IRQ_ERR)
    check(await bus.read(dut, CTRL) == IRQ_DONE | IRQ_ERR)
    await bus.write(dut, DIVIDER, WIDE_DIVIDER)
    check(await bus.read(dut, DIVIDER) == WIDE_DIVIDER)
    await bus.write(dut, TX, TX_VALUE)
    check(await bus.read(dut, TX) == TX_VALUE)
    await bus.write(dut, DIVIDER, 0)
    check(await bus.read(dut, DIVIDER) == MIN_DIVIDER, "divider below minimum")


@cocotb.test()
async def test_read_data_is_zero_without_read_strobe(dut: I2cDut) -> None:
    """Confira que a saída de dados é zero sem o strobe de leitura."""
    await bus.reset(dut)
    await bus.write(dut, TX, 0xFF)
    dut.i_address.value = TX
    dut.i_read.value = 0
    await Timer(1, unit="ns")
    check(int(dut.o_data_out.value) == 0)


@cocotb.test()
async def test_eeprom_byte_write_and_read_one_address_byte(
    dut: I2cDut,
) -> None:
    """Confira que o byte escrito numa EEPROM de 2 Kbit é relido."""
    await enable(dut)
    eeprom = I2cEeprom(dut, size=SMALL, page=8, addr_bytes=1)
    eeprom.start()
    await eeprom_write(dut, 0x2A, [BYTE_VALUE], SMALL)
    check(eeprom.memory[0x2A] == BYTE_VALUE)
    check(await eeprom_read(dut, 0x2A, 1, SMALL) == [BYTE_VALUE])
    status = await bus.read(dut, STATUS)
    check(not status & BUS_ACTIVE, "stop ends the transaction")


@cocotb.test()
async def test_eeprom_page_write_wraps_inside_the_page(dut: I2cDut) -> None:
    """Confira que escrita maior que a página volta ao início dela."""
    await enable(dut)
    eeprom = I2cEeprom(dut, size=SMALL, page=8, addr_bytes=1)
    eeprom.start()
    await eeprom_write(dut, 0x14, list(range(1, 9)), SMALL)
    check(bytes(eeprom.memory[0x14:0x18]) == bytes([1, 2, 3, 4]))
    check(bytes(eeprom.memory[0x10:0x14]) == bytes([5, 6, 7, 8]))
    check(await eeprom_read(dut, 0x10, 8, SMALL) == [5, 6, 7, 8, 1, 2, 3, 4])


@cocotb.test()
async def test_eeprom_two_address_bytes_64_kbit(dut: I2cDut) -> None:
    """Confira que a EEPROM de 64 Kbit usa dois bytes de endereço."""
    await enable(dut)
    eeprom = I2cEeprom(dut, size=LARGE, page=32, addr_bytes=2)
    eeprom.start()
    data = [(7 * n + 3) & 0xFF for n in range(32)]
    await eeprom_write(dut, 0x1A40, data, LARGE)
    check(list(eeprom.memory[0x1A40:0x1A60]) == data)
    check(await eeprom_read(dut, 0x1A40, 32, LARGE) == data)
    check(await eeprom_read(dut, 0x1A5F, 2, LARGE) == [data[31], 0xFF])


@cocotb.test()
async def test_ack_polling_sees_nack_during_write_cycle(dut: I2cDut) -> None:
    """Confira que o endereço é recusado no ciclo e depois aceito."""
    await enable(dut)
    eeprom = I2cEeprom(dut, size=SMALL, page=8, write_cycles=3000)
    eeprom.start()
    await write_bytes(dut, EEPROM_WRITE, [0x10, 0x77])
    check(not await write_bytes(dut, EEPROM_WRITE, []), "busy refuses")
    status = await bus.read(dut, STATUS)
    check(bool(status & NACKED), "the NACK is flagged")
    for _ in range(200):
        if await write_bytes(dut, EEPROM_WRITE, []):
            break
        await bus.write(dut, STATUS, NACKED)
    await eeprom_write(dut, 0x11, [0x88], SMALL)
    check(bytes(eeprom.memory[0x10:0x12]) == bytes([0x77, 0x88]))
    check(eeprom.counts.nacked_addresses >= 1)


@cocotb.test()
async def test_wrong_device_address_is_nacked(dut: I2cDut) -> None:
    """Confira que um dispositivo ausente responde NACK."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    status = await command(dut, START | WRITE, 0x92)
    check(bool(status & NACKED))
    check(bool(status & DONE))
    await command(dut, STOP)
    check(int(dut.o_scl.value) == 1 and int(dut.o_sda.value) == 1)


@cocotb.test()
async def test_clock_stretching(dut: I2cDut) -> None:
    """Confira que o mestre espera o escravo que segura SCL."""
    await enable(dut)
    eeprom = I2cEeprom(dut, size=SMALL, page=8)
    eeprom.stretch_cycles = 150
    eeprom.start()
    await eeprom_write(dut, 0x40, [0xC3, 0x3C], SMALL)
    check(bytes(eeprom.memory[0x40:0x42]) == bytes([0xC3, 0x3C]))
    check(await eeprom_read(dut, 0x40, 2, SMALL) == [0xC3, 0x3C])


@cocotb.test()
async def test_scl_period_follows_divider(dut: I2cDut) -> None:
    """Confira que cada período de SCL dura 5 * (divisor + 1) ciclos."""
    divider = 5
    await enable(dut, divider)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    edges: list[int] = []
    scl_prev = [1]

    async def watch() -> None:
        cycle = 0
        while True:
            await RisingEdge(dut.i_clk)
            await Timer(1, unit="ns")
            cycle += 1
            scl = int(dut.o_scl.value)
            if scl and not scl_prev[0]:
                edges.append(cycle)
            scl_prev[0] = scl

    cocotb.start_soon(watch())
    await command(dut, START | WRITE, 0xA0)
    periods = {b - a for a, b in pairwise(edges)}
    check(len(edges) >= MIN_EDGES)
    check(periods == {5 * (divider + 1)}, f"periods {sorted(periods)}")


@cocotb.test()
async def test_start_and_stop_conditions(dut: I2cDut) -> None:
    """Confira o início, o início repetido e a parada do mestre."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    await command(dut, START | WRITE, 0xA0)
    check(eeprom.counts.starts == 1 and eeprom.counts.stops == 0)
    status = await bus.read(dut, STATUS)
    check(bool(status & BUS_ACTIVE))
    await command(dut, START | WRITE, 0xA1)
    check(eeprom.counts.starts == STARTS, "repeated start")
    await command(dut, READ | STOP | 0x10)
    check(eeprom.counts.stops == 1)


@cocotb.test()
async def test_sequential_read_acknowledges_every_byte_but_the_last(
    dut: I2cDut,
) -> None:
    """Confira que ACK pede o próximo byte e NACK termina."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.memory[0:4] = bytes([0x11, 0x22, 0x33, 0x44])
    eeprom.start()
    await write_bytes(dut, 0xA0, [0], stop=False)
    await command(dut, START | WRITE, 0xA1)
    values: list[int] = []
    for _ in range(3):
        await command(dut, READ)
        values.append(await bus.read(dut, RX))
    await command(dut, READ | STOP | 0x10)
    values.append(await bus.read(dut, RX))
    check(values == [0x11, 0x22, 0x33, 0x44])


@cocotb.test()
async def test_done_interrupt(dut: I2cDut) -> None:
    """Confira que a interrupção de fim sobe e depois limpa."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    await bus.write(dut, CTRL, ENABLE | IRQ_DONE)
    await bus.write(dut, TX, 0xA0)
    await bus.write(dut, CMD, START | WRITE)
    check(int(dut.o_irq.value) == 0, "not before the end")
    await wait_idle(dut)
    check(int(dut.o_irq.value) == 1)
    await bus.write(dut, STATUS, DONE)
    check(int(dut.o_irq.value) == 0)
    await command(dut, STOP)


@cocotb.test()
async def test_error_interrupt_on_nack_and_mask(dut: I2cDut) -> None:
    """Confira que o NACK só interrompe se estiver habilitado."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    await command(dut, START | WRITE, 0x92)
    check(int(dut.o_irq.value) == 0, "masked")
    await bus.write(dut, CTRL, ENABLE | IRQ_ERR)
    check(int(dut.o_irq.value) == 1)
    await bus.write(dut, STATUS, NACKED | DONE)
    check(int(dut.o_irq.value) == 0)
    await command(dut, STOP)


@cocotb.test()
async def test_arbitration_lost(dut: I2cDut) -> None:
    """Confira que o mestre que envia 0 vence o que envia 1."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.fight_bit = 0
    eeprom.start()
    status = await command(dut, START | WRITE, 0xA0)
    check(bool(status & ARB_LOST) and bool(status & DONE))
    check(not status & BUS_ACTIVE)
    check(int(dut.o_scl.value) == 1, "the master released SCL")
    await bus.write(dut, CTRL, ENABLE | IRQ_ERR)
    check(int(dut.o_irq.value) == 1)
    await bus.write(dut, STATUS, ARB_LOST)
    check(int(dut.o_irq.value) == 0)


@cocotb.test()
async def test_start_on_a_busy_bus_loses_arbitration(dut: I2cDut) -> None:
    """Confira que o início com SDA preso por outro não é emitido."""
    await enable(dut)
    dut.i_slave_sda_low.value = 1
    status = await command(dut, START | WRITE, 0xA0)
    check(bool(status & ARB_LOST))
    dut.i_slave_sda_low.value = 0


@cocotb.test()
async def test_rejected_commands(dut: I2cDut) -> None:
    """Confira que comandos sem sentido são recusados e sinalizados."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.start()
    await bus.write(dut, CMD, 0)
    check(await bus.read(dut, STATUS) == REJECTED, "empty command")
    await bus.write(dut, STATUS, REJECTED)
    await bus.write(dut, CMD, WRITE)
    check(await bus.read(dut, STATUS) == REJECTED, "write without start")
    await bus.write(dut, STATUS, REJECTED)
    await bus.write(dut, CMD, START | READ | WRITE)
    check(await bus.read(dut, STATUS) == REJECTED, "read and write")
    await bus.write(dut, STATUS, REJECTED)
    await bus.write(dut, CMD, STOP)
    check(await bus.read(dut, STATUS) == REJECTED, "stop without start")
    await bus.write(dut, STATUS, REJECTED)
    await bus.write(dut, CMD, START | WRITE)
    await bus.write(dut, CMD, START | WRITE)
    status = await wait_idle(dut)
    check(bool(status & REJECTED), "command while busy")
    await command(dut, STOP)


@cocotb.test()
async def test_disabled_master_refuses_commands(dut: I2cDut) -> None:
    """Confira que o mestre desligado recusa comandos."""
    await enable(dut)
    await bus.write(dut, CTRL, 0)
    await bus.write(dut, CMD, START | WRITE)
    check(await bus.read(dut, STATUS) == REJECTED)
    check(int(dut.o_scl.value) == 1 and int(dut.o_sda.value) == 1)


@cocotb.test()
async def test_abort_releases_the_bus(dut: I2cDut) -> None:
    """Confira que o aborto encerra o comando e solta as linhas."""
    await enable(dut)
    eeprom = I2cEeprom(dut)
    eeprom.stretch_cycles = 100000
    eeprom.start()
    await bus.write(dut, TX, 0xA0)
    await bus.write(dut, CMD, START | WRITE)
    await bus.write(dut, CTRL, ENABLE)
    await bus.cycles(dut, 600)
    check(bool(await bus.read(dut, STATUS) & 1), "stuck by the stretch")
    await bus.write(dut, CTRL, ENABLE | ABORT)
    status = await bus.read(dut, STATUS)
    check(not status & 1 and not status & BUS_ACTIVE)
    check(await bus.read(dut, CTRL) == ENABLE, "abort reads as zero")
    eeprom.stretch_cycles = 0
