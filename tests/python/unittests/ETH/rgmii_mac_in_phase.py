"""MAC com RGMII e TXC em fase com os dados."""

import cocotb

from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.rgmii_mac import speed_case


@cocotb.test()
async def test_speed_1000(dut: Dut) -> None:
    """Quadros nos dois sentidos a 1000 Mbit/s."""
    await speed_case(dut, 1000, mac_delays_txc=False)


@cocotb.test()
async def test_speed_100(dut: Dut) -> None:
    """Quadros nos dois sentidos a 100 Mbit/s."""
    await speed_case(dut, 100, mac_delays_txc=False)
