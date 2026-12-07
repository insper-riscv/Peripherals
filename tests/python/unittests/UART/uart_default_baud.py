"""Teste de tempo da UART nos padrões de 50 MHz e 115200 baud."""

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer, with_timeout
from cocotb.utils import get_sim_time

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import UartDut

TX_DATA = 0
CLOCK_PERIOD_NS = 20
BAUD_RATE = 115_200
NS_PER_SECOND = 1_000_000_000
BITS_LOW = 9


@cocotb.test()
async def test_default_generics_generate_115200_baud_at_50_mhz(
    dut: UartDut,
) -> None:
    """Confira que os generics padrão geram 115200 baud a 50 MHz."""
    dut.i_uart_rx.value = 1
    await bus.reset(dut, period_ns=CLOCK_PERIOD_NS)

    start_edge = cocotb.start_soon(
        with_timeout(FallingEdge(dut.o_uart_tx), 20, "us")
    )
    dut.i_address.value = TX_DATA
    dut.i_data_in.value = 0x00
    dut.i_write.value = 1
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")
    dut.i_write.value = 0

    await start_edge
    start_ns = float(get_sim_time(unit="ns"))
    await with_timeout(RisingEdge(dut.o_uart_tx), 100, "us")
    stop_ns = float(get_sim_time(unit="ns"))

    # Para 0x00, a linha fica baixa durante o bit de início mais oito
    # bits de dados zero e sobe no começo do bit de parada, ou seja,
    # exatamente nove bits.
    expected_ns = BITS_LOW * NS_PER_SECOND / BAUD_RATE
    measured_ns = stop_ns - start_ns
    check(
        abs(measured_ns - expected_ns) <= 2 * CLOCK_PERIOD_NS,
        f"measured {measured_ns} ns for nine bits, expected {expected_ns} ns",
    )
