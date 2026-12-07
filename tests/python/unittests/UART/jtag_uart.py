"""JTAG_UART: as filas de bytes entre o núcleo e um host JTAG.

O testbench faz o papel do núcleo (um pulso de we ou re) e o da
instância Virtual JTAG (dirige os estados de varredura da cadeia).
"""

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from tests.python.utils import bus, jtag
from tests.python.utils.check import check
from tests.python.utils.dut import JtagUartDut

CLK_NS = 20
DEPTH = 64
SCAN_BITS = 48
TXDATA, RXDATA, STATUS, CONTROL = 0, 1, 2, 3
RX_IRQ_ENABLE, TX_EMPTY_IRQ_ENABLE, ERROR_IRQ_ENABLE = 1, 2, 4
PUSH_BIT = 1 << 8
BYTES_SHIFT = 32
COUNT_SHIFT = 32
COUNT_MASK = 0b111
CONTROL_ALL = 0b111
CONTROL_TX_ONLY = 0b010
MAX_SCANS = 8
SETTLE_CYCLES = 4


async def _post_edge(dut: JtagUartDut) -> None:
    """Espera uma borda do clock e deixa os sinais assentarem.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.
    """
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")


async def _start(dut: JtagUartDut) -> None:
    """Reinicia o projeto e seleciona o registrador de dados.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.
    """
    for signal in (dut.i_we, dut.i_re, dut.i_tck, dut.i_tdi):
        signal.value = 0
    dut.i_addr.value = 0
    dut.i_wdata.value = 0
    dut.i_ir_in.value = 0
    # Um pulso ocioso deixa todo estado de varredura em nível baixo.
    await jtag.tck(dut)
    await bus.hold_reset(dut, 4, CLK_NS)
    await _post_edge(dut)
    await jtag.tck(dut, ir=1)


async def _core_write_register(
    dut: JtagUartDut, address: int, value: int
) -> None:
    """Escreve uma palavra em qualquer registrador pelo lado do núcleo.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.
    address : int
        Endereço da palavra.
    value : int
        Palavra a escrever.
    """
    dut.i_addr.value = address
    dut.i_wdata.value = value
    dut.i_we.value = 1
    await _post_edge(dut)
    dut.i_we.value = 0


async def _core_read(dut: JtagUartDut, address: int) -> int:
    """Lê um registrador pelo lado do núcleo.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.
    address : int
        Endereço da palavra.

    Returns
    -------
    int
        Valor amostrado antes da borda do clock.
    """
    dut.i_addr.value = address
    dut.i_re.value = 1
    await FallingEdge(dut.i_clk)
    value = int(dut.o_rdata.value)
    await _post_edge(dut)
    dut.i_re.value = 0
    return value


async def _scan(dut: JtagUartDut, command: int = 0) -> int:
    """Executa uma varredura do registrador de 48 bits.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.
    command : int
        Palavra deslocada para dentro: o flag de push e o byte.

    Returns
    -------
    int
        Palavra deslocada para fora.
    """
    out = await jtag.scan(dut, command, SCAN_BITS)
    for _ in range(SETTLE_CYCLES):
        await _post_edge(dut)
    return out


async def _host_bytes(dut: JtagUartDut) -> list[int]:
    """Varre até o host ver todos os bytes enfileirados pelo núcleo.

    Parameters
    ----------
    dut : JtagUartDut
        Projeto sob teste.

    Returns
    -------
    list[int]
        Bytes, na ordem em que o núcleo os escreveu.
    """
    received: list[int] = []
    idle = 0
    for _ in range(MAX_SCANS * DEPTH):
        word = await _scan(dut)
        count = (word >> COUNT_SHIFT) & COUNT_MASK
        received.extend((word >> (8 * n)) & 0xFF for n in range(count))
        idle = 0 if count else idle + 1
        if idle >= MAX_SCANS // 2:
            break
    return received


@cocotb.test()
async def test_status_after_reset(dut: JtagUartDut) -> None:
    """Confira que as duas filas estão vazias e nada foi perdido."""
    await _start(dut)
    status = await _core_read(dut, STATUS)
    check(status == DEPTH, f"status {status:#x}")
    check(await _core_read(dut, RXDATA) == 0, "empty receive queue")
    check(await _core_read(dut, TXDATA) == 0, "TXDATA reads zero")


@cocotb.test()
async def test_core_bytes_reach_the_host_in_order(dut: JtagUartDut) -> None:
    """Confira que os bytes do núcleo saem da varredura em ordem."""
    await _start(dut)
    sent = [0x48, 0x65, 0x6C, 0x6C, 0x6F, 0x21, 0x00, 0xFF, 0x7E]
    for byte in sent:
        await _core_write_register(dut, TXDATA, byte)
    status = await _core_read(dut, STATUS)
    check(status & 0xFF == DEPTH - len(sent), f"free places {status:#x}")
    received = await _host_bytes(dut)
    check(received == sent, f"host got {received}")
    status = await _core_read(dut, STATUS)
    check(status & 0xFF == DEPTH, "transmit queue drained")


@cocotb.test()
async def test_host_bytes_reach_the_core_in_order(dut: JtagUartDut) -> None:
    """Confira que o núcleo lê os bytes do host, um por vez."""
    await _start(dut)
    sent = [0x01, 0x80, 0xA5, 0x5A]
    for byte in sent:
        await _scan(dut, PUSH_BIT | byte)
    for _ in range(3):
        await _scan(dut)
    status = await _core_read(dut, STATUS)
    check((status >> 8) & 0xFF == len(sent), f"waiting {status:#x}")
    for byte in sent:
        word = await _core_read(dut, RXDATA)
        check(word == PUSH_BIT | byte, f"expected {byte:#x}, got {word:#x}")
    check(await _core_read(dut, RXDATA) == 0, "queue empty after the reads")


@cocotb.test()
async def test_scan_without_push_delivers_nothing(dut: JtagUartDut) -> None:
    """Confira que o byte do comando só conta com o flag de push."""
    await _start(dut)
    await _scan(dut, 0x55)
    for _ in range(3):
        await _scan(dut)
    check(await _core_read(dut, RXDATA) == 0, "no byte without the flag")


@cocotb.test()
async def test_attached_flag_is_set_by_a_scan(dut: JtagUartDut) -> None:
    """Confira que o estado mostra um host depois de uma varredura."""
    await _start(dut)
    check((await _core_read(dut, STATUS) >> 17) & 1 == 0, "no host yet")
    for _ in range(3):
        await _scan(dut)
    check((await _core_read(dut, STATUS) >> 17) & 1 == 1, "host attached")


@cocotb.test()
async def test_full_transmit_queue_drops_and_flags(dut: JtagUartDut) -> None:
    """Confira que a escrita em fila cheia é perdida e sinalizada."""
    await _start(dut)
    for byte in range(DEPTH):
        await _core_write_register(dut, TXDATA, byte)
    status = await _core_read(dut, STATUS)
    check(status & 0xFF == 0, f"queue should be full: {status:#x}")
    check((status >> 16) & 1 == 0, "nothing lost yet")
    await _core_write_register(dut, TXDATA, 0xEE)
    status = await _core_read(dut, STATUS)
    check((status >> 16) & 1 == 1, "loss flagged")
    status = await _core_read(dut, STATUS)
    check((status >> 16) & 1 == 0, "reading the status clears the flag")
    received = await _host_bytes(dut)
    check(received == list(range(DEPTH)), "the dropped byte never appears")


@cocotb.test()
async def test_control_register_reads_back_and_resets(
    dut: JtagUartDut,
) -> None:
    """Confira que CONTROL guarda três enables e zera no reset."""
    await _start(dut)
    check(await _core_read(dut, CONTROL) == 0, "zero after the reset")
    await _core_write_register(dut, CONTROL, 0xFFFF_FFFF)
    check(await _core_read(dut, CONTROL) == CONTROL_ALL, "three bits only")
    await _core_write_register(dut, CONTROL, CONTROL_TX_ONLY)
    check(await _core_read(dut, CONTROL) == CONTROL_TX_ONLY)
    await bus.hold_reset(dut, 2, CLK_NS)
    await _post_edge(dut)
    check(await _core_read(dut, CONTROL) == 0, "cleared by the reset")


@cocotb.test()
async def test_receive_interrupt_follows_the_queue(dut: JtagUartDut) -> None:
    """Confira que a interrupção de recepção é um nível."""
    await _start(dut)
    check(int(dut.o_irq.value) == 0)
    await _core_write_register(dut, CONTROL, RX_IRQ_ENABLE)
    check(int(dut.o_irq.value) == 0, "empty queue")
    for byte in (0x11, 0x22):
        await _scan(dut, PUSH_BIT | byte)
    for _ in range(3):
        await _scan(dut)
    check(int(dut.o_irq.value) == 1, "byte waiting")
    await _core_read(dut, RXDATA)
    check(int(dut.o_irq.value) == 1, "one byte left")
    await _core_read(dut, RXDATA)
    check(int(dut.o_irq.value) == 0, "queue empty")
    await _core_write_register(dut, CONTROL, 0)


@cocotb.test()
async def test_transmit_empty_interrupt_follows_the_host(
    dut: JtagUartDut,
) -> None:
    """Confira que a interrupção de TX vazio sobe ao esvaziar."""
    await _start(dut)
    await _core_write_register(dut, CONTROL, TX_EMPTY_IRQ_ENABLE)
    check(int(dut.o_irq.value) == 1, "empty at the start")
    await _core_write_register(dut, TXDATA, 0x41)
    check(int(dut.o_irq.value) == 0, "byte queued")
    received = await _host_bytes(dut)
    check(received == [0x41])
    check(int(dut.o_irq.value) == 1, "drained by the host")
    await _core_write_register(dut, CONTROL, 0)
    check(int(dut.o_irq.value) == 0, "enable off")


@cocotb.test()
async def test_error_interrupt_until_status_read(dut: JtagUartDut) -> None:
    """Confira que o byte perdido interrompe até a leitura de STATUS."""
    await _start(dut)
    await _core_write_register(dut, CONTROL, ERROR_IRQ_ENABLE)
    for byte in range(DEPTH):
        await _core_write_register(dut, TXDATA, byte)
    check(int(dut.o_irq.value) == 0, "full but nothing lost")
    await _core_write_register(dut, TXDATA, 0xEE)
    check(int(dut.o_irq.value) == 1, "byte dropped")
    await _core_read(dut, STATUS)
    check(int(dut.o_irq.value) == 0, "the status read clears it")
    await _core_write_register(dut, CONTROL, 0)
    await _core_write_register(dut, TXDATA, 0xEF)
    check(int(dut.o_irq.value) == 0, "disabled, a loss raises nothing")
