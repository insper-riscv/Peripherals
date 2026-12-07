"""Auxiliares dos testes do ADC do MAX 10.

Reúne as entradas analógicas, o registro de comandos e as sequências de
software que o exemplo em C do documento executa.
"""

from dataclasses import dataclass, field

import cocotb
from cocotb.triggers import FallingEdge

from tests.python.unittests.ADC.registers import (
    BUSY,
    CHANNEL_BASE,
    CTRL,
    DONE,
    ENABLE,
    MASK,
    START,
    STATUS,
)
from tests.python.utils import bus
from tests.python.utils.dut import Max10AdcDut

SAMPLE_BITS = 12
POLL_LIMIT = 4000


@dataclass(frozen=True)
class Command:
    """Representa um comando que o periférico deu ao núcleo.

    Attributes
    ----------
    cycle : int
        Ciclo de clock do handshake, contado do início do registro.
    channel : int
        Número do canal do comando.
    sop : bool
        O comando abriu a varredura.
    eop : bool
        O comando fechou a varredura.
    """

    cycle: int
    channel: int
    sop: bool
    eop: bool


@dataclass
class CommandLog:
    """Guarda os comandos que o núcleo aceitou, em ordem.

    Attributes
    ----------
    commands : list[Command]
        Comandos aceitos.
    """

    commands: list[Command] = field(default_factory=list[Command])

    def channels(self) -> list[int]:
        """Devolve os canais dos comandos aceitos.

        Returns
        -------
        list[int]
            Números dos canais na ordem de aceitação.
        """
        return [command.channel for command in self.commands]


def pack(values: dict[int, int]) -> int:
    """Empacota os valores dos canais no vetor de entrada analógica.

    Parameters
    ----------
    values : dict[int, int]
        Valor de cada canal pelo número; os ausentes valem zero.

    Returns
    -------
    int
        O vetor, 12 bits por canal, com o canal 0 na posição mais baixa.
    """
    word = 0
    for channel, value in values.items():
        word |= (value & ((1 << SAMPLE_BITS) - 1)) << (channel * SAMPLE_BITS)
    return word


async def _watch(dut: Max10AdcDut, log: CommandLog) -> None:
    """Registra cada handshake da interface de comandos.

    Parameters
    ----------
    dut : Max10AdcDut
        O projeto sob teste.
    log : CommandLog
        Onde os comandos são guardados.
    """
    cycle = 0
    while True:
        await FallingEdge(dut.i_clk)
        cycle += 1
        if int(dut.o_cmd_valid.value) and int(dut.o_cmd_ready.value):
            log.commands.append(
                Command(
                    cycle,
                    int(dut.o_cmd_channel.value),
                    bool(int(dut.o_cmd_sop.value)),
                    bool(int(dut.o_cmd_eop.value)),
                )
            )


async def start(
    dut: Max10AdcDut, analog: dict[int, int] | None = None
) -> CommandLog:
    """Define as entradas analógicas, reinicia o projeto e registra.

    Parameters
    ----------
    dut : Max10AdcDut
        O projeto sob teste.
    analog : dict[int, int] | None
        Valor de cada canal pelo número.

    Returns
    -------
    CommandLog
        O registro que o monitor preenche daqui em diante.
    """
    dut.i_analog.value = pack(analog or {})
    await bus.reset(dut)
    log = CommandLog()
    cocotb.start_soon(_watch(dut, log))
    return log


async def wait_done(dut: Max10AdcDut) -> int:
    """Consulta o status até a varredura terminar.

    Parameters
    ----------
    dut : Max10AdcDut
        O projeto sob teste.

    Returns
    -------
    int
        A palavra de status lida quando o bit busy estava limpo.

    Raises
    ------
    TimeoutError
        Se a varredura não terminar a tempo.
    """
    for _ in range(POLL_LIMIT):
        status = await bus.read(dut, STATUS)
        if not status & BUSY:
            return status
    raise TimeoutError("the ADC scan did not end")


async def scan(dut: Max10AdcDut, mask: int) -> int:
    """Executa uma varredura: define a máscara, inicia e espera o fim.

    Parameters
    ----------
    dut : Max10AdcDut
        O projeto sob teste.
    mask : int
        Canais da varredura.

    Returns
    -------
    int
        A palavra de status ao fim da varredura.
    """
    await bus.write(dut, MASK, mask)
    await bus.write(dut, CTRL, ENABLE)
    await bus.write(dut, CTRL, ENABLE | START)
    status = await wait_done(dut)
    check_done = status & DONE
    if not check_done:
        raise AssertionError("the scan ended without the done flag")
    return status


async def read_channel(dut: Max10AdcDut, channel: int) -> int:
    """Lê o registrador de resultado de um canal.

    Parameters
    ----------
    dut : Max10AdcDut
        O projeto sob teste.
    channel : int
        Número do canal.

    Returns
    -------
    int
        O registrador: amostra e flags de valid e overrun.
    """
    return await bus.read(dut, CHANNEL_BASE + channel)
