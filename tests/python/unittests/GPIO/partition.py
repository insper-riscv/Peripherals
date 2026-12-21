"""Verificações comuns do bloco GPIO adaptativo, por layout de pinos.

Um layout diz quantos pinos o bloco tem, quais pinos cada grupo lista
(na ordem escrita), a direção fixa de cada pino e sua
polaridade.
Cada módulo de teste de partição monta um Layout e roda as verificações.
"""

from dataclasses import dataclass

import cocotb

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import GpioDut

DIR, OUT_LOAD, OUT_SET, OUT_CLR, OUT_TGL = 0, 1, 2, 3, 4
IRQ_MASK, RISE_MASK, FALL_MASK, IRQ_STAT, PINS, LEVEL_MASK = 5, 6, 7, 8, 9, 10
GROUP_WORDS = 16
WORD_MASK = 0xFFFFFFFF
SYNC_CYCLES = 4
PATTERN = 0x5A5A5A5A


@dataclass(frozen=True)
class Layout:
    """Layout de pinos de um bloco.

    Attributes
    ----------
    pins : int
        Pinos do bloco.
    groups : tuple[tuple[int, ...], ...]
        Índices dos pinos de cada grupo, na ordem escrita.
    dirs : str
        Um caractere por pino: f livre, i só entrada, o só saída.
    lows : str
        Um caractere por pino: h ativo em alto, l ativo em baixo.
    """

    pins: int
    groups: tuple[tuple[int, ...], ...]
    dirs: str
    lows: str

    def place(self, pin: int) -> tuple[int, int] | None:
        """Retorna o (grupo, bit) de um pino, ou None se está off."""
        for g, members in enumerate(self.groups):
            if pin in members:
                return g, members.index(pin)
        return None

    def mask(self, g: int) -> int:
        """Retorna a máscara dos bits que um grupo tem."""
        return (1 << len(self.groups[g])) - 1

    def fixed_dir(self, g: int) -> tuple[int, int]:
        """Retorna os uns fixos e a máscara fixa do DIR de um grupo."""
        ones = mask = 0
        for k, pin in enumerate(self.groups[g]):
            if self.dirs[pin] != "f":
                mask |= 1 << k
                ones |= (self.dirs[pin] == "o") << k
        return ones, mask

    def eff_dir(self, g: int, written: int) -> int:
        """Retorna o valor de DIR que um grupo lê após uma escrita."""
        ones, mask = self.fixed_dir(g)
        return ((written & ~mask) | ones) & self.mask(g)


def addr(group: int, register: int) -> int:
    """Retorna o endereço de palavra de um registrador de um grupo."""
    return group * GROUP_WORDS + register


def expected_pin(
    layout: Layout, state: list[tuple[int, int]], pin: int
) -> str:
    """Retorna o nível resolvido de um pino: 0, 1 ou Z.

    Parameters
    ----------
    layout : Layout
        O layout de pinos.
    state : list[tuple[int, int]]
        O par (DIR escrito, OUT_LOAD) de cada grupo.
    pin : int
        O pino.

    Returns
    -------
    str
        O nível do pino.
    """
    place = layout.place(pin)
    low = layout.lows[pin] == "l"
    if place is None:
        return ("1" if low else "0") if layout.dirs[pin] == "o" else "Z"
    g, k = place
    written, value = state[g]
    if (layout.eff_dir(g, written) >> k) & 1:
        return str(((value >> k) & 1) ^ low)
    return "Z"


def expected_pins(layout: Layout, state: list[tuple[int, int]]) -> str:
    """Retorna os pinos resolvidos, do mais significativo ao menos.

    Parameters
    ----------
    layout : Layout
        O layout de pinos.
    state : list[tuple[int, int]]
        O par (DIR escrito, OUT_LOAD) de cada grupo.

    Returns
    -------
    str
        Um caractere por pino: 0, 1 ou Z.
    """
    return "".join(
        expected_pin(layout, state, pin)
        for pin in reversed(range(layout.pins))
    )


async def setup(dut: GpioDut) -> None:
    """Solta os pinos e reseta o projeto."""
    dut.i_pin_drive.value = 0
    dut.i_pin_drive_en.value = 0
    await bus.reset(dut)


async def check_registers(dut: GpioDut, layout: Layout) -> None:
    """Cada grupo guarda o próprio DIR e OUT, mascarados ao tamanho."""
    await setup(dut)
    count = len(layout.groups)
    for g in range(count):
        await bus.write(dut, addr(g, OUT_LOAD), WORD_MASK)
    for g in range(count):
        got = await bus.read(dut, addr(g, OUT_LOAD))
        check(got == layout.mask(g), f"group {g} OUT_LOAD {got:#x}")
    await bus.write(dut, addr(0, OUT_CLR), WORD_MASK)
    check(await bus.read(dut, addr(0, OUT_LOAD)) == 0, "group 0 cleared")
    for g in range(1, count):
        got = await bus.read(dut, addr(g, OUT_LOAD))
        check(got == layout.mask(g), f"group {g} untouched by group 0")
    for g in range(count):
        await bus.write(dut, addr(g, DIR), WORD_MASK)
        got = await bus.read(dut, addr(g, DIR))
        check(got == layout.eff_dir(g, WORD_MASK), f"group {g} DIR {got:#x}")
        await bus.write(dut, addr(g, DIR), 0)
        got = await bus.read(dut, addr(g, DIR))
        check(got == layout.eff_dir(g, 0), f"group {g} DIR cleared {got:#x}")


async def check_pin_mapping(dut: GpioDut, layout: Layout) -> None:
    """O bit k de um grupo aciona o k-ésimo pino; pinos off ficam."""
    await setup(dut)
    count = len(layout.groups)
    state = [(0, 0)] * count
    check(
        str(dut.o_pins.value) == expected_pins(layout, state),
        f"after reset {dut.o_pins.value}",
    )
    for g in range(count):
        value = PATTERN & layout.mask(g)
        await bus.write(dut, addr(g, OUT_LOAD), value)
        state[g] = (state[g][0], value)
        await bus.write(dut, addr(g, DIR), WORD_MASK)
        state[g] = (WORD_MASK, value)
        want = expected_pins(layout, state)
        check(
            str(dut.o_pins.value) == want,
            f"group {g}: {dut.o_pins.value} != {want}",
        )
    for g in range(count):
        await bus.write(dut, addr(g, OUT_TGL), WORD_MASK)
        state[g] = (state[g][0], state[g][1] ^ layout.mask(g))
        want = expected_pins(layout, state)
        check(
            str(dut.o_pins.value) == want,
            f"toggle {g}: {dut.o_pins.value} != {want}",
        )


def external_mask(layout: Layout) -> int:
    """Retorna os pinos que o exterior pode acionar (não só saída)."""
    return sum(1 << p for p in range(layout.pins) if layout.dirs[p] != "o")


async def check_group_pins(
    dut: GpioDut, layout: Layout, g: int, level: int
) -> None:
    """Confere o PINS de um grupo com os níveis acionados por fora."""
    got = await bus.read(dut, addr(g, PINS))
    for k, pin in enumerate(layout.groups[g]):
        if layout.dirs[pin] == "o":
            continue
        want = ((level >> pin) & 1) ^ (layout.lows[pin] == "l")
        check((got >> k) & 1 == want, f"group {g} bit {k} pin {pin}")
    check(got & ~layout.mask(g) == 0, f"group {g} high bits {got:#x}")


async def check_pins_read(dut: GpioDut, layout: Layout) -> None:
    """O PINS de um grupo é o nível sincronizado dos seus pinos."""
    await setup(dut)
    for level in (0x5555_5555, 0x2AAA_AAAA):
        dut.i_pin_drive.value = level & ((1 << layout.pins) - 1)
        dut.i_pin_drive_en.value = external_mask(layout)
        await bus.cycles(dut, SYNC_CYCLES)
        for g in range(len(layout.groups)):
            await check_group_pins(dut, layout, g, level)


async def check_unmapped(dut: GpioDut, layout: Layout) -> None:
    """Confere que grupo ausente e registrador sem uso leem zero."""
    await setup(dut)
    count = len(layout.groups)
    for g in range(count):
        for register in (11, 12, 13, 14, 15):
            got = await bus.read(dut, addr(g, register))
            check(got == 0, f"group {g} register {register}")
    for g in range(count, 1 << max(0, (count - 1).bit_length())):
        await bus.write(dut, addr(g, OUT_LOAD), WORD_MASK)
        for register in (DIR, OUT_LOAD, PINS, IRQ_STAT):
            got = await bus.read(dut, addr(g, register))
            check(got == 0, f"missing group {g} register {register}")
    for g in range(count):
        got = await bus.read(dut, addr(g, OUT_LOAD))
        check(got == 0, f"group {g} intact")


async def check_group_irq(
    dut: GpioDut, layout: Layout, g: int, k: int
) -> None:
    """Levanta uma borda no bit k do grupo g e confere quem a vê."""
    count = len(layout.groups)
    pin = layout.groups[g][k]
    idle = (1 << pin) if layout.lows[pin] == "l" else 0
    dut.i_pin_drive_en.value = external_mask(layout)
    dut.i_pin_drive.value = idle
    await bus.cycles(dut, SYNC_CYCLES)
    for h in range(count):
        await bus.write(dut, addr(h, IRQ_MASK), WORD_MASK)
        await bus.write(dut, addr(h, RISE_MASK), WORD_MASK)
    await bus.read_clear(dut, addr(g, IRQ_STAT))
    dut.i_pin_drive.value = (1 << pin) ^ idle
    await bus.cycles(dut, SYNC_CYCLES)
    check(int(dut.o_irq.value) == 1, f"group {g}: o_irq")
    for h in range(count):
        got = await bus.read_clear(dut, addr(h, IRQ_STAT))
        want = (1 << k) if h == g else 0
        check(got == want, f"group {g}: IRQ_STAT of {h} is {got:#x}")
    check(int(dut.o_irq.value) == 0, f"group {g}: cleared by the read")
    for h in range(count):
        await bus.write(dut, addr(h, IRQ_MASK), 0)
        await bus.write(dut, addr(h, RISE_MASK), 0)
    dut.i_pin_drive.value = idle
    await bus.cycles(dut, SYNC_CYCLES)
    for h in range(count):
        await bus.read_clear(dut, addr(h, IRQ_STAT))


async def check_irq(dut: GpioDut, layout: Layout) -> None:
    """Confere que uma borda fica pendente só no próprio grupo."""
    await setup(dut)
    for g, members in enumerate(layout.groups):
        inputs = [
            k for k, pin in enumerate(members) if layout.dirs[pin] != "o"
        ]
        if inputs:
            await check_group_irq(dut, layout, g, inputs[0])


def tests(layout: Layout) -> dict[str, object]:
    """Monta os testes cocotb de um layout, para um módulo enxuto.

    Parameters
    ----------
    layout : Layout
        O layout de pinos que os testes conferem.

    Returns
    -------
    dict[str, object]
        Os testes por nome, para o namespace do módulo de teste.
    """

    @cocotb.test()
    async def test_registers(dut: GpioDut) -> None:
        """Cada grupo guarda os próprios registradores, mascarados."""
        await check_registers(dut, layout)

    @cocotb.test()
    async def test_pin_mapping(dut: GpioDut) -> None:
        """O bit k de um grupo aciona o k-ésimo pino listado."""
        await check_pin_mapping(dut, layout)

    @cocotb.test()
    async def test_pins_read(dut: GpioDut) -> None:
        """O PINS segue os pinos listados com a sua polaridade."""
        await check_pins_read(dut, layout)

    @cocotb.test()
    async def test_unmapped(dut: GpioDut) -> None:
        """Grupos ausentes e registradores sem uso leem zero."""
        await check_unmapped(dut, layout)

    @cocotb.test()
    async def test_irq(dut: GpioDut) -> None:
        """Uma borda fica pendente só no próprio grupo."""
        await check_irq(dut, layout)

    return {
        "test_registers": test_registers,
        "test_pin_mapping": test_pin_mapping,
        "test_pins_read": test_pins_read,
        "test_unmapped": test_unmapped,
        "test_irq": test_irq,
    }
