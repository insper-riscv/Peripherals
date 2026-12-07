"""Provas de gpio_display.

Cobre gpio_cell, gpio e seg_display.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import (
    DISPLAY_GEN_A,
    DISPLAY_GEN_B,
    DISPLAY_GEN_C,
    DISPLAY_GEN_D,
    DISPLAY_SRCS,
    GPIO_A,
    GPIO_B,
    GPIO_BLOCK_SRCS,
)

CELL = Prover("cell.v", "gpio_cell_props.sv")
CELL_LOW = Prover("cell_low.v", "gpio_cell_props.sv")
CELL_IN = Prover("cell_in.v", "gpio_cell_props.sv")
CELL_OUT = Prover("cell_out.v", "gpio_cell_props.sv")
GPIO_A_2 = Prover("gpio_a.v", "gpio_props.sv")
GPIO_B_2 = Prover("gpio_b.v", "gpio_props.sv")
DISP_A = Prover("disp_a.v", "seg_display_props.sv")
DISP_B = Prover("disp_b.v", "seg_display_props.sv")
DISP_C = Prover("disp_c.v", "seg_display_props.sv")
DISP_D = Prover("disp_d.v", "seg_display_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("gpio_cell"),
    Build("gpio_cell", "cell", ("gpio_cell",), ()),
    CELL.bmc(
        (
            "direction, output and masks change only by writes; pin "
            "read is the synchronized pin; status (bounded, 16 "
            "cycles)"
        ),
        16,
        "",
        "cell_safety",
    ),
    CELL.cover(
        (
            "cover: a rise and a fall interrupt and a stable output "
            "are reachable"
        ),
        14,
        "-DCOVER",
        "cell_cover",
    ),
    Build("gpio_cell", "cell_low", ("gpio_cell",), ("-gactive_low=true",)),
    CELL_LOW.bmc(
        (
            "active low: the pin read is the inverted pin and the "
            "cell drives the inverted output (bounded, 16 cycles)"
        ),
        16,
        "-DACTIVE_LOW",
        "cell_low_safety",
    ),
    CELL_LOW.cover(
        (
            "active low cover: a rise and a fall interrupt and a "
            "stable output are reachable"
        ),
        14,
        "-DACTIVE_LOW -DCOVER",
        "cell_low_cover",
    ),
    Build("gpio_cell", "cell_in", ("gpio_cell",), ("-gdir_mode=1",)),
    CELL_IN.bmc(
        (
            "fixed input: DIR reads zero whatever is written, the "
            "pin is never driven (bounded, 16 cycles)"
        ),
        16,
        "-DFIXED_IN",
        "cell_in_safety",
    ),
    CELL_IN.cover(
        (
            "fixed input cover: a rise and a fall interrupt on the "
            "input are reachable"
        ),
        14,
        "-DFIXED_IN -DCOVER",
        "cell_in_cover",
    ),
    Build("gpio_cell", "cell_out", ("gpio_cell",), ("-gdir_mode=2",)),
    CELL_OUT.bmc(
        (
            "fixed output: DIR reads one whatever is written, the "
            "pin is always driven (bounded, 16 cycles)"
        ),
        16,
        "-DFIXED_OUT",
        "cell_out_safety",
    ),
    CELL_OUT.cover(
        (
            "fixed output cover: a rise and a fall interrupt and a "
            "stable output are reachable"
        ),
        14,
        "-DFIXED_OUT -DCOVER",
        "cell_out_cover",
    ),
    Heading("gpio"),
    Build("gpio", "gpio_a", GPIO_BLOCK_SRCS, GPIO_A, (), True),
    GPIO_A_2.bmc(
        (
            "partition A: DIR and OUT read as the model per group, "
            "the other words and groups read zero, each pin is "
            "driven as its group bit says, off pins hold (bounded, 8 "
            "cycles)"
        ),
        8,
        "-DPART_A",
        "gpio_a_safety",
    ),
    GPIO_A_2.cover(
        (
            "cover: partition A drives a pin of each group, a held "
            "pin and a fixed output"
        ),
        8,
        "-DPART_A -DCOVER",
        "gpio_a_cover",
    ),
    Build("gpio", "gpio_b", GPIO_BLOCK_SRCS, GPIO_B, (), True),
    GPIO_B_2.bmc(
        (
            "partition B: the same, with a group that lists its pins "
            "in reverse order (bounded, 8 cycles)"
        ),
        8,
        "-DPART_B",
        "gpio_b_safety",
    ),
    GPIO_B_2.cover(
        "cover: partition B drives every pin of the first group",
        8,
        "-DPART_B -DCOVER",
        "gpio_b_cover",
    ),
    Heading("seg_display"),
    Build("seg_display", "disp_a", DISPLAY_SRCS, DISPLAY_GEN_A),
    DISP_A.bmc(
        (
            "partition A: the digit k of a group is the nibble k of "
            "its word 0, other words and groups read zero, the "
            "digits that are off stay blank (bounded, 8 cycles)"
        ),
        8,
        "-DPART_A",
        "disp_a_safety",
    ),
    DISP_A.cover(
        ("cover: partition A writes the two groups and reads a group back"),
        8,
        "-DPART_A -DCOVER",
        "disp_a_cover",
    ),
    Build("seg_display", "disp_b", DISPLAY_SRCS, DISPLAY_GEN_B),
    DISP_B.bmc(
        (
            "partition B: a single digit in a group, the other five "
            "digits blank (bounded, 8 cycles)"
        ),
        8,
        "-DPART_B",
        "disp_b_safety",
    ),
    DISP_B.cover(
        "cover: partition B writes the digit and reads it back",
        8,
        "-DPART_B -DCOVER",
        "disp_b_cover",
    ),
    Build("seg_display", "disp_c", DISPLAY_SRCS, DISPLAY_GEN_C),
    DISP_C.bmc(
        (
            "partition C (has_dp): the point of the digit k of a "
            "group is the bit k of its word 1, o_hex has the point "
            "at bit 7 of each digit, blank digits keep it off "
            "(bounded, 8 cycles)"
        ),
        8,
        "-DPART_A -DDP",
        "disp_c_safety",
    ),
    DISP_C.cover(
        (
            "cover: partition C writes a point in each group and "
            "reads the point word back"
        ),
        8,
        "-DPART_A -DDP -DCOVER",
        "disp_c_cover",
    ),
    Build("seg_display", "disp_d", DISPLAY_SRCS, DISPLAY_GEN_D),
    DISP_D.bmc(
        (
            "partition D (has_dp): a single digit in a group, the "
            "other five digits and their points blank (bounded, 8 "
            "cycles)"
        ),
        8,
        "-DPART_B -DDP",
        "disp_d_safety",
    ),
    DISP_D.cover(
        "cover: partition D writes the point and reads it back",
        8,
        "-DPART_B -DDP -DCOVER",
        "disp_d_cover",
    ),
)
