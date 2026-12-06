"""O registrador do display.

O padrão de sete segmentos de cada dígito, o acesso do core a ele e
o acesso do host pela instância Virtual JTAG (um registrador de 25
bits selecionado pela instrução 1, e a flag de falha de 2 bits
selecionada pela instrução 2).

O testbench faz o papel do core (um pulso de we ou re) e da instância
(ele aciona os estados do JTAG).

"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.checks import Prng, check_equal
from tests.python.unittests.display.patterns import PATTERNS
from tests.python.unittests.dut import Dut
from tests.python.utils import jtag


def expected_hex(value: int) -> int:
    """Retorna o padrão de segmentos esperado para um valor."""
    out = 0
    for n in range(6):
        out |= PATTERNS[(value >> (4 * n)) & 0xF] << (7 * n)
    return out


async def post_edge(dut: Dut):
    """Espera uma borda de clock e deixa os sinais assentarem."""
    await RisingEdge(dut.i_clk)
    await Timer(1, unit="ns")


async def reset_pulse(dut: Dut):
    """Pulsa o reset de hardware por um clock."""
    dut.i_rst.value = 1
    await post_edge(dut)
    dut.i_rst.value = 0
    await post_edge(dut)


async def start(dut: Dut):
    """Inicia o clock e reseta o DUT."""
    for sig in (
        dut.i_write,
        dut.i_state_cdr,
        dut.i_state_sdr,
        dut.i_state_udr,
        dut.i_state_uir,
    ):
        sig.value = 0
    dut.i_address.value = 0
    dut.i_data_in.value = 0
    dut.i_tck.value = 0
    dut.i_tdi.value = 0
    dut.i_ir_in.value = 0
    dut.i_rst.value = 1
    cocotb.start_soon(Clock(dut.i_clk, 20, unit="ns").start())
    for _ in range(4):
        await RisingEdge(dut.i_clk)
    dut.i_rst.value = 0
    await post_edge(dut)
    await jtag.tck(dut, ir=1)


async def core_write(dut: Dut, value: int, addr: int = 0):
    """Escreve um valor pelo lado do core."""
    dut.i_address.value = addr
    dut.i_data_in.value = value
    dut.i_write.value = 1
    await post_edge(dut)
    dut.i_write.value = 0
    await post_edge(dut)


async def core_read(dut: Dut, addr: int = 0):
    """Lê um valor pelo lado do core."""
    dut.i_address.value = addr
    await Timer(1, unit="ns")
    value = int(dut.o_rdata.value)
    await post_edge(dut)
    return value


async def scan(dut: Dut, value: int | None = None):
    """Faz uma varredura do registrador de 25 bits.

    Escreve `value` se informado e retorna o valor lido no início.

    """
    word = 0 if value is None else (1 << 24) | value
    out = await jtag.scan(dut, word, 25)
    return out & 0xFFFFFF


async def scan_fail(dut: Dut, value: int | None = None):
    """Faz uma varredura do registrador de falha de 2 bits.

    Escreve `value` se informado e retorna a flag lida.

    """
    await jtag.tck(dut, ir=2)
    word = 0 if value is None else 2 | int(value)
    out = await jtag.scan(dut, word, 2)
    await jtag.tck(dut, ir=1)
    return out & 1


@cocotb.test()
async def test_every_digit_pattern(dut: Dut):
    """Confere o padrão de cada dígito."""
    await start(dut)
    for digit in range(16):
        await core_write(dut, digit * 0x111111)
        check_equal(
            int(dut.o_hex.value),
            expected_hex(digit * 0x111111),
            f"digit {digit:X}",
        )


@cocotb.test()
async def test_each_digit_is_its_own_position(dut: Dut):
    """Confere que cada dígito ocupa a própria posição."""
    await start(dut)
    await core_write(dut, 0x123456)
    check_equal(int(dut.o_hex.value), expected_hex(0x123456))
    check_equal(int(dut.o_value.value), 0x123456)


@cocotb.test()
async def test_core_write_and_read_back(dut: Dut):
    """Confere a escrita e a leitura de volta pelo core."""
    await start(dut)
    check_equal(await core_read(dut), 0)
    await core_write(dut, 0xFFABCDEF)
    check_equal(
        await core_read(dut), 0xABCDEF, "only the 24 low bits are kept"
    )
    check_equal(await core_read(dut, addr=1), 0, "other words read zero")
    await core_write(dut, 0x777777, addr=1)
    check_equal(
        await core_read(dut), 0xABCDEF, "a write to another word is ignored"
    )


@cocotb.test()
async def test_host_write_and_read(dut: Dut):
    """Confere a escrita e a leitura pelo host."""
    await start(dut)
    check_equal(await scan(dut, 0x00000F), 0)
    for _ in range(6):
        await post_edge(dut)
    check_equal(int(dut.o_value.value), 0x00000F)
    check_equal(await core_read(dut), 0x00000F)
    check_equal(
        await scan(dut), 0x00000F, "a scan without the write bit only reads"
    )
    for _ in range(6):
        await post_edge(dut)
    check_equal(int(dut.o_value.value), 0x00000F)


@cocotb.test()
async def test_host_sees_the_core_write(dut: Dut):
    """Confere que o host vê a escrita do core."""
    await start(dut)
    await core_write(dut, 0x5A5A5A)
    check_equal(await scan(dut), 0x5A5A5A)


@cocotb.test()
async def test_the_value_survives_a_program_reset_not_the_hardware_reset(
    dut: Dut,
):
    """Confere que o valor sobrevive ao reset do programa.

    Ele não sobrevive ao reset de hardware.

    """
    await start(dut)
    await core_write(dut, 0x00AB01)
    for _ in range(10):
        await post_edge(dut)
    check_equal(
        int(dut.o_value.value),
        0x00AB01,
        "the display keeps the value between two programs",
    )
    await reset_pulse(dut)
    check_equal(int(dut.o_value.value), 0, "the reset clears it")


@cocotb.test()
async def test_a_thousand_writes_read_back_without_a_difference(dut: Dut):
    """Confere que mil escritas são lidas de volta sem diferença."""
    await start(dut)
    rng = Prng(7)
    for i in range(1000):
        value = rng.getrandbits(24)
        if i % 2:
            await core_write(dut, value)
        else:
            await scan(dut, value)
            for _ in range(6):
                await post_edge(dut)
        check_equal(int(dut.o_value.value), value)
        check_equal(await scan(dut), value, f"scan {i}")
        check_equal(await core_read(dut), value)


@cocotb.test()
async def test_failure_flag_starts_clear_and_the_host_sets_and_clears_it(
    dut: Dut,
):
    """Confere que a flag de falha começa limpa.

    O host a levanta e a apaga.

    """
    await start(dut)
    check_equal(int(dut.o_fail.value), 0)
    check_equal(await scan_fail(dut), 0)
    check_equal(
        await scan_fail(dut, True), 0, "the scan returns the flag as it was"
    )
    check_equal(int(dut.o_fail.value), 1)
    check_equal(
        await scan_fail(dut), 1, "a scan without the write bit only reads"
    )
    check_equal(int(dut.o_fail.value), 1)
    check_equal(await scan_fail(dut, False), 1)
    check_equal(int(dut.o_fail.value), 0)


@cocotb.test()
async def test_failure_flag_is_independent_of_the_value_and_the_reset(
    dut: Dut,
):
    """Confere que a flag de falha independe do valor.

    Ela também independe do reset.

    """
    await start(dut)
    await scan_fail(dut, True)
    await core_write(dut, 0x123456)
    check_equal(int(dut.o_fail.value), 1, "a display write leaves the flag")
    check_equal(await scan(dut, 0xABCDEF), 0x123456)
    for _ in range(6):
        await post_edge(dut)
    check_equal(int(dut.o_fail.value), 1, "a value scan leaves the flag")
    await reset_pulse(dut)
    check_equal(int(dut.o_value.value), 0)
    check_equal(
        int(dut.o_fail.value), 1, "the core reset does not clear the flag"
    )
