"""Testa o PLIC_GATEWAY: um pedido pending, mascarado até o complete."""

import cocotb

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import PlicGatewayDut
from tests.python.utils.rng import seeded

RANDOM_STEPS = 2000
SEED = 0x6A7E
SOURCE_PROB = 0.5
CLAIM_PROB = 0.3
COMPLETE_PROB = 0.3


async def step(
    dut: PlicGatewayDut, source: int = 0, claim: int = 0, complete: int = 0
) -> int:
    """Conduz as entradas por um ciclo e devolve o bit pending.

    Parameters
    ----------
    dut : PlicGatewayDut
        O projeto sob teste.
    source : int
        Nível da linha.
    claim : int
        Pulso de claim.
    complete : int
        Pulso de complete.

    Returns
    -------
    int
        A saída pending após a borda de clock.
    """
    dut.i_source.value = source
    dut.i_claim.value = claim
    dut.i_complete.value = complete
    await bus.cycles(dut, 1)
    return int(dut.o_pending.value)


async def start(dut: PlicGatewayDut) -> None:
    """Reinicia o gateway com todas as entradas em zero.

    Parameters
    ----------
    dut : PlicGatewayDut
        O projeto sob teste.
    """
    dut.i_source.value = 0
    dut.i_claim.value = 0
    dut.i_complete.value = 0
    await bus.hold_reset(dut)


@cocotb.test()
async def test_reset(dut: PlicGatewayDut) -> None:
    """Verifica que nada fica pending após o reset."""
    await start(dut)
    check(int(dut.o_pending.value) == 0)


@cocotb.test()
async def test_level_to_pending(dut: PlicGatewayDut) -> None:
    """Verifica que a linha alta vira pending e o pending persiste."""
    await start(dut)
    check(await step(dut, source=1) == 1)
    check(await step(dut, source=0) == 1, "pending kept after the line falls")


@cocotb.test()
async def test_claim_clears_and_masks(dut: PlicGatewayDut) -> None:
    """Verifica que o claim limpa o pending e a linha fica mascarada."""
    await start(dut)
    await step(dut, source=1)
    check(await step(dut, source=1, claim=1) == 0, "claim clears")
    for _ in range(4):
        check(await step(dut, source=1) == 0, "masked in flight")
    check(await step(dut, source=1, complete=1) == 0, "complete cycle")
    check(await step(dut, source=1) == 1, "new request after the complete")


@cocotb.test()
async def test_complete_with_line_low(dut: PlicGatewayDut) -> None:
    """Verifica que, sem a linha, o complete não deixa nada pending."""
    await start(dut)
    await step(dut, source=1)
    await step(dut, source=0, claim=1)
    await step(dut, source=0, complete=1)
    check(await step(dut) == 0)
    check(await step(dut, source=1) == 1, "the gateway accepts again")


@cocotb.test()
async def test_complete_without_claim(dut: PlicGatewayDut) -> None:
    """Verifica que um complete antes do claim mantém o pending."""
    await start(dut)
    await step(dut, source=1)
    check(
        await step(dut, source=0, complete=1) == 1,
        "pending untouched by a complete",
    )
    check(await step(dut, source=1) == 1, "no duplicate")


@cocotb.test()
async def test_complete_alone_is_harmless(dut: PlicGatewayDut) -> None:
    """Verifica que um complete num gateway ocioso não muda nada."""
    await start(dut)
    check(await step(dut, complete=1) == 0)
    check(
        await step(dut, source=1, complete=1) == 1,
        "the line wins over an idle complete",
    )


@cocotb.test()
async def test_random_against_model(dut: PlicGatewayDut) -> None:
    """Verifica que pending aleatório segue a referência."""
    await start(dut)
    rng = seeded(SEED)
    pending = inflight = False
    for _ in range(RANDOM_STEPS):
        source = int(rng.random() < SOURCE_PROB)
        claim = int(rng.random() < CLAIM_PROB)
        complete = int(rng.random() < COMPLETE_PROB)
        old_inflight = inflight
        if claim:
            pending = False
        if complete:
            inflight = False
        if source and not old_inflight:
            pending, inflight = True, True
        seen = await step(dut, source, claim, complete)
        check(seen == int(pending), f"pending {seen} != {int(pending)}")
