"""O destino em RAM na N-Trace: sem sincronização e com 0xFF."""

import cocotb

from tests.python.unittests.trace.dut import SinkDut
from tests.python.unittests.trace.packets import ntrace_message
from tests.python.unittests.trace.trace_ram_sink import (
    ACTIVE,
    CONTROL,
    ENABLE,
    capture,
    collect,
    start,
)
from tests.python.utils import bus
from tests.python.utils.check import check, check_equal


@cocotb.test()
async def test_messages_and_idle_padding(dut: SinkDut) -> None:
    """Só as mensagens e o enchimento com a ociosidade."""
    await start(dut)
    await bus.write(dut, CONTROL, ACTIVE | ENABLE | (3 << 12))
    check_equal(await bus.read(dut, CONTROL) >> 12, 0)
    messages = [ntrace_message(3, 5), ntrace_message(6, 9)]
    await capture(dut, messages)
    data, _ = await collect(dut)
    check(data == b"".join(messages) + b"\xff" * 3, data.hex())
