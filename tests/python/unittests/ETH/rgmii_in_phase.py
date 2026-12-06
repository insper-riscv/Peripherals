"""Camada RGMII com TXC em fase com os dados."""

import cocotb

from tests.python.unittests.dut import Dut
from tests.python.unittests.ETH.rgmii import run_tx


@cocotb.test()
async def test_tx_1000(dut: Dut) -> None:
    """A 1000 Mbit/s o atraso do PHY centra a amostra nos dados."""
    await run_tx(dut, 1000, delayed_txc=False)


@cocotb.test()
async def test_tx_100(dut: Dut) -> None:
    """A 100 Mbit/s o atraso do PHY centra a amostra nos dados."""
    await run_tx(dut, 100, delayed_txc=False)


@cocotb.test()
async def test_tx_10(dut: Dut) -> None:
    """A 10 Mbit/s o atraso do PHY centra a amostra nos dados."""
    await run_tx(dut, 10, delayed_txc=False)
