"""Provas de timer_clint.

Cobre alu_ge_unsigned, counter_overflow, clock_prescaler, timer e
clint.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import CLINT_EXP, CLINT_SRCS, TIMER_EXP, TIMER_SRCS

ALU = Prover("alu.v", "alu_ge_unsigned_props.sv")
OVF = Prover("ovf.v", "counter_overflow_props.sv")
PRESC = Prover("presc.v", "clock_prescaler_props.sv")
TIMER = Prover("timer.v", "timer_props.sv")
CLINT = Prover("clint.v", "clint_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("alu_ge_unsigned"),
    Build("alu_ge_unsigned", "alu", ("alu_ge_unsigned",), ("-gdata_width=8",)),
    ALU.prove(
        (
            "o_ge is exactly a >= b, unsigned, for every input (8 "
            "bits, induction)"
        ),
        2,
        "-DWIDTH=8",
        "alu_safety",
    ),
    ALU.cover(
        "cover: greater, equal and less are reachable",
        2,
        "-DWIDTH=8 -DCOVER",
        "alu_cover",
    ),
    Heading("counter_overflow"),
    Build(
        "counter_overflow",
        "ovf",
        ("alu_ge_unsigned", "counter_overflow"),
        ("-gdata_width=8",),
    ),
    OVF.prove(
        (
            "overflow exactly when the counter reached the top (8 "
            "bits, induction)"
        ),
        2,
        "-DWIDTH=8",
        "ovf_safety",
    ),
    OVF.cover(
        (
            "cover: overflow at the top and above it, and no "
            "overflow, are reachable"
        ),
        2,
        "-DWIDTH=8 -DCOVER",
        "ovf_cover",
    ),
    Heading("clock_prescaler"),
    Build(
        "clock_prescaler",
        "presc",
        ("alu_ge_unsigned", "clock_prescaler"),
        ("-gdata_width=3",),
    ),
    PRESC.bmc(
        (
            "a tick exactly every prescaler + 1 cycles, none lost or "
            "doubled (bounded, 40 cycles, 3 bits)"
        ),
        40,
        "-DWIDTH=3",
        "presc_safety",
    ),
    PRESC.cover(
        ("cover: the first tick and a tick at every cycle are reachable"),
        24,
        "-DWIDTH=3 -DCOVER",
        "presc_cover",
    ),
    Heading("timer"),
    Build("timer", "timer", TIMER_SRCS, (), TIMER_EXP),
    TIMER.prove(
        (
            "registers follow the bus writes, counter, overflow "
            "status, IRQ, PWM and readback (induction)"
        ),
        3,
        "",
        "timer_safety",
    ),
    TIMER.cover(
        (
            "cover: an overflow raises the IRQ, the status read "
            "clears it, the counter advances with a tick"
        ),
        20,
        "-DCOVER",
        "timer_cover",
    ),
    Heading("clint"),
    Build("clint", "clint", CLINT_SRCS, ("-gtick_cycles=3",), CLINT_EXP),
    CLINT.prove(
        (
            "MTIP, MSIP and the read of every address follow the "
            "ideal model, with a tick every 3 cycles (induction)"
        ),
        3,
        "-DTICK=3",
        "clint_safety",
    ),
    CLINT.prove(
        (
            "port write sequence: MTIP never rises in the middle "
            "unless the old or the final mtimecmp is reached "
            "(induction)"
        ),
        3,
        "-DTICK=3 -DSEQ",
        "clint_sequence",
    ),
    CLINT.bmc(
        (
            "the same two properties, bounded from reset (bounded, "
            "20 cycles; the only form the abc-bmc3 engine answers)"
        ),
        20,
        "-DTICK=3",
        "clint_bounded",
    ),
    CLINT.bmc(
        (
            "the same port write sequence, bounded from reset "
            "(bounded, 20 cycles)"
        ),
        20,
        "-DTICK=3 -DSEQ",
        "clint_sequence_bounded",
    ),
    CLINT.cover(
        (
            "cover: MTIP rises and falls, MSIP is raised and the "
            "high half advances"
        ),
        20,
        "-DTICK=3 -DCOVER",
        "clint_cover",
    ),
    CLINT.cover(
        ("cover: the port sequence ends with the mtime above the old value"),
        20,
        "-DTICK=3 -DSEQ -DCOVER",
        "clint_seq_cover",
    ),
)
