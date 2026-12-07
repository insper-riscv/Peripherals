"""Verificações comuns dos grupos do seg_display, por layout.

Um layout diz quantos dígitos o display tem e quais dígitos cada
grupo lista, na ordem escrita. O dígito k de um grupo fica nos bits 4k+3
a 4k da palavra 0 do grupo; um dígito fora dos grupos fica apagado.
"""

from dataclasses import dataclass

import cocotb

from tests.python.unittests.checks import check_equal
from tests.python.unittests.display.patterns import PATTERNS
from tests.python.unittests.display.seg_display import (
    core_read,
    core_write,
    start,
)
from tests.python.unittests.dut import Dut

GROUP_WORDS = 16
FULL_DIGITS = 8
UPPER_NIBBLE = 0xF << 28


@dataclass(frozen=True)
class Layout:
    """Layout de dígitos de um display.

    Attributes
    ----------
    digits : int
        Dígitos do display.
    groups : tuple[tuple[int, ...], ...]
        Índices dos dígitos de cada grupo, na ordem escrita.
    has_dp : bool
        Dígitos têm o oitavo segmento (o ponto decimal).
    """

    digits: int
    groups: tuple[tuple[int, ...], ...]
    has_dp: bool = False

    def width(self) -> int:
        """Retorna os bits de o_hex por dígito."""
        return 8 if self.has_dp else 7

    def blank(self) -> int:
        """Retorna o padrão de um dígito apagado, ativo em baixo."""
        return (1 << self.width()) - 1

    def listed(self) -> set[int]:
        """Retorna os dígitos que estão em algum grupo."""
        return {d for group in self.groups for d in group}


def segments(layout: Layout, value: int) -> int:
    """Retorna o o_hex esperado para um valor guardado."""
    out = 0
    for n in range(layout.digits):
        pattern = PATTERNS[(value >> (4 * n)) & 0xF]
        if n not in layout.listed():
            pattern = layout.blank() & 0x7F
        if layout.has_dp:
            pattern |= 0x80
        out |= pattern << (layout.width() * n)
    return out


async def check_groups(dut: Dut, layout: Layout) -> None:
    """Cada grupo escreve e lê só os próprios dígitos."""
    await start(dut)
    check_equal(int(dut.o_hex.value), segments(layout, 0), "after reset")
    stored = 0
    for g, members in enumerate(layout.groups):
        word = 0
        for k, digit in enumerate(members):
            nibble = (g * 5 + k * 3 + 1) & 0xF
            word |= nibble << (4 * k)
            stored &= ~(0xF << (4 * digit))
            stored |= nibble << (4 * digit)
        junk = UPPER_NIBBLE if len(members) < FULL_DIGITS else 0
        await core_write(dut, 0xFFFF_FFFF & (word | junk), g * GROUP_WORDS)
        check_equal(int(dut.o_value.value), stored, f"value after group {g}")
        check_equal(
            int(dut.o_hex.value),
            segments(layout, stored),
            f"segments after group {g}",
        )
        got = await core_read(dut, g * GROUP_WORDS)
        check_equal(got, word, f"read of group {g}")


async def check_unused(dut: Dut, layout: Layout) -> None:
    """Outras palavras, grupos e dígitos apagados ficam mudos."""
    await start(dut)
    count = len(layout.groups)
    for g in range(count):
        await core_write(dut, 0xFFFF_FFFF, g * GROUP_WORDS)
        for word in range(1, GROUP_WORDS):
            check_equal(
                await core_read(dut, g * GROUP_WORDS + word),
                0,
                f"group {g} word {word}",
            )
    stored = int(dut.o_value.value)
    for g in range(count, 16):
        await core_write(dut, 0xFFFF_FFFF, g * GROUP_WORDS)
        check_equal(
            await core_read(dut, g * GROUP_WORDS), 0, f"missing group {g}"
        )
    check_equal(
        int(dut.o_value.value), stored, "writes to missing groups are ignored"
    )
    for g in range(count):
        await core_write(dut, 0, g * GROUP_WORDS + 1)
    check_equal(
        int(dut.o_value.value), stored, "writes to other words are ignored"
    )
    for digit in range(layout.digits):
        if digit in layout.listed():
            continue
        hex_value = int(dut.o_hex.value)
        check_equal(
            (hex_value >> (layout.width() * digit)) & layout.blank(),
            layout.blank(),
            f"digit {digit} blank",
        )


def tests(layout: Layout) -> dict[str, object]:
    """Monta os testes cocotb de um layout, para um módulo enxuto.

    Parameters
    ----------
    layout : Layout
        O layout de dígitos que os testes conferem.

    Returns
    -------
    dict[str, object]
        Os testes por nome, para o espaço de nomes do módulo de teste.
    """

    @cocotb.test()
    async def test_groups(dut: Dut) -> None:
        """Cada grupo escreve e lê só os próprios dígitos."""
        await check_groups(dut, layout)

    @cocotb.test()
    async def test_unused(dut: Dut) -> None:
        """Outras palavras, grupos e dígitos apagados ficam mudos."""
        await check_unused(dut, layout)

    return {"test_groups": test_groups, "test_unused": test_unused}
