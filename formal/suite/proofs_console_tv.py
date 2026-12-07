"""Provas de console_tv.

Cobre console, tv_regs e tv_capture.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import (
    CONSOLE_GEN_INV,
    CONSOLE_GEN_PINS,
    CONSOLE_SRCS,
    TV_CAPTURE_GEN,
)

CONSOLE_PINS = Prover("console_pins.v", "console_props.sv")
CONSOLE_INV = Prover("console_inv.v", "console_props.sv")
CONSOLE_JTAG = Prover("console_jtag.v", "console_props.sv")
TVREGS = Prover("tvregs.v", "tv_regs_props.sv")
TVCAP = Prover("tvcap.v", "tv_capture_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("console"),
    Build("console_equiv", "console_pins", CONSOLE_SRCS, CONSOLE_GEN_PINS),
    CONSOLE_PINS.bmc(
        (
            "backend pinos: data read, interrupt, line and JTAG "
            "output equal those of the uart on the same inputs "
            "(bounded, 200 cycles)"
        ),
        200,
        "",
        "console_pins",
    ),
    CONSOLE_PINS.cover(
        ("cover: the pinos console returns data and raises the interrupt"),
        30,
        "-DCOVER",
        "console_pins_cover",
    ),
    Build("console_equiv", "console_inv", CONSOLE_SRCS, CONSOLE_GEN_INV),
    CONSOLE_INV.bmc(
        (
            "backend pinos with TX and RX inverted: equal to the "
            "uart with an explicit inversion on each pin (bounded, "
            "200 cycles)"
        ),
        200,
        "",
        "console_inv",
    ),
    Build(
        "console_equiv",
        "console_jtag",
        CONSOLE_SRCS,
        ("-gbackend=jtag", "-glog2_depth=2"),
    ),
    CONSOLE_JTAG.bmc(
        (
            "backend jtag: data read, interrupt, line and JTAG "
            "output equal those of the jtag_uart on the same inputs "
            "(bounded, 30 cycles)"
        ),
        30,
        "",
        "console_jtag",
    ),
    CONSOLE_JTAG.cover(
        ("cover: the jtag console returns data and raises the interrupt"),
        30,
        "-DCOVER",
        "console_jtag_cover",
    ),
    Heading("tv_regs"),
    Build(
        "tv_regs",
        "tvregs",
        ("config_pkg", "tv_consts", "tv_regs"),
        ("-gfb_width=3", "-gfb_height=2"),
    ),
    TVREGS.bmc(
        (
            "registers, interrupt, start toggle, configuration lock, "
            "flags, counter and read pointer follow the reference "
            "for any accesses and any toggles of the other domain "
            "(bounded, 20 cycles, 3 words)"
        ),
        20,
        "",
        "tvregs_safety",
    ),
    TVREGS.cover(
        (
            "cover: a complete frame ends the capture, an aborted "
            "capture ends it, two frames with the interrupt, and a "
            "start with the frame ready are reachable"
        ),
        20,
        "-DCOVER",
        "tvregs_cover",
    ),
    Heading("tv_capture"),
    Build("tv_capture", "tvcap", ("tv_consts", "tv_capture"), TV_CAPTURE_GEN),
    TVCAP.bmc(
        (
            "capture of one frame, both fields: one end pulse, "
            "complete only after the first and then the second "
            "field, pixels in the memory range (bounded, 28 cycles)"
        ),
        28,
        "-DFSEL=0",
        "tvcap_both",
    ),
    TVCAP.bmc(
        ("capture of one frame, first field only (bounded, 28 cycles)"),
        28,
        "-DFSEL=1",
        "tvcap_first",
    ),
    TVCAP.bmc(
        ("capture of one frame, second field only (bounded, 28 cycles)"),
        28,
        "-DFSEL=2",
        "tvcap_second",
    ),
    TVCAP.cover(
        (
            "cover: a frame of both fields completes with a pixel "
            "accepted, and a capture is aborted"
        ),
        28,
        "-DFSEL=0 -DCOVER",
        "tvcap_cover",
    ),
)
