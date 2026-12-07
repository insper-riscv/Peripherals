"""TIMER_OPERATION_DECODER: o mapa de registradores do timer."""

import cocotb

from tests.python.unittests.TIMER.registers import (
    CONFIG,
    DUTY,
    OVF_STATUS,
    PRESCALER,
    PWM,
    TIMER_LOAD,
    TIMER_RESET,
    TOP,
)
from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import TimerDecoderDut

ADDRESSES = 8
# Bits de wr_en: 0 CONFIG, 1 LOAD_TIMER, 2 RESET, 3 LOAD_TOP,
# 4 LOAD_DUTY, 5 OVF_CLR (leitura), 6 PRESCALER.
OVF_CLEAR_BIT = 5
WRITE_BIT = {
    CONFIG: 0,
    TIMER_LOAD: 1,
    TIMER_RESET: 2,
    TOP: 3,
    DUTY: 4,
    PRESCALER: 6,
}
RD_SEL = {
    TIMER_LOAD: 0b000,
    TIMER_RESET: 0b000,
    TOP: 0b001,
    DUTY: 0b010,
    CONFIG: 0b011,
    PWM: 0b100,
    OVF_STATUS: 0b101,
    PRESCALER: 0b110,
}


async def _apply(
    dut: TimerDecoderDut, address: int, write: int, read: int
) -> tuple[int, int, int]:
    """Executa uma operação de barramento e amostra as saídas.

    Parameters
    ----------
    dut : TimerDecoderDut
        Projeto sob teste.
    address : int
        Endereço do registrador.
    write : int
        Valor do strobe de escrita.
    read : int
        Valor do strobe de leitura.

    Returns
    -------
    tuple[int, int, int]
        Saídas wr_en, cnt_sel e rd_sel.
    """
    await bus.drive(dut, address, write, read)
    return (
        int(dut.o_wr_en.value),
        int(dut.o_cnt_sel.value),
        int(dut.o_rd_sel.value),
    )


@cocotb.test()
async def test_writes_raise_one_enable(dut: TimerDecoderDut) -> None:
    """Confira que a escrita levanta o enable do próprio registrador."""
    for address in range(ADDRESSES):
        wr_en, _, _ = await _apply(dut, address, 1, 0)
        want = 1 << WRITE_BIT[address] if address in WRITE_BIT else 0
        check(
            wr_en == want,
            f"write {address}: wr_en={wr_en:07b}, expected {want:07b}",
        )


@cocotb.test()
async def test_only_reading_the_status_clears_it(
    dut: TimerDecoderDut,
) -> None:
    """Confira que só ler o estado de estouro levanta o seu clear."""
    for address in range(ADDRESSES):
        wr_en, _, _ = await _apply(dut, address, 0, 1)
        want = 1 << OVF_CLEAR_BIT if address == OVF_STATUS else 0
        check(
            wr_en == want,
            f"read {address}: wr_en={wr_en:07b}, expected {want:07b}",
        )


@cocotb.test()
async def test_counter_input_selects_the_bus_only_when_loading(
    dut: TimerDecoderDut,
) -> None:
    """Confira que o contador só pega o barramento ao carregar."""
    for address in range(ADDRESSES):
        for write in (0, 1):
            _, cnt_sel, _ = await _apply(dut, address, write, 0)
            want = 1 if (address == TIMER_LOAD and write) else 0
            check(
                cnt_sel == want,
                f"address {address} write={write}: cnt_sel={cnt_sel}",
            )


@cocotb.test()
async def test_read_select(dut: TimerDecoderDut) -> None:
    """Confira que cada endereço seleciona a sua fonte de leitura."""
    for address in range(ADDRESSES):
        _, _, rd_sel = await _apply(dut, address, 0, 1)
        check(
            rd_sel == RD_SEL[address],
            f"address {address}: rd_sel={rd_sel:03b}",
        )
