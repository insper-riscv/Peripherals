"""Visões tipadas do bloco de depuração sob teste."""

from typing import Any, Protocol

from cocotb.handle import ArrayObject, LogicArrayObject, LogicObject

from tests.python.utils.dut import ResettableDut


class DebugHartDut(ResettableDut, Protocol):
    """Sinais do Debug Module do lado do hart."""

    o_haltreq: LogicObject
    o_resumereq: LogicObject
    o_resethaltreq: LogicObject
    o_ackhavereset: LogicObject
    i_halted: LogicObject
    i_running: LogicObject
    i_resumeack: LogicObject
    i_havereset: LogicObject
    o_instr_valid: LogicObject
    o_instr: LogicArrayObject
    i_instr_ready: LogicObject
    i_instr_done: LogicObject
    i_instr_err: LogicObject
    o_data: LogicArrayObject
    i_data: LogicArrayObject
    i_data_we: LogicObject
    o_ndmreset: LogicObject


class DebugModuleDut(DebugHartDut, Protocol):
    """Sinais do Debug Module do lado da DMI."""

    i_dmi_valid: LogicObject
    i_dmi_write: LogicObject
    i_dmi_addr: LogicArrayObject
    i_dmi_wdata: LogicArrayObject
    o_dmi_rdata: LogicArrayObject


class JtagPinsDut(Protocol):
    """Os pinos JTAG de um projeto."""

    i_tck: LogicObject
    i_tms: LogicObject
    i_tdi: LogicObject
    i_trst_n: LogicObject
    o_tdo: LogicObject


class JtagTapDut(JtagPinsDut, Protocol):
    """Sinais do TAP."""

    i_dr_tdo: LogicObject
    o_ir: LogicArrayObject
    o_capture: LogicObject
    o_shift: LogicObject
    o_update: LogicObject


class JtagDebugDut(JtagPinsDut, DebugHartDut, Protocol):
    """Sinais do bloco de depuração por pinos JTAG."""


class ScanDut(Protocol):
    """Sinais de varredura dos registradores do DTM."""

    i_tck: LogicObject
    i_trst_n: LogicObject
    i_ir: LogicArrayObject
    i_capture: LogicObject
    i_shift: LogicObject
    i_update: LogicObject
    i_tdi: LogicObject
    o_tdo: LogicObject


class DtmRegistersDut(ScanDut, Protocol):
    """Sinais dos registradores do DTM do lado da DMI."""

    i_busy: LogicObject
    i_rdata: LogicArrayObject
    o_req: LogicObject
    o_req_write: LogicObject
    o_req_addr: LogicArrayObject
    o_req_wdata: LogicArrayObject


class DebugScanDut(ScanDut, DebugHartDut, Protocol):
    """Sinais do DTM com o Debug Module, sem o TAP."""


class DmiCdcDut(ResettableDut, Protocol):
    """Sinais da travessia de clock da DMI."""

    i_tck: LogicObject
    i_trst_n: LogicObject
    i_req: LogicObject
    i_req_write: LogicObject
    i_req_addr: LogicArrayObject
    i_req_wdata: LogicArrayObject
    o_busy: LogicObject
    o_rdata: LogicArrayObject
    o_dmi_valid: LogicObject
    o_dmi_write: LogicObject
    o_dmi_addr: LogicArrayObject
    o_dmi_wdata: LogicArrayObject
    i_dmi_rdata: LogicArrayObject


class DmAbstractDut(ResettableDut, Protocol):
    """Sinais do sequenciador dos comandos abstratos."""

    i_start: LogicObject
    i_transfer: LogicObject
    i_write: LogicObject
    i_regno: LogicArrayObject
    i_postexec: LogicObject
    i_progbuf: ArrayObject[Any, LogicArrayObject]
    o_busy: LogicObject
    o_error: LogicObject
    i_instr_ready: LogicObject
    i_instr_done: LogicObject
    i_instr_err: LogicObject
    o_instr_valid: LogicObject
    o_instr: LogicArrayObject
