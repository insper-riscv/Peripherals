"""CLINT: mtime, mtimecmp, msip e as saídas MTIP e MSIP."""

import itertools

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.CLINT.registers import (
    MASK32,
    MSIP,
    MTIME_HI,
    MTIME_LO,
    MTIMECMP_HI,
    MTIMECMP_LO,
)
from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import ClintDut

HOLD_CYCLES = 4
WRAP_HIGH_BEFORE = 3
WRAP_HIGH_AFTER = 4
READ_WINDOW = 40
HIGH_WORD = 7
CMP_LOW_WORD = 0x1234_5678
CMP_HIGH_WORD = 0x9ABC_DEF0
MTIME_START = 10
CMP_VALUE = 25


async def write64(dut: ClintDut, lo_addr: int, value: int) -> None:
    """Escreve um registrador de 64 bits, metade alta e depois a baixa.

    Parameters
    ----------
    dut : ClintDut
        O projeto sob teste.
    lo_addr : int
        Endereço da metade baixa (a metade alta é a palavra seguinte).
    value : int
        O valor de 64 bits.
    """
    await bus.write(dut, lo_addr + 1, value >> 32)
    await bus.write(dut, lo_addr, value & MASK32)


async def write_mtimecmp(dut: ClintDut, value: int) -> list[int]:
    """Escreve o mtimecmp com a sequência da porta do FreeRTOS.

    Parameters
    ----------
    dut : ClintDut
        O projeto sob teste.
    value : int
        O novo valor de 64 bits.

    Returns
    -------
    list[int]
        O MTIP visto em cada ciclo da sequência.
    """
    seen: list[int] = []
    for addr, data in (
        (MTIMECMP_LO, MASK32),
        (MTIMECMP_HI, value >> 32),
        (MTIMECMP_LO, value & MASK32),
    ):
        await bus.write(dut, addr, data)
        seen.append(int(dut.o_irq_timer.value))
    return seen


@cocotb.test()
async def test_reset_state(dut: ClintDut) -> None:
    """Após o reset: mtimecmp todo em um, msip zero, sem interrupção."""
    await bus.reset(dut)
    check(await bus.read(dut, MTIMECMP_LO) == MASK32)
    check(await bus.read(dut, MTIMECMP_HI) == MASK32)
    check(await bus.read(dut, MSIP) == 0)
    check(await bus.read(dut, MTIME_HI) == 0)
    check(int(dut.o_irq_timer.value) == 0)
    check(int(dut.o_irq_software.value) == 0)


@cocotb.test()
async def test_mtime_counts_one_per_cycle(dut: ClintDut) -> None:
    """As metades do mtime são graváveis e contam um por ciclo."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, (HIGH_WORD << 32) | 0x100)
    values = [await bus.read(dut, MTIME_LO) for _ in range(5)]
    check(values == [0x100 + k for k in range(5)], f"{values}")
    check(await bus.read(dut, MTIME_HI) == HIGH_WORD)


@cocotb.test()
async def test_mtime_output_is_the_64_bit_value(dut: ClintDut) -> None:
    """A saída o_mtime é o mtime inteiro, também no transbordo baixo."""
    await bus.reset(dut)
    start = 0x0000_0003_FFFF_FFFC
    await write64(dut, MTIME_LO, start)
    seen: list[int] = []
    for _ in range(8):
        await Timer(1, unit="ns")
        seen.append(int(dut.o_mtime.value))
        await RisingEdge(dut.i_clk)
    check(all(b - a == 1 for a, b in itertools.pairwise(seen)), f"{seen}")
    check(
        seen[0] >> 32 == WRAP_HIGH_BEFORE
        and seen[-1] >> 32 == WRAP_HIGH_AFTER,
        f"{seen}",
    )


@cocotb.test()
async def test_carry_is_visible_in_the_high_half(dut: ClintDut) -> None:
    """Leituras alta, baixa e alta no transbordo dão um só valor."""
    await bus.reset(dut)
    start = 0x0000_0003_FFFF_FFFC
    await write64(dut, MTIME_LO, start)
    for k in range(12):
        hi_a = await bus.read(dut, MTIME_HI)
        lo = await bus.read(dut, MTIME_LO)
        hi_b = await bus.read(dut, MTIME_HI)
        # As três leituras da iteração ficam em início + 3k + 0, 1, 2.
        base = start + 3 * k
        lo_wanted = (base + 1) & MASK32
        check(hi_a == (base >> 32), f"hi {hi_a:#x} at {base:#x}")
        check(lo == lo_wanted, f"lo {lo:#x} at {base + 1:#x}")
        check(hi_b == ((base + 2) >> 32), f"hi {hi_b:#x}")


@cocotb.test()
async def test_mtimecmp_reads_back(dut: ClintDut) -> None:
    """As duas metades do mtimecmp devolvem o que foi escrito."""
    await bus.reset(dut)
    await bus.write(dut, MTIMECMP_LO, CMP_LOW_WORD)
    await bus.write(dut, MTIMECMP_HI, CMP_HIGH_WORD)
    check(await bus.read(dut, MTIMECMP_LO) == CMP_LOW_WORD)
    check(await bus.read(dut, MTIMECMP_HI) == CMP_HIGH_WORD)


@cocotb.test()
async def test_mtip_is_the_registered_comparison(dut: ClintDut) -> None:
    """O MTIP é mtime >= mtimecmp do ciclo anterior, em todo ciclo."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, MTIME_START)
    await write64(dut, MTIMECMP_LO, CMP_VALUE)
    # Duas escritas rodaram após a do mtime, então a 1ª amostra é 12.
    first = MTIME_START + 2
    fired = None
    for k in range(READ_WINDOW):
        await bus.read(dut, MSIP)
        # Após a borda de leitura, o MTIP compara o ciclo amostrado.
        irq = int(dut.o_irq_timer.value)
        wanted = int(first + k >= CMP_VALUE)
        check(irq == wanted, f"cycle {k}: irq {irq}, wanted {wanted}")
        if irq and fired is None:
            fired = k
    check(fired == CMP_VALUE - first, f"first MTIP after sample {fired}")


@cocotb.test()
async def test_comparison_uses_all_64_bits(dut: ClintDut) -> None:
    """A metade alta decide antes da metade baixa."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, 0x1_0000_0000)
    await write64(dut, MTIMECMP_LO, 0xFFFF_FFFF)
    await bus.read(dut, MSIP)
    await bus.read(dut, MSIP)
    check(int(dut.o_irq_timer.value) == 1, "high half above")
    await write64(dut, MTIME_LO, 0xFFFF_FFF0)
    await write64(dut, MTIMECMP_LO, 0x1_0000_0005)
    for _ in range(4):
        await bus.read(dut, MSIP)
        check(int(dut.o_irq_timer.value) == 0, "low half above only")
    await write64(dut, MTIME_LO, 0x1_0000_0005)
    await write64(dut, MTIMECMP_LO, 0x1_0000_0005)
    await bus.read(dut, MSIP)
    await bus.read(dut, MSIP)
    check(int(dut.o_irq_timer.value) == 1, "equal values fire")


@cocotb.test()
async def test_port_sequence_never_fires_in_between(dut: ClintDut) -> None:
    """A sequência de escrita da porta não levanta MTIP indevido."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, 0x40)
    await write64(dut, MTIMECMP_LO, 0x80)
    for _ in range(3):
        await bus.read(dut, MSIP)
    seen = await write_mtimecmp(dut, 0x1_0000_0010)
    check(seen == [0, 0, 0], f"MTIP in the sequence: {seen}")
    for _ in range(HOLD_CYCLES):
        await bus.read(dut, MSIP)
        check(int(dut.o_irq_timer.value) == 0, "MTIP after the sequence")


@cocotb.test()
async def test_port_sequence_drops_a_pending_mtip(dut: ClintDut) -> None:
    """Subir a comparação acima do mtime baixa um MTIP pendente."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, 0x100)
    await write64(dut, MTIMECMP_LO, 0x80)
    for _ in range(3):
        await bus.read(dut, MSIP)
    check(int(dut.o_irq_timer.value) == 1, "pending")
    await write_mtimecmp(dut, 0x1000)
    for _ in range(3):
        await bus.read(dut, MSIP)
    check(int(dut.o_irq_timer.value) == 0, "dropped")


@cocotb.test()
async def test_naive_low_first_write_would_fire(dut: ClintDut) -> None:
    """Escrever a metade baixa primeiro levanta um MTIP espúrio."""
    await bus.reset(dut)
    await write64(dut, MTIME_LO, 0x40)
    await write64(dut, MTIMECMP_LO, 0x80)
    await bus.write(dut, MTIMECMP_LO, 0x10)
    await bus.read(dut, MSIP)
    await bus.read(dut, MSIP)
    check(int(dut.o_irq_timer.value) == 1, "the unsafe order fires")


@cocotb.test()
async def test_msip(dut: ClintDut) -> None:
    """O bit 0 do msip aciona o MSIP; os outros não são guardados."""
    await bus.reset(dut)
    await bus.write(dut, MSIP, 0xFFFF_FFFF)
    check(int(dut.o_irq_software.value) == 1)
    check(await bus.read(dut, MSIP) == 1, "only bit 0 is stored")
    await bus.write(dut, MSIP, 0xFFFF_FFFE)
    check(int(dut.o_irq_software.value) == 0)
    check(await bus.read(dut, MSIP) == 0)


@cocotb.test()
async def test_unmapped_addresses(dut: ClintDut) -> None:
    """Endereços fora do mapa leem zero e ignoram escritas."""
    await bus.reset(dut)
    for address in (1, 0x1000 - 1, 0x1002, 0x2FFD, 0x3FFF):
        await bus.write(dut, address, MASK32)
        check(await bus.read(dut, address) == 0, f"{address:#x}")
    check(await bus.read(dut, MSIP) == 0)
    check(await bus.read(dut, MTIMECMP_LO) == MASK32)
    check(int(dut.o_irq_software.value) == 0)
