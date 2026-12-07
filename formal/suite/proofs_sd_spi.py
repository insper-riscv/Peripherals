"""Provas de sd_spi.

Cobre sd_spi, sd_crc7, sd_crc16, sd_cmd e spi_master.
"""

from flow.model import Build, Heading, Prover, Step
from suite.sets import SD_EXP, SD_SPI_GEN, SD_SRCS

SDSPI = Prover("sdspi.v", "sd_spi_props.sv")
SDCRC7 = Prover("sdcrc7.v", "sd_crc_props.sv")
SDCRC16 = Prover("sdcrc16.v", "sd_crc_props.sv")
SDCMD = Prover("sdcmd.v", "sd_cmd_props.sv")
SPIM = Prover("spim.v", "spi_master_props.sv")

STEPS: tuple[Step, ...] = (
    Heading("sd_spi"),
    Build("sd_spi", "sdspi", SD_SRCS, SD_SPI_GEN, SD_EXP),
    SDSPI.bmc(
        (
            "CONTROL, DIVIDER, chip select, interrupt, sticky flags, "
            "STATUS and reset follow the contract (bounded, 24 "
            "cycles, 3-byte queues)"
        ),
        24,
        "",
        "sdspi_regs",
    ),
    SDSPI.bmc(
        (
            "a byte has exactly 8 rising edges of SCLK, SCLK moves "
            "only while busy and MOSI idles high (bounded, 40 cycles)"
        ),
        40,
        "-DBYTE",
        "sdspi_byte",
    ),
    SDSPI.cover(
        (
            "cover: the done interrupt, the receive interrupt and a "
            "dropped write are reachable"
        ),
        40,
        "-DCOVER",
        "sdspi_cover",
    ),
    SDSPI.cover(
        "cover: a complete byte of 8 rising edges is reachable",
        40,
        "-DBYTE -DCOVER",
        "sdspi_byte_cover",
    ),
    Heading("sd_native"),
    Build("sd_crc7", "sdcrc7", ("sd_crc7",), ()),
    SDCRC7.bmc(
        (
            "CRC7 register is the remainder of the long division of "
            "the message by x^7 + x^3 + 1 (bounded, 52 cycles, "
            "48-bit messages)"
        ),
        52,
        "",
        "sdcrc7_ref",
    ),
    SDCRC7.bmc(
        (
            "CRC7: a message followed by its own CRC7 leaves the "
            "register at zero (bounded, 56 cycles)"
        ),
        56,
        "-DRESIDUE",
        "sdcrc7_residue",
    ),
    SDCRC7.bmc(
        "CRC7 of the 40 bits of CMD0 is 0x4A (bounded, 44 cycles)",
        44,
        "-DVEC",
        "sdcrc7_vec",
    ),
    SDCRC7.cover(
        (
            "cover: a message of 5 bits with a zero and a non-zero "
            "CRC7 is reachable"
        ),
        12,
        "-DCOVER",
        "sdcrc7_cover",
    ),
    SDCRC7.cover(
        "cover: the CRC7 residue check is reachable",
        24,
        "-DRESIDUE -DCOVER",
        "sdcrc7_residue_cover",
    ),
    Build("sd_crc16", "sdcrc16", ("sd_crc16",), ()),
    SDCRC16.bmc(
        (
            "CRC16 register is the remainder of the long division of "
            "the message by x^16 + x^12 + x^5 + 1 (bounded, 52 "
            "cycles, 48-bit messages)"
        ),
        52,
        "-DCRC16",
        "sdcrc16_ref",
    ),
    SDCRC16.bmc(
        (
            "CRC16: a message followed by its own CRC16 leaves the "
            "register at zero (bounded, 70 cycles)"
        ),
        70,
        "-DCRC16 -DRESIDUE",
        "sdcrc16_residue",
    ),
    SDCRC16.bmc(
        ("CRC16 of the 72 bits of 123456789 is 0x31C3 (bounded, 76 cycles)"),
        76,
        "-DCRC16 -DVEC",
        "sdcrc16_vec",
    ),
    SDCRC16.cover(
        (
            "cover: a message of 5 bits with a zero and a non-zero "
            "CRC16 is reachable"
        ),
        12,
        "-DCRC16 -DCOVER",
        "sdcrc16_cover",
    ),
    SDCRC16.cover(
        "cover: the CRC16 residue check is reachable",
        40,
        "-DCRC16 -DRESIDUE -DCOVER",
        "sdcrc16_residue_cover",
    ),
    Build(
        "sd_cmd",
        "sdcmd",
        ("sd_native_pkg", "sd_crc7", "sd_cmd"),
        ("-gncr_clocks=4", "-ggap_clocks=2"),
    ),
    SDCMD.bmc(
        (
            "with a free start and any strobe spacing, outputs move "
            "on falling edges only, the header bits are those of the "
            "accepted command and errors clear on start (bounded, 56 "
            "cycles)"
        ),
        56,
        "",
        "sdcmd_frame_free",
    ),
    SDCMD.bmc(
        (
            "command frame is exactly 48 bits (start, transmission, "
            "index, argument, CRC7, end) at one strobe per cycle "
            "(bounded, 106 cycles)"
        ),
        106,
        "-DFAST",
        "sdcmd_frame",
    ),
    SDCMD.bmc(
        (
            "without a response the timeout error comes after "
            "exactly ncr_clocks + gap_clocks rises, with no other "
            "error (bounded, 124 cycles)"
        ),
        124,
        "-DTIMEOUT",
        "sdcmd_timeout",
    ),
    SDCMD.bmc(
        (
            "a valid short response (R1, R6, R7) is accepted with "
            "its index and argument and no error (bounded, 208 "
            "cycles)"
        ),
        208,
        "-DFAST -DRESP",
        "sdcmd_resp_short",
    ),
    SDCMD.bmc(
        (
            "a short response without CRC7 and index checks (R3) is "
            "accepted whatever its CRC7 and index (bounded, 208 "
            "cycles)"
        ),
        208,
        "-DFAST -DRESP -DNOCRC -DRSP=2",
        "sdcmd_resp_nocrc",
    ),
    SDCMD.bmc(
        (
            "a wrong CRC7 in a short response is reported as a CRC "
            "error and never as a valid response (bounded, 208 "
            "cycles)"
        ),
        208,
        "-DFAST -DRESP -DBADCRC",
        "sdcmd_resp_badcrc",
    ),
    SDCMD.bmc(
        (
            "a wrong index in a short response is reported as an "
            "index error and never as a valid response (bounded, 208 "
            "cycles)"
        ),
        208,
        "-DFAST -DRESP -DBADIDX",
        "sdcmd_resp_badidx",
    ),
    SDCMD.bmc(
        (
            "a short response whose end bit is low is reported as a "
            "frame error and never as a valid response (bounded, 208 "
            "cycles)"
        ),
        208,
        "-DFAST -DRESP -DBADEND",
        "sdcmd_resp_badend",
    ),
    SDCMD.bmc(
        (
            "after a response the command waits for DAT0 high or the "
            "timeout before it ends (bounded, 216 cycles)"
        ),
        216,
        "-DFAST -DRESP -DBUSY",
        "sdcmd_resp_busy",
    ),
    SDCMD.bmc(
        (
            "abort returns the command to idle on the next cycle, "
            "with no end of command (bounded, 24 cycles)"
        ),
        24,
        "-DABORT",
        "sdcmd_abort",
    ),
    SDCMD.cover(
        "cover: the frame is sent and a command ends",
        110,
        "-DFAST -DCOVER",
        "sdcmd_frame_cover",
    ),
    SDCMD.cover(
        "cover: a command ends in a timeout",
        124,
        "-DTIMEOUT -DCOVER",
        "sdcmd_timeout_cover",
    ),
    SDCMD.cover(
        "cover: a valid response is accepted and the command ends",
        208,
        "-DFAST -DRESP -DCOVER",
        "sdcmd_resp_cover",
    ),
    Heading("spi_master"),
    Build(
        "spi_master",
        "spim",
        ("spi_master",),
        ("-gword_width=4", "-gdivider_width=2"),
    ),
    SPIM.bmc(
        (
            "all four modes, widths 1 to 4, both bit orders: idle "
            "SCLK, 2n edges, divider + 1 cycles apart, MOSI and MISO "
            "bit by bit, driver, done pulse (bounded, 50 cycles, "
            "4-bit words)"
        ),
        50,
        "",
        "spim_safety",
    ),
    SPIM.cover(
        (
            "cover: complete words of 4 and 3 bits in the four "
            "modes, a listen word and a one-bit word are reachable"
        ),
        50,
        "-DCOVER",
        "spim_cover",
    ),
)
