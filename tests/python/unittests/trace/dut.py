"""Visões tipadas dos componentes de trace sob teste."""

from typing import Protocol

from cocotb.handle import LogicArrayObject, LogicObject

from tests.python.utils.dut import BusDut, ResettableDut


class StreamPort(Protocol):
    """Campos de um registro trace_stream_t."""

    valid: LogicObject
    last: LogicObject
    bytes: LogicArrayObject
    data: LogicArrayObject


class StreamDut(ResettableDut, Protocol):
    """Um bloco com um fluxo de entrada e um de saída."""

    i_trace: StreamPort
    o_trace_ready: LogicObject
    o_trace: StreamPort
    i_trace_ready: LogicObject


class GateDut(StreamDut, Protocol):
    """Sinais da porta do fluxo."""

    i_open: LogicObject
    o_busy: LogicObject


class SyncDut(StreamDut, Protocol):
    """Sinais da inserção de sincronização."""

    i_interval: LogicArrayObject


class FifoDut(StreamDut, Protocol):
    """Sinais da fila do PIB."""

    o_empty: LogicObject


class SinkDut(BusDut, Protocol):
    """Um destino de trace com registradores e entrada de fluxo."""

    i_trace: StreamPort
    o_trace_ready: LogicObject


class FunnelDut(BusDut, Protocol):
    """Sinais do funil."""

    i_trace_0: StreamPort
    i_trace_1: StreamPort
    o_trace_ready_0: LogicObject
    o_trace_ready_1: LogicObject
    o_trace: StreamPort
    i_trace_ready: LogicObject


class AtbDut(SinkDut, Protocol):
    """Sinais da ponte ATB."""

    o_atvalid: LogicObject
    i_atready: LogicObject
    o_atdata: LogicArrayObject
    o_atbytes: LogicArrayObject
    o_atid: LogicArrayObject
    i_afvalid: LogicObject
    o_afready: LogicObject


class PinsDut(ResettableDut, Protocol):
    """Os pinos do PIB."""

    o_trc_clk: LogicObject
    o_trc_data: LogicArrayObject


class PibDut(SinkDut, PinsDut, Protocol):
    """Sinais do PIB."""


class SerializerDut(PinsDut, Protocol):
    """Sinais do serializador do PIB."""

    i_mode: LogicArrayObject
    i_clk_center: LogicObject
    i_calibrate: LogicObject
    i_divider: LogicArrayObject
    i_trace: StreamPort
    o_trace_ready: LogicObject
    o_busy: LogicObject
