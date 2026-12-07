"""Provas e mutantes de hdmi_audio.

Cobre hdmi_audio.
"""

from flow.model import Build, Heading, Prover, Step, Sub, Target
from suite.sets import HDMI_AUDIO_GEN_128, HDMI_AUDIO_GEN_256, HDMI_AUDIO_SRCS

HDMIAUD128 = Prover("hdmiaud128.v", "hdmi_audio_props.sv")
HDMIAUD256 = Prover("hdmiaud256.v", "hdmi_audio_props.sv")
HDMI_AUDIO = Target(
    "hdmi_audio", "hdmi_audio_props.sv", HDMI_AUDIO_SRCS, HDMI_AUDIO_GEN_128
)
HDMI_AUDIO_2 = Target(
    "hdmi_audio", "hdmi_audio_props.sv", HDMI_AUDIO_SRCS, HDMI_AUDIO_GEN_256
)

STEPS: tuple[Step, ...] = (
    Heading("hdmi_audio"),
    Build("hdmi_audio", "hdmiaud128", HDMI_AUDIO_SRCS, HDMI_AUDIO_GEN_128),
    HDMIAUD128.bmc(
        (
            "MCLK/LRCLK = 128: per channel 64 MCLK rises, 32 SCLK "
            "rises and 128 cycles, 2 MCLK rises per SCLK rise, data "
            "only after an SCLK fall (bounded, 520 cycles)"
        ),
        520,
        "-DRATIO=128",
        "hdmiaud128_safety",
    ),
    HDMIAUD128.cover(
        (
            "cover: three LRCLK flips with an SCLK rise and a data "
            "change are reachable (ratio 128)"
        ),
        520,
        "-DRATIO=128 -DCOVER",
        "hdmiaud128_cover",
    ),
    Build("hdmi_audio", "hdmiaud256", HDMI_AUDIO_SRCS, HDMI_AUDIO_GEN_256),
    HDMIAUD256.bmc(
        (
            "MCLK/LRCLK = 256: per channel 128 MCLK rises, 32 SCLK "
            "rises and 256 cycles, 4 MCLK rises per SCLK rise, data "
            "only after an SCLK fall (bounded, 1030 cycles)"
        ),
        1030,
        "-DRATIO=256",
        "hdmiaud256_safety",
    ),
    HDMIAUD256.cover(
        (
            "cover: three LRCLK flips with an SCLK rise and a data "
            "change are reachable (ratio 256)"
        ),
        1030,
        "-DRATIO=256 -DCOVER",
        "hdmiaud256_cover",
    ),
    HDMI_AUDIO.mutant(
        "hdmiaud_slot_short",
        "hdmi_audio",
        "-DRATIO=128",
        520,
        Sub(
            "constant SLOT_BITS : positive := 32;",
            "constant SLOT_BITS : positive := 24;",
        ),
    ),
    HDMI_AUDIO.mutant(
        "hdmiaud_mclk_half",
        "hdmi_audio",
        "-DRATIO=128",
        520,
        Sub("xck_freq => MCLK_FREQ,", "xck_freq => MCLK_FREQ / 2,"),
    ),
    HDMI_AUDIO.mutant(
        "hdmiaud_clocks_swapped",
        "hdmi_audio",
        "-DRATIO=128",
        520,
        Sub("o_xck => o_mclk,", "o_xck => o_sclk,"),
        Sub("o_bclk => o_sclk,", "o_bclk => o_mclk,"),
    ),
    HDMI_AUDIO_2.mutant(
        "hdmiaud_ratio_ignored",
        "hdmi_audio",
        "-DRATIO=256",
        1030,
        Sub(
            "MCLK_FREQ : positive := mclk_ratio * sample_rate;",
            "MCLK_FREQ : positive := 128 * sample_rate;",
        ),
    ),
)
