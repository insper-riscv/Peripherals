"""Provas de adc_adxl.

Cobre o adc_sweep, o adc128s022, o ltc2308 e o adxl345.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import (
    ADXL_GEN_THREE_WIRE_FALSE,
    ADXL_GEN_THREE_WIRE_TRUE,
    LTC_GEN,
)

SWEEP = Prover("sweep.v", "adc_sweep_props.sv")
SWEEP0 = Prover("sweep0.v", "adc_sweep_props.sv")
ADC128 = Prover("adc128.v", "adc_frame_props.sv")
LTC = Prover("ltc.v", "adc_frame_props.sv")
ADXL3 = Prover("adxl3.v", "adxl345_props.sv")
ADXL4 = Prover("adxl4.v", "adxl345_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("adc_sweep"),
    Build(
        "adc_sweep",
        "sweep",
        ("config_pkg", "adc_sweep"),
        ("-gchannel_latency=1", "-greset_divider=3"),
    ),
    SWEEP.bmc(
        (
            "one-frame channel latency: the channel asked is the "
            "frame number, a sweep has 9 frames, results go to frame "
            "- 1, registers, flags and interrupt follow (bounded, 40 "
            "cycles)"
        ),
        40,
        "-DLAT=1",
        "sweep_safety",
    ),
    SWEEP.cover(
        (
            "cover: a continuous sweep, an interrupt, a restart and "
            "a one-shot sweep that stops are reachable"
        ),
        40,
        "-DLAT=1 -DCOVER",
        "sweep_cover",
    ),
    Build(
        "adc_sweep",
        "sweep0",
        ("config_pkg", "adc_sweep"),
        ("-gchannel_latency=0", "-greset_divider=3"),
    ),
    SWEEP0.bmc(
        (
            "no channel latency: the same, with a sweep of 8 frames "
            "and results to the channel asked (bounded, 40 cycles)"
        ),
        40,
        "-DLAT=0",
        "sweep0_safety",
    ),
    Heading("adc128s022"),
    Build(
        "adc128s022",
        "adc128",
        ("config_pkg", "spi_master", "adc_sweep", "adc128s022"),
        ("-gclock_hz=2", "-gsclk_hz=1"),
        ("frame_start", "frame_done", "frame_ch:2"),
    ),
    ADC128.bmc(
        (
            "frame: CS low for the whole frame, SCLK idle high, 16 "
            "falling and 16 rising edges, the channel address in "
            "bits 13:11 of ADC_SADDR, one completion pulse (bounded, "
            "120 cycles)"
        ),
        120,
        "",
        "adc128_frame",
    ),
    ADC128.cover(
        "cover: a complete frame of 16 clocks is reachable",
        120,
        "-DCOVER",
        "adc128_cover",
    ),
    Heading("ltc2308"),
    Build(
        "ltc2308",
        "ltc",
        ("config_pkg", "spi_master", "adc_sweep", "ltc2308"),
        LTC_GEN,
        ("frame_start", "frame_done", "frame_ch:2"),
    ),
    LTC.bmc(
        (
            "frame: CONVST high exactly 3 cycles, 5 cycles of "
            "conversion before SCK, SCK idle low, 12 rising and "
            "falling edges, the configuration of the channel in "
            "ADC_SDI, one completion pulse (bounded, 170 cycles)"
        ),
        170,
        "-DLTC",
        "ltc_frame",
    ),
    LTC.cover(
        "cover: a complete frame of 12 clocks is reachable",
        170,
        "-DLTC -DCOVER",
        "ltc_cover",
    ),
    Heading("adxl345"),
    Build(
        "adxl345",
        "adxl3",
        ("config_pkg", "spi_master", "adxl345"),
        ADXL_GEN_THREE_WIRE_TRUE,
    ),
    ADXL3.bmc(
        (
            "three wires: the five configuration transactions then "
            "the burst read, in order, with the commands, data, byte "
            "counts, driver and chip select gaps of the contract "
            "(bounded, 380 cycles)"
        ),
        380,
        "-DTHREE=1",
        "adxl3_seq",
    ),
    ADXL3.cover(
        ("cover: the BW_RATE and the data format transactions are reachable"),
        170,
        "-DTHREE=1 -DCOVER",
        "adxl3_cover",
    ),
    Build(
        "adxl345",
        "adxl4",
        ("config_pkg", "spi_master", "adxl345"),
        ADXL_GEN_THREE_WIRE_FALSE,
    ),
    ADXL4.bmc(
        (
            "four wires: the same, with the SPI bit of DATA_FORMAT "
            "low (bounded, 380 cycles)"
        ),
        380,
        "-DTHREE=0",
        "adxl4_seq",
    ),
)
