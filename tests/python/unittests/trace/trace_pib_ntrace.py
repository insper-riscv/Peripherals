"""O PIB na N-Trace: ociosidade em um e sem null.alignment."""

import cocotb

from tests.python.unittests.trace.dut import PibDut
from tests.python.unittests.trace.packets import ntrace_message
from tests.python.unittests.trace.probe import (
    ntrace_from_bits,
    parallel_bits,
)
from tests.python.unittests.trace.stream import send
from tests.python.unittests.trace.trace_pib import (
    CONTROL,
    ENABLE,
    control,
    drain,
    restart,
    start,
    usable_modes,
)
from tests.python.utils import bus
from tests.python.utils.check import check

# Pares: com 16 pinos cada mensagem começa numa amostra.
MESSAGES = [ntrace_message(n, 3 * n) for n in (2, 6, 4, 38)]


@cocotb.test()
async def test_parallel_modes(dut: PibDut) -> None:
    """A sonda recebe as mensagens em cada largura."""
    probe = await start(dut)
    for mode, width in usable_modes(dut):
        await restart(dut, mode)
        first = len(probe.samples)
        await bus.write(dut, CONTROL, control(mode) | ENABLE)
        for message in MESSAGES:
            await send(dut, dut.i_trace, dut.o_trace_ready, message)
        await drain(dut)
        await bus.cycles(dut, 80)
        got = ntrace_from_bits(parallel_bits(probe.samples[first:], width))
        check(got == MESSAGES, f"mode {mode}: {got}")
