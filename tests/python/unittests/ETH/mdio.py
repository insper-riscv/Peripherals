"""Mestre MDIO: leituras e escritas Clause 22 contra um PHY simulado."""

import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.utils import get_sim_time

from tests.python.unittests.checks import check_equal
from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH import driver
from tests.python.unittests.ETH import registers as reg
from tests.python.unittests.ETH.phy_mdio import (
    OPCODE_READ,
    OPCODE_WRITE,
    MdioPhy,
)
from tests.python.utils import bus

PHY_ADDRESS = 0x10
WRITE_BIT = 1 << 10
MDC_PERIOD_NS = 400
ID_REGISTER = 2
CONTROL_REGISTER = 0
ID_VALUE = 0x0141


def command(phy: int, register: int, *, write: bool) -> int:
    """Monta o valor de MDIO_CMD.

    Parameters
    ----------
    phy : int
        Endereço do PHY.
    register : int
        Endereço do registrador no PHY.
    write : bool
        Verdadeiro para escrita, falso para leitura.

    Returns
    -------
    int
        O valor do registrador.
    """
    return register | (phy << 5) | (WRITE_BIT if write else 0)


async def wait_idle(dut: Dut) -> None:
    """Espera o mestre terminar a transação.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    """
    await bus.cycles(dut, 4)
    await driver.wait_status(dut, reg.STATUS_MDIO_BUSY, 0)


@cocotb.test()
async def test_write(dut: Dut) -> None:
    """Uma escrita chega ao registrador do PHY e levanta o fim."""
    await driver.start(dut)
    phy = MdioPhy(dut, PHY_ADDRESS, {})
    await bus.write(dut, reg.MDIO_DATA, 0xA5C3)
    await bus.write(
        dut, reg.MDIO_CMD, command(PHY_ADDRESS, CONTROL_REGISTER, write=True)
    )
    await wait_idle(dut)
    check_equal(phy.regs[CONTROL_REGISTER], 0xA5C3)
    check_equal(phy.frames, [(OPCODE_WRITE, PHY_ADDRESS, CONTROL_REGISTER)])
    check_equal(await bus.read(dut, reg.IRQ_STATUS) & reg.IRQ_MDIO_DONE, 8)


@cocotb.test()
async def test_read(dut: Dut) -> None:
    """Uma leitura deixa o registrador do PHY em MDIO_DATA."""
    await driver.start(dut)
    phy = MdioPhy(dut, PHY_ADDRESS, {ID_REGISTER: ID_VALUE})
    await bus.write(
        dut, reg.MDIO_CMD, command(PHY_ADDRESS, ID_REGISTER, write=False)
    )
    await wait_idle(dut)
    check_equal(await bus.read(dut, reg.MDIO_DATA), ID_VALUE)
    check_equal(await bus.read(dut, reg.STATUS) & reg.STATUS_MDIO_NOACK, 0)
    check_equal(phy.frames, [(OPCODE_READ, PHY_ADDRESS, ID_REGISTER)])


@cocotb.test()
async def test_read_every_value(dut: Dut) -> None:
    """Leituras devolvem os 16 bits exatos, com padrões extremos."""
    await driver.start(dut)
    values = {1: 0x0000, 2: 0xFFFF, 3: 0x8001, 4: 0x7FFE, 5: 0x5555}
    MdioPhy(dut, PHY_ADDRESS, dict(values))
    for register, value in values.items():
        await bus.write(
            dut, reg.MDIO_CMD, command(PHY_ADDRESS, register, write=False)
        )
        await wait_idle(dut)
        check_equal(await bus.read(dut, reg.MDIO_DATA), value)


@cocotb.test()
async def test_no_phy(dut: Dut) -> None:
    """Sem PHY no endereço, a leitura termina com no-ack."""
    await driver.start(dut)
    MdioPhy(dut, PHY_ADDRESS + 1, {ID_REGISTER: ID_VALUE})
    await bus.write(
        dut, reg.MDIO_CMD, command(PHY_ADDRESS, ID_REGISTER, write=False)
    )
    await wait_idle(dut)
    check_equal(
        await bus.read(dut, reg.STATUS) & reg.STATUS_MDIO_NOACK,
        reg.STATUS_MDIO_NOACK,
    )


@cocotb.test()
async def test_mdc_period(dut: Dut) -> None:
    """MDC roda a 2,5 MHz numa transação e fica baixo depois."""
    await driver.start(dut)
    MdioPhy(dut, PHY_ADDRESS, {ID_REGISTER: ID_VALUE})
    await bus.write(
        dut, reg.MDIO_CMD, command(PHY_ADDRESS, ID_REGISTER, write=False)
    )
    await RisingEdge(dut.o_mdc)
    first = get_sim_time("ns")
    await RisingEdge(dut.o_mdc)
    check_equal(int(get_sim_time("ns") - first), MDC_PERIOD_NS)
    await wait_idle(dut)
    await Timer(1, unit="us")
    check_equal(int(dut.o_mdc.value), 0)
    check_equal(int(dut.o_mdio_oe.value), 0)
