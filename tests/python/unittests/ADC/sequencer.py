"""Testa o sequenciador do ADC do MAX 10, conduzido como o núcleo faria.

O teste simula à mão o ready e a resposta.
"""

import cocotb
from cocotb.triggers import RisingEdge, Timer

from tests.python.utils import bus
from tests.python.utils.check import check
from tests.python.utils.dut import Max10AdcSequencerDut

MASK = (1 << 2) | (1 << 7) | (1 << 17)
SINGLE = 5
SINGLE_DATA = 0xABC
SECOND = 6
SETTLE_NS = 1


async def _start(dut: Max10AdcSequencerDut) -> None:
    """Inicia o clock, reinicia o projeto e silencia o núcleo.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.
    """
    dut.i_start.value = 0
    dut.i_mask.value = 0
    dut.i_cmd_ready.value = 0
    dut.i_rsp_valid.value = 0
    dut.i_rsp_channel.value = 0
    dut.i_rsp_data.value = 0
    await bus.hold_reset(dut)
    await RisingEdge(dut.i_clk)
    await Timer(SETTLE_NS, unit="ns")


async def _tick(dut: Max10AdcSequencerDut) -> None:
    """Espera uma borda de clock e deixa os sinais estabilizarem.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.
    """
    await RisingEdge(dut.i_clk)
    await Timer(SETTLE_NS, unit="ns")


async def _begin(dut: Max10AdcSequencerDut, mask: int) -> None:
    """Dá um pulso no pedido de início com uma máscara.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.
    mask : int
        Canais da varredura.
    """
    dut.i_mask.value = mask
    dut.i_start.value = 1
    await _tick(dut)
    dut.i_start.value = 0


async def _wait_command(dut: Max10AdcSequencerDut) -> int:
    """Espera o comando ficar válido e devolve o seu canal.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.

    Returns
    -------
    int
        O canal do comando.

    Raises
    ------
    TimeoutError
        Se nenhum comando aparecer.
    """
    for _ in range(8):
        if int(dut.o_cmd_valid.value):
            return int(dut.o_cmd_channel.value)
        await _tick(dut)
    raise TimeoutError("no command")


async def _wait_idle(dut: Max10AdcSequencerDut) -> None:
    """Espera até o sequenciador ficar livre.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.

    Raises
    ------
    TimeoutError
        Se o sequenciador continuar ocupado.
    """
    for _ in range(6):
        if not int(dut.o_busy.value):
            return
        await _tick(dut)
    raise TimeoutError("the sequencer stayed busy")


async def _complete(
    dut: Max10AdcSequencerDut, channel: int, data: int, together: bool
) -> None:
    """Dá o ready e a resposta de um comando.

    Parameters
    ----------
    dut : Max10AdcSequencerDut
        O projeto sob teste.
    channel : int
        Canal que a resposta carrega.
    data : int
        Amostra da resposta.
    together : bool
        A resposta vem junto com o ready; senão, um ciclo depois.
    """
    dut.i_cmd_ready.value = 1
    dut.i_rsp_channel.value = channel
    dut.i_rsp_data.value = data
    dut.i_rsp_valid.value = 1 if together else 0
    await _tick(dut)
    dut.i_cmd_ready.value = 0
    if not together:
        dut.i_rsp_valid.value = 1
        await _tick(dut)
    dut.i_rsp_valid.value = 0


@cocotb.test()
async def test_idle_after_reset(dut: Max10AdcSequencerDut) -> None:
    """Verifica que após o reset nada está ocupado, válido ou pronto."""
    await _start(dut)
    check(not int(dut.o_busy.value) and not int(dut.o_cmd_valid.value))
    check(not int(dut.o_done.value) and not int(dut.o_sample_valid.value))


@cocotb.test()
async def test_channels_in_order_with_packet_marks(
    dut: Max10AdcSequencerDut,
) -> None:
    """Verifica os canais do menor ao maior, com as marcas sop e eop."""
    await _start(dut)
    await _begin(dut, MASK)
    seen: list[tuple[int, int, int]] = []
    for channel in (2, 7, 17):
        got = await _wait_command(dut)
        check(got == channel, f"wanted {channel}, got {got}")
        seen.append((got, int(dut.o_cmd_sop.value), int(dut.o_cmd_eop.value)))
        await _complete(dut, channel, 0x100 + channel, together=True)
    check(seen == [(2, 1, 0), (7, 0, 0), (17, 0, 1)], f"{seen}")
    await _wait_idle(dut)


@cocotb.test()
async def test_sample_pulse_carries_the_response(
    dut: Max10AdcSequencerDut,
) -> None:
    """Verifica que a saída de amostra é um pulso com canal e dado."""
    await _start(dut)
    await _begin(dut, 1 << SINGLE)
    await _wait_command(dut)
    dut.i_cmd_ready.value = 1
    dut.i_rsp_channel.value = SINGLE
    dut.i_rsp_data.value = SINGLE_DATA
    dut.i_rsp_valid.value = 1
    await Timer(SETTLE_NS, unit="ns")
    check(int(dut.o_sample_valid.value) == 1)
    check(int(dut.o_sample_channel.value) == SINGLE)
    check(int(dut.o_sample_data.value) == SINGLE_DATA)
    await _tick(dut)
    dut.i_cmd_ready.value = 0
    dut.i_rsp_valid.value = 0
    await Timer(SETTLE_NS, unit="ns")
    check(int(dut.o_sample_valid.value) == 0, "one cycle only")


@cocotb.test()
async def test_response_after_ready(dut: Max10AdcSequencerDut) -> None:
    """Verifica a resposta um ciclo após o ready."""
    await _start(dut)
    await _begin(dut, 1 << 4)
    await _wait_command(dut)
    await _complete(dut, 4, 0x321, together=False)
    await _wait_idle(dut)


@cocotb.test()
async def test_wrong_channel_response_is_ignored(
    dut: Max10AdcSequencerDut,
) -> None:
    """Verifica que a resposta de outro canal não encerra o comando."""
    await _start(dut)
    await _begin(dut, 1 << 4)
    await _wait_command(dut)
    await _complete(dut, 9, 0x111, together=True)
    check(int(dut.o_busy.value) == 1, "still waiting")
    dut.i_rsp_channel.value = 4
    dut.i_rsp_valid.value = 1
    await _tick(dut)
    dut.i_rsp_valid.value = 0
    await _wait_idle(dut)


@cocotb.test()
async def test_response_before_ready_is_ignored(
    dut: Max10AdcSequencerDut,
) -> None:
    """Verifica que resposta sem comando aceito não é amostra."""
    await _start(dut)
    await _begin(dut, 1 << 4)
    await _wait_command(dut)
    dut.i_rsp_channel.value = 4
    dut.i_rsp_valid.value = 1
    await Timer(SETTLE_NS, unit="ns")
    check(int(dut.o_sample_valid.value) == 0)
    await _tick(dut)
    dut.i_rsp_valid.value = 0
    check(int(dut.o_cmd_valid.value) == 1, "the command is held")


@cocotb.test()
async def test_start_while_busy_and_mask_latched(
    dut: Max10AdcSequencerDut,
) -> None:
    """Verifica o início ignorado em varredura e a máscara única."""
    await _start(dut)
    await _begin(dut, (1 << 1) | (1 << 6))
    await _wait_command(dut)
    await _begin(dut, 1 << 9)
    check(int(dut.o_cmd_channel.value) == 1)
    await _complete(dut, 1, 1, together=True)
    got = await _wait_command(dut)
    check(got == SECOND, "the second scan did not replace the mask")
    await _complete(dut, SECOND, 2, together=True)
    await _wait_idle(dut)


@cocotb.test()
async def test_empty_mask(dut: Max10AdcSequencerDut) -> None:
    """Verifica que máscara vazia dá um pulso done sem comando."""
    await _start(dut)
    await _begin(dut, 0)
    done = 0
    for _ in range(4):
        check(not int(dut.o_cmd_valid.value))
        done += int(dut.o_done.value)
        await _tick(dut)
    check(done == 1, "one done pulse")
    check(int(dut.o_busy.value) == 0)
