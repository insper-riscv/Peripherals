"""Provas de queues_uart.

Cobre uart_fifo, ir_fifo, ir_regs, flash_controller, jtag_uart e uart.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import (
    UART_EXP,
    UART_FLOW_EXP,
    UART_FLOW_GEN,
    UART_GEN,
    UART_SRCS,
)

FIFO = Prover("fifo.v", "uart_fifo_props.sv")
IRFIFO = Prover("irfifo.v", "ir_fifo_props.sv")
IRREGS = Prover("irregs.v", "ir_regs_props.sv")
FLASHC = Prover("flashc.v", "flash_controller_props.sv")
JTAGU = Prover("jtagu.v", "jtag_uart_props.sv")
UART = Prover("uart.v", "uart_props.sv")
UARTF = Prover("uartf.v", "uart_flow_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("uart_fifo"),
    Build("uart_fifo", "fifo", ("uart_fifo",), ("-gdepth=3",)),
    FIFO.bmc(
        (
            "level, flags and acceptances follow a shifting "
            "reference queue; the oldest word is the first one in "
            "(bounded, 14 cycles, 3 words)"
        ),
        14,
        "",
        "fifo_safety",
    ),
    FIFO.cover(
        (
            "cover: a push and a pop on a full queue, a push refused "
            "when full, and a push with a pop on an empty queue are "
            "reachable"
        ),
        14,
        "-DCOVER",
        "fifo_cover",
    ),
    Heading("ir_fifo"),
    Build("ir_fifo", "irfifo", ("ir_fifo",), ("-gdata_width=8", "-gdepth=3")),
    IRFIFO.bmc(
        (
            "level, flags and refusal follow a shifting reference "
            "queue, a flush empties it; the oldest word is the first "
            "one in (bounded, 14 cycles, 3 words)"
        ),
        14,
        "",
        "irfifo_safety",
    ),
    IRFIFO.cover(
        (
            "cover: a push refused when full (with and without a "
            "pop) and a flush of a queue with two words are reachable"
        ),
        14,
        "-DCOVER",
        "irfifo_cover",
    ),
    Heading("ir_regs"),
    Build(
        "ir_regs",
        "irregs",
        ("config_pkg", "ir_consts", "ir_fifo", "ir_regs"),
        ("-gfifo_depth=3",),
    ),
    IRREGS.bmc(
        (
            "control, status, sticky bits, queue, raw widths and IRQ "
            "follow the ideal model of the registers (bounded, 12 "
            "cycles, 3 frames)"
        ),
        12,
        "",
        "irregs_safety",
    ),
    IRREGS.cover(
        (
            "cover: overflow, each IRQ source, a flush of a queue "
            "with two frames and a read that pops are reachable"
        ),
        12,
        "-DCOVER",
        "irregs_cover",
    ),
    Heading("flash_controller"),
    Build(
        "flash_controller",
        "flashc",
        ("config_pkg", "flash_controller"),
        ("-gpage_bytes=16",),
    ),
    FLASHC.bmc(
        (
            "command pulse, registers, status read and page buffer "
            "follow the reference (bounded, 14 cycles, 4 words)"
        ),
        14,
        "",
        "flashc_safety",
    ),
    FLASHC.cover(
        (
            "cover: a program command, a status with busy and "
            "refused, a write at the last word and a buffer read are "
            "reachable"
        ),
        14,
        "-DCOVER",
        "flashc_cover",
    ),
    Heading("jtag_uart"),
    Build(
        "jtag_uart",
        "jtagu",
        ("synchronizer", "config_pkg", "jtag_uart"),
        ("-glog2_depth=2",),
    ),
    JTAGU.bmc(
        (
            "CONTROL reads back its three bits; the interrupt is "
            "transmit-empty or error, each with its enable (bounded, "
            "14 cycles, 4-byte queues)"
        ),
        14,
        "",
        "jtagu_safety",
    ),
    JTAGU.cover(
        (
            "cover: a transmit-empty and an error interrupt, and a "
            "queue with bytes that holds the line low, are reachable"
        ),
        14,
        "-DCOVER",
        "jtagu_cover",
    ),
    Heading("uart"),
    Build("uart", "uart", UART_SRCS, UART_GEN, UART_EXP),
    UART.prove(
        (
            "queue levels, overrun, dropped, mask, interrupt and "
            "readback follow the contract (induction)"
        ),
        3,
        "-DREGS",
        "uart_regs",
    ),
    UART.prove(
        (
            "from any state: the same, with the PHY, the queues and "
            "the wrapper in any state (induction)"
        ),
        3,
        "-DREGS -DANYSTATE",
        "uart_regs_any",
    ),
    UART.cover(
        (
            "cover: a dropped write, a write that starts a frame and "
            "a full transmit queue are reachable"
        ),
        30,
        "-DREGS -DCOVER",
        "uart_regs_cover",
    ),
    UART.cover(
        (
            "cover: from any state, an overrun and a full receive "
            "queue that is read while a byte arrives are reachable"
        ),
        200,
        "-DREGS -DANYSTATE -DCOVER",
        "uart_regs_any_cover",
    ),
    UART.bmc(
        (
            "transmit frame: start, 8 data bits LSB first, stop, 16 "
            "cycles per bit (bounded, 200 cycles)"
        ),
        200,
        "-DTXF",
        "uart_tx",
    ),
    UART.cover(
        "cover: a frame of 5A is transmitted",
        100,
        "-DTXF -DCOVER",
        "uart_tx_cover",
    ),
    UART.bmc(
        (
            "receive: the byte is sampled mid-bit despite noise at "
            "the edges, once, none lost (bounded, 200 cycles)"
        ),
        200,
        "-DRXF",
        "uart_rx",
    ),
    UART.cover(
        "cover: a frame of A5 is received",
        200,
        "-DRXF -DCOVER",
        "uart_rx_cover",
    ),
    UART.bmc(
        (
            "transmit frame with even parity: start, 8 data bits, "
            "the parity bit that the byte asks for, stop (bounded, "
            "210 cycles)"
        ),
        210,
        "-DTXF -DCFGSET -DPEN=1",
        "uart_tx_even",
    ),
    UART.bmc(
        (
            "transmit frame with odd parity and two stop bits "
            "(bounded, 230 cycles)"
        ),
        230,
        "-DTXF -DCFGSET -DPEN=1 -DPODD=1 -DS2=1",
        "uart_tx_odd2",
    ),
    UART.bmc(
        (
            "transmit frame without parity and two stop bits "
            "(bounded, 220 cycles)"
        ),
        220,
        "-DTXF -DCFGSET -DS2=1",
        "uart_tx_stop2",
    ),
    UART.cover(
        "cover: a frame of 5A with even parity is transmitted",
        175,
        "-DTXF -DCFGSET -DPEN=1 -DCOVER",
        "uart_tx_even_cover",
    ),
    UART.bmc(
        (
            "receive with even parity: the byte arrives once and no "
            "error is flagged (bounded, 240 cycles)"
        ),
        240,
        "-DRXF -DCFGSET -DPEN=1",
        "uart_rx_even",
    ),
    UART.bmc(
        (
            "receive with odd parity and two stop bits: the byte "
            "arrives once and no error is flagged (bounded, 260 "
            "cycles)"
        ),
        260,
        "-DRXF -DCFGSET -DPEN=1 -DPODD=1 -DS2=1",
        "uart_rx_odd2",
    ),
    UART.bmc(
        (
            "receive with a wrong parity bit: the byte arrives and "
            "exactly one parity error is flagged, sticky (bounded, "
            "240 cycles)"
        ),
        240,
        "-DRXF -DCFGSET -DPEN=1 -DBADPAR=1",
        "uart_rx_badpar",
    ),
    UART.bmc(
        (
            "receive with the first stop bit low: the byte arrives "
            "and exactly one frame error is flagged, sticky "
            "(bounded, 240 cycles)"
        ),
        240,
        "-DRXF -DBADSTOP=1",
        "uart_rx_badstop",
    ),
    UART.cover(
        ("cover: a frame with a wrong parity bit is received and flagged"),
        240,
        "-DRXF -DCFGSET -DPEN=1 -DBADPAR=1 -DCOVER",
        "uart_rx_badpar_cover",
    ),
    UART.cover(
        "cover: a frame with the first stop bit low is received",
        240,
        "-DRXF -DBADSTOP=1 -DCOVER",
        "uart_rx_badstop_cover",
    ),
    Heading("uart flow control"),
    Build("uart", "uartf", UART_SRCS, UART_FLOW_GEN, UART_FLOW_EXP),
    UARTF.bmc(
        (
            "flow control: no byte reaches the PHY with the flow on "
            "and CTS inactive; RTS is the registered 'flow on and "
            "receive level at or above the threshold'; flow off "
            "ignores CTS and keeps RTS active; the registers read "
            "back (bounded, 14 cycles)"
        ),
        14,
        "",
        "uart_flow",
    ),
    UARTF.cover(
        (
            "cover: a blocked transmit queue, a byte sent with the "
            "flow on, RTS inactive with the flow on and RTS inactive "
            "by a zero threshold are reachable"
        ),
        40,
        "-DCOVER",
        "uart_flow_cover",
    ),
)
