"""Testa o PLIC.

Cobre prioridade, limiar, enable, claim, complete e gateway.
"""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.unittests.PLIC.registers import (
    CLAIM,
    MASK32,
    PENDING_BASE,
    THRESHOLD,
    enable_word,
    pending_word,
    priority,
)
from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import PlicDut
from tests.python.utils.rng import seeded

RANDOM_STEPS = 3000
SEED = 0x91C
WORD_SOURCES = 32
MIN_SOURCES_TIE = 3
MIN_BITS_TIE = 2
MIN_SOURCES_PAIR = 2
MIN_BITS_PAIR = 2
LINE_TOGGLE_PROB = 0.15
WRITE_BELOW = 0.3
READ_BELOW = 0.6


def eq(actual: int, expected: int, message: str = "") -> None:
    """Falha o teste em andamento se dois valores diferem.

    Parameters
    ----------
    actual : int
        O valor observado.
    expected : int
        O valor esperado.
    message : str
        Texto da falha.
    """
    check(actual == expected, f"{message}: {actual:#x} != {expected:#x}")


def sources_of(dut: PlicDut) -> int:
    """Devolve o número de fontes a partir da largura da porta.

    Parameters
    ----------
    dut : PlicDut
        O projeto sob teste.

    Returns
    -------
    int
        O número de fontes.
    """
    return len(dut.i_sources)


async def prio_bits_of(dut: PlicDut) -> int:
    """Devolve a largura da prioridade, pelo registrador de limiar.

    Parameters
    ----------
    dut : PlicDut
        O projeto sob teste.

    Returns
    -------
    int
        O número de bits de prioridade.
    """
    await bus.write(dut, THRESHOLD, MASK32)
    value = await bus.read(dut, THRESHOLD)
    await bus.write(dut, THRESHOLD, 0)
    return value.bit_length()


async def start(dut: PlicDut) -> tuple[int, int]:
    """Reinicia o PLIC com as linhas em zero e descobre seus generics.

    Parameters
    ----------
    dut : PlicDut
        O projeto sob teste.

    Returns
    -------
    tuple[int, int]
        O número de fontes e de bits de prioridade.
    """
    dut.i_sources.value = 0
    await bus.reset(dut)
    bits = await prio_bits_of(dut)
    return sources_of(dut), bits


async def program(
    dut: PlicDut, source: int, level: int, enabled: bool = True
) -> None:
    """Define a prioridade e o bit enable de uma fonte.

    Parameters
    ----------
    dut : PlicDut
        O projeto sob teste.
    source : int
        Identificador da fonte.
    level : int
        Prioridade.
    enabled : bool
        Se a fonte está habilitada.
    """
    await bus.write(dut, priority(source), level)
    word = await bus.read(dut, enable_word(source))
    bit = 1 << (source % 32)
    word = (word | bit) if enabled else (word & ~bit)
    await bus.write(dut, enable_word(source), word)


async def line(dut: PlicDut, source: int, value: int) -> None:
    """Conduz uma linha de fonte e deixa o gateway vê-la por um ciclo.

    Parameters
    ----------
    dut : PlicDut
        O projeto sob teste.
    source : int
        Identificador da fonte.
    value : int
        Nível da linha.
    """
    current = int(dut.i_sources.value)
    mask = 1 << (source - 1)
    dut.i_sources.value = (current | mask) if value else (current & ~mask)
    await bus.cycles(dut, 1)


@cocotb.test()
async def test_reset_state(dut: PlicDut) -> None:
    """Verifica que após o reset nada está pending ou interrompe."""
    count, _ = await start(dut)
    eq(int(dut.o_meip.value), 0, "meip")
    eq(await bus.read(dut, CLAIM), 0, "claim")
    eq(await bus.read(dut, THRESHOLD), 0, "threshold")
    for source in range(0, count + 1):
        eq(await bus.read(dut, priority(source)), 0, f"priority {source}")
    eq(await bus.read(dut, PENDING_BASE), 0, "pending")
    eq(await bus.read(dut, enable_word(1)), 0, "enable")


@cocotb.test()
async def test_registers(dut: PlicDut) -> None:
    """Verifica priority_bits em prioridade e limiar e zero nos vãos."""
    count, bits = await start(dut)
    top = (1 << bits) - 1
    for source in (1, count, (count + 1) // 2):
        await bus.write(dut, priority(source), MASK32)
        eq(await bus.read(dut, priority(source)), top, f"priority {source}")
        await bus.write(dut, priority(source), 0)
    await bus.write(dut, priority(0), MASK32)
    eq(await bus.read(dut, priority(0)), 0, "source 0 priority")
    await bus.write(dut, THRESHOLD, MASK32)
    eq(await bus.read(dut, THRESHOLD), top, "threshold")
    await bus.write(dut, THRESHOLD, 0)
    # A palavra enable guarda só fontes existentes; o bit 0 é a fonte 0.
    await bus.write(dut, enable_word(0), MASK32)
    expected = sum(1 << s for s in range(1, count + 1) if s < WORD_SOURCES)
    eq(await bus.read(dut, enable_word(0)), expected, "enable word 0")
    await bus.write(dut, enable_word(0), 0)
    # Endereços fora do mapa leem zero e ignoram escritas.
    for address in (
        priority(count + 1),
        pending_word(count) + 0x40,
        0x7FFFF,
        CLAIM + 1,
    ):
        if address < (1 << len(dut.i_address)):
            await bus.write(dut, address, MASK32)
            eq(await bus.read(dut, address), 0, f"gap {address:#x}")
    eq(int(dut.o_meip.value), 0, "meip")
    eq(await bus.read(dut, enable_word(0)), 0, "enable word untouched")


@cocotb.test()
async def test_claim_complete_flow(dut: PlicDut) -> None:
    """Verifica o fluxo de uma fonte: pending, MEIP, claim, complete."""
    count, _ = await start(dut)
    source = count
    await program(dut, source, 1)
    await line(dut, source, 1)
    eq(int(dut.o_meip.value), 1, "meip after the line rises")
    eq(
        await bus.read(dut, pending_word(source)),
        1 << (source % 32),
        "pending bit",
    )
    eq(await bus.read(dut, CLAIM), source, "claim")
    eq(int(dut.o_meip.value), 0, "meip after claim")
    eq(await bus.read(dut, pending_word(source)), 0, "pending after claim")
    # A linha segue alta: fica mascarada até o complete.
    await bus.cycles(dut, 4)
    eq(int(dut.o_meip.value), 0, "masked while in flight")
    eq(await bus.read(dut, CLAIM), 0, "claim while masked")
    await bus.write(dut, CLAIM, source)
    await bus.cycles(dut, 1)
    eq(
        int(dut.o_meip.value),
        1,
        "level still high: a new request after complete",
    )
    eq(await bus.read(dut, CLAIM), source, "second claim")
    await line(dut, source, 0)
    await bus.write(dut, CLAIM, source)
    await bus.cycles(dut, 3)
    eq(int(dut.o_meip.value), 0, "line low at complete: no new request")


@cocotb.test()
async def test_pending_survives_line_drop(dut: PlicDut) -> None:
    """Verifica o pedido pending após a queda da linha até o claim."""
    count, _ = await start(dut)
    await program(dut, 1, 1)
    await line(dut, 1, 1)
    await line(dut, 1, 0)
    await bus.cycles(dut, 2)
    eq(int(dut.o_meip.value), 1, "meip kept")
    eq(await bus.read(dut, CLAIM), 1, "claim")
    eq(count >= 1, True)


@cocotb.test()
async def test_priority_zero_never_interrupts(dut: PlicDut) -> None:
    """Verifica que prioridade 0 não levanta MEIP nem vence o claim."""
    count, _ = await start(dut)
    await program(dut, count, 0)
    await line(dut, count, 1)
    await bus.cycles(dut, 2)
    eq(await bus.read(dut, pending_word(count)), 1 << (count % 32), "pending")
    eq(int(dut.o_meip.value), 0, "meip")
    eq(await bus.read(dut, CLAIM), 0, "claim")
    await bus.write(dut, THRESHOLD, MASK32)
    eq(await bus.read(dut, CLAIM), 0, "claim with the maximum threshold")
    eq(await bus.read(dut, pending_word(count)), 1 << (count % 32), "kept")
    await bus.write(dut, THRESHOLD, 0)
    await bus.write(dut, priority(count), 1)
    eq(int(dut.o_meip.value), 1, "meip with priority 1")
    if count >= MIN_SOURCES_PAIR:
        # A fonte de prioridade 0 não toma o claim de uma fonte ativa.
        await bus.write(dut, priority(count), 0)
        await program(dut, 1, 1)
        await line(dut, 1, 1)
        eq(await bus.read(dut, CLAIM), 1, "claim skips priority zero")
        eq(await bus.read(dut, CLAIM), 0, "priority zero left")


@cocotb.test()
async def test_threshold(dut: PlicDut) -> None:
    """Verifica que o limiar mascara só o MEIP, não o claim."""
    count, bits = await start(dut)
    top = (1 << bits) - 1
    await program(dut, 1, top)
    await line(dut, 1, 1)
    eq(int(dut.o_meip.value), 1, "above a zero threshold")
    await bus.write(dut, THRESHOLD, top)
    eq(int(dut.o_meip.value), 0, "equal to the threshold")
    eq(await bus.read(dut, CLAIM), 1, "claim at the threshold")
    eq(await bus.read(dut, pending_word(1)), 0, "pending after claim")
    eq(await bus.read(dut, CLAIM), 0, "claim while masked")
    await bus.write(dut, CLAIM, 1)
    await bus.cycles(dut, 1)
    eq(int(dut.o_meip.value), 0, "new request at the threshold")
    if top > 1:
        await bus.write(dut, THRESHOLD, top - 1)
        eq(int(dut.o_meip.value), 1, "one above the threshold")
        eq(await bus.read(dut, CLAIM), 1, "claim above the threshold")
    eq(count >= 1, True)


@cocotb.test()
async def test_claim_polling_with_maximum_threshold(dut: PlicDut) -> None:
    """Verifica o polling por claim com o limiar no máximo."""
    count, bits = await start(dut)
    top = (1 << bits) - 1
    await bus.write(dut, THRESHOLD, top)
    levels = {1: 1}
    if count >= MIN_SOURCES_PAIR:
        levels[count] = top
    for source, level in levels.items():
        await program(dut, source, level)
        await line(dut, source, 1)
    eq(int(dut.o_meip.value), 0, "meip masked by the threshold")
    # Maior prioridade primeiro e, no empate, o menor id.
    for source in sorted(levels, key=lambda n: (-levels[n], n)):
        eq(await bus.read(dut, CLAIM), source, f"claim {source}")
        eq(int(dut.o_meip.value), 0, "meip while polling")
    eq(await bus.read(dut, CLAIM), 0, "nothing left")


@cocotb.test()
async def test_enable(dut: PlicDut) -> None:
    """Verifica que fonte desabilitada fica pending sem interromper."""
    count, _ = await start(dut)
    await program(dut, count, 1, enabled=False)
    await line(dut, count, 1)
    await bus.cycles(dut, 1)
    eq(await bus.read(dut, pending_word(count)), 1 << (count % 32), "pending")
    eq(int(dut.o_meip.value), 0, "meip")
    await program(dut, count, 1, enabled=True)
    eq(int(dut.o_meip.value), 1, "meip after enable")
    await program(dut, count, 1, enabled=False)
    eq(int(dut.o_meip.value), 0, "meip after disable")


@cocotb.test()
async def test_priority_and_tie(dut: PlicDut) -> None:
    """Verifica que a maior prioridade vence e o empate, o menor id."""
    count, bits = await start(dut)
    if count < MIN_SOURCES_TIE or bits < MIN_BITS_TIE:
        return
    top = (1 << bits) - 1
    for source in (1, 2, 3):
        await program(dut, source, 1)
        await line(dut, source, 1)
    eq(await bus.read(dut, CLAIM), 1, "tie among 1, 2 and 3")
    eq(await bus.read(dut, CLAIM), 2, "tie among 2 and 3")
    await program(dut, 3, top)
    eq(await bus.read(dut, CLAIM), 3, "higher priority, higher id")
    eq(await bus.read(dut, CLAIM), 0, "nothing left")


@cocotb.test()
async def test_masked_source_and_complete_rules(dut: PlicDut) -> None:
    """Verifica que complete de id errado ou desabilitado não age."""
    count, _ = await start(dut)
    source = min(2, count)
    await program(dut, source, 1)
    await line(dut, source, 1)
    eq(await bus.read(dut, CLAIM), source, "claim")
    other = source + 1 if source < count else source - 1
    for wrong in (0, other, count + 1, 0x80000000 | source, MASK32):
        await bus.write(dut, CLAIM, wrong)
        await bus.cycles(dut, 2)
        eq(int(dut.o_meip.value), 0, f"complete {wrong:#x} does not unmask")
    # O complete de uma fonte desabilitada é ignorado: segue mascarada.
    await program(dut, source, 1, enabled=False)
    await bus.write(dut, CLAIM, source)
    await program(dut, source, 1, enabled=True)
    await bus.cycles(dut, 2)
    eq(int(dut.o_meip.value), 0, "complete while disabled is ignored")
    await bus.write(dut, CLAIM, source)
    await bus.cycles(dut, 2)
    eq(int(dut.o_meip.value), 1, "complete of the claimed id unmasks")


@cocotb.test()
async def test_independent_gateways(dut: PlicDut) -> None:
    """Verifica que completar uma fonte não desmascara outra."""
    count, bits = await start(dut)
    if count < MIN_SOURCES_PAIR or bits < MIN_BITS_PAIR:
        return
    await program(dut, 1, 1)
    await program(dut, 2, 2)
    dut.i_sources.value = 3
    await bus.cycles(dut, 2)
    eq(await bus.read(dut, CLAIM), 2, "claim 2")
    eq(await bus.read(dut, CLAIM), 1, "claim 1")
    await bus.write(dut, CLAIM, 2)
    await bus.cycles(dut, 2)
    eq(await bus.read(dut, CLAIM), 2, "2 is back, 1 is still masked")
    eq(await bus.read(dut, CLAIM), 0, "1 stays masked")


@cocotb.test()
async def test_claim_read_without_candidate_is_inert(dut: PlicDut) -> None:
    """Verifica que um claim sem candidato devolve 0 e não muda nada."""
    count, _ = await start(dut)
    await program(dut, 1, 1, enabled=False)
    await line(dut, 1, 1)
    for _ in range(3):
        eq(await bus.read(dut, CLAIM), 0, "claim")
    eq(await bus.read(dut, pending_word(1)), 2, "pending kept")
    eq(count >= 1, True)


@cocotb.test()
async def test_every_source(dut: PlicDut) -> None:
    """Verifica que cada fonte, até o maior id, é reclamada por id."""
    count, _ = await start(dut)
    step = max(1, count // 40)
    for source in sorted({1, count} | set(range(1, count + 1, step))):
        await program(dut, source, 1)
        await line(dut, source, 1)
        eq(await bus.read(dut, CLAIM), source, f"claim {source}")
        await bus.write(dut, CLAIM, source)
        await line(dut, source, 0)
        await program(dut, source, 0, enabled=False)
        eq(int(dut.o_meip.value), 0, f"meip after {source}")


class Model:
    """Modelo de referência do PLIC, um passo por borda de clock.

    Parameters
    ----------
    count : int
        Número de fontes.
    bits : int
        Largura da prioridade em bits.
    """

    def __init__(self, count: int, bits: int) -> None:
        self.count = count
        self.bits = bits
        self.prio = [0] * (count + 1)
        self.enable = [False] * (count + 1)
        self.thr = 0
        self.pend = [False] * (count + 1)
        self.fly = [False] * (count + 1)

    def winner(self) -> int:
        """Devolve a fonte reclamável ou 0, sem olhar o limiar."""
        best, best_id = 0, 0
        for n in range(1, self.count + 1):
            if self.pend[n] and self.enable[n] and self.prio[n] > best:
                best, best_id = self.prio[n], n
        return best_id

    def notify(self) -> bool:
        """Diz se há pedido ao núcleo, que o limiar mascara."""
        best_id = self.winner()
        return best_id != 0 and self.prio[best_id] > self.thr

    def read(self, address: int) -> int:
        """Devolve o dado que a leitura do endereço mostra agora."""
        mask = (1 << self.bits) - 1
        if address == THRESHOLD:
            return self.thr
        if address == CLAIM:
            return self.winner()
        if 1 <= address <= self.count:
            return self.prio[address] & mask
        for base, state in (
            (PENDING_BASE, self.pend),
            (enable_word(0), self.enable),
        ):
            if base <= address <= base + self.count // 32:
                word = address - base
                return sum(
                    1 << (n % 32)
                    for n in range(
                        max(1, word * 32), min(self.count, word * 32 + 31) + 1
                    )
                    if state[n]
                )
        return 0

    def _complete_target(self, write: bool, address: int, data: int) -> int:
        """Devolve a fonte que uma escrita em CLAIM completa, ou 0."""
        valid = 1 <= data <= self.count and self.enable[data]
        return data if (write and address == CLAIM and valid) else 0

    def _write_registers(self, address: int, data: int) -> None:
        """Aplica uma escrita em limiar, prioridade e enable."""
        mask = (1 << self.bits) - 1
        if address == THRESHOLD:
            self.thr = data & mask
        for n in range(1, self.count + 1):
            if address == n:
                self.prio[n] = data & mask
            if address == enable_word(n):
                self.enable[n] = bool((data >> (n % 32)) & 1)

    def _update_gateways(self, lines: int, claimed: int, done: int) -> None:
        """Avança os flags pending e em andamento de cada gateway."""
        for n in range(1, self.count + 1):
            old_fly = self.fly[n]
            if claimed == n:
                self.pend[n] = False
            if done == n:
                self.fly[n] = False
            if (lines >> (n - 1)) & 1 and not old_fly:
                self.pend[n] = True
                self.fly[n] = True

    def step(
        self, lines: int, write: bool, read: bool, address: int, data: int
    ) -> None:
        """Avança o modelo por uma borda de clock."""
        claimed = self.winner() if (read and address == CLAIM) else 0
        done = self._complete_target(write, address, data)
        if write:
            self._write_registers(address, data)
        self._update_gateways(lines, claimed, done)


@cocotb.test()
async def test_random_against_model(dut: PlicDut) -> None:
    """Verifica que leituras e MEIP aleatórios seguem o modelo."""
    count, bits = await start(dut)
    rng = seeded(SEED + count)
    model = Model(count, bits)
    lines = 0
    address_limit = 1 << len(dut.i_address)
    registers = [THRESHOLD, CLAIM, CLAIM]
    registers += [priority(n) for n in range(0, count + 2)]
    registers += [enable_word(n) for n in range(0, count + 1, 32)]
    registers += [pending_word(n) for n in range(0, count + 1, 32)]
    registers += [rng.randrange(address_limit) for _ in range(4)]
    for _ in range(RANDOM_STEPS):
        for n in range(count):
            if rng.random() < LINE_TOGGLE_PROB:
                lines ^= 1 << n
        address = rng.choice(registers)
        op = rng.random()
        write, read = op < WRITE_BELOW, WRITE_BELOW <= op < READ_BELOW
        data = rng.choice(
            [
                rng.getrandbits(32),
                rng.randrange(count + 2),
                rng.getrandbits(bits),
            ]
        )
        dut.i_sources.value = lines
        dut.i_address.value = address
        dut.i_data_in.value = data
        dut.i_write.value = int(write)
        dut.i_read.value = int(read)
        await Timer(1, unit="ns")
        eq(int(dut.o_meip.value), int(model.notify()), "meip")
        eq(
            int(dut.o_data_out.value),
            model.read(address),
            f"read {address:#x}",
        )
        model.step(lines, write, read, address, data)
        await RisingEdge(dut.i_clk)
        await Timer(1, unit="ns")
