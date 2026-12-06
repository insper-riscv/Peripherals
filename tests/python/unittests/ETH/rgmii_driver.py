"""Auxiliares de relógio, reset e velocidade dos testes RGMII."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from tests.python.unittests.dut import Dut, Signal
from tests.python.unittests.ETH import driver
from tests.python.unittests.ETH import registers as reg
from tests.python.unittests.ETH.rgmii_phy import (
    CLOCK_DELAY_NS,
    RgmiiPhy,
)
from tests.python.utils import bus

SYSTEM_NS = 20
TX_CLOCK_NS = 8
SETTLE_NS = 3000
MODE_OF_SPEED = {
    10: reg.SPEED_MODE_10,
    100: reg.SPEED_MODE_100,
    1000: reg.SPEED_MODE_1000,
}
CODE_OF_SPEED = {10: 0, 100: 1, 1000: 2}
IDLE_INPUTS = {
    name: driver.IDLE_INPUTS[name]
    for name in (
        "i_write",
        "i_read",
        "i_address",
        "i_data_in",
        "i_mdio",
        "i_phy_int_n",
    )
}


async def _delayed_clock(
    signal: Signal, period_ns: int, delay_ns: int
) -> None:
    """Roda um relógio que começa um atraso depois dos outros.

    Parameters
    ----------
    signal : Signal
        O sinal do relógio.
    period_ns : int
        Período em nanossegundos.
    delay_ns : int
        Atraso da primeira borda em nanossegundos.
    """
    await Timer(delay_ns, unit="ns")
    await Clock(signal, period_ns, unit="ns").start()


async def start(
    dut: Dut, speed: int = 1000, *, mac_delays_txc: bool = True
) -> RgmiiPhy:
    """Inicia os relógios e o modelo de PHY e reinicia o projeto.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    speed : int
        Velocidade do enlace do modelo de PHY em Mbit/s.
    mac_delays_txc : bool
        Relógio TXC deslocado de 90 graus, que o centra nos dados;
        senão TXC fica alinhado à borda e o PHY o atrasa.

    Returns
    -------
    RgmiiPhy
        O modelo de PHY.
    """
    cocotb.start_soon(Clock(dut.i_clk, SYSTEM_NS, unit="ns").start())
    cocotb.start_soon(Clock(dut.i_tx_clk, TX_CLOCK_NS, unit="ns").start())
    if mac_delays_txc:
        cocotb.start_soon(
            _delayed_clock(dut.i_tx_clk_dly, TX_CLOCK_NS, CLOCK_DELAY_NS)
        )
        sample_delay = 0
    else:
        cocotb.start_soon(
            Clock(dut.i_tx_clk_dly, TX_CLOCK_NS, unit="ns").start()
        )
        sample_delay = CLOCK_DELAY_NS
    for name, value in IDLE_INPUTS.items():
        getattr(dut, name).value = value
    phy = RgmiiPhy(dut, speed, sample_delay)
    dut.i_rst.value = 1
    await bus.cycles(dut, 4)
    dut.i_rst.value = 0
    await bus.cycles(dut, driver.RESET_WAIT)
    return phy


async def force_speed(dut: Dut, speed: int) -> None:
    """Força a velocidade do MAC e a deixa alcançar os relógios do PHY.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.
    speed : int
        Velocidade em Mbit/s.
    """
    await bus.write(dut, reg.SPEED, MODE_OF_SPEED[speed])
    await Timer(SETTLE_NS, unit="ns")


async def active_speed_code(dut: Dut) -> int:
    """Lê o código de velocidade que o MAC usa.

    Parameters
    ----------
    dut : Dut
        Dispositivo sob teste.

    Returns
    -------
    int
        0 para 10, 1 para 100 e 2 para 1000 Mbit/s.
    """
    word = await bus.read(dut, reg.SPEED)
    return (word >> reg.SPEED_ACTIVE_SHIFT) & reg.SPEED_ACTIVE_MASK
