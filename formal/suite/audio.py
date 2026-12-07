"""Provas e mutantes de audio.

Cobre audio_xck_gen, audio_frame_clocks e audio.
"""

from flow.model import Build, Heading, Prover, Step, Sub, Target
from suite.sets import AUDIO_EXP, AUDIO_GEN, AUDIO_SRCS

XCKG = Prover("xckg.v", "audio_xck_gen_props.sv")
FCLK = Prover("fclk.v", "audio_frame_clocks_props.sv")
AUDIO = Prover("audio.v", "audio_props.sv")
AUDIO_XCK_GEN = Target(
    "audio_xck_gen",
    "audio_xck_gen_props.sv",
    ("audio_xck_gen",),
    (),
    ("acc:31", "armed"),
)
AUDIO_FRAME_CLOCKS = Target(
    "audio_frame_clocks",
    "audio_frame_clocks_props.sv",
    ("audio_frame_clocks",),
)
AUDIO_2 = Target("audio", "audio_props.sv", AUDIO_SRCS, AUDIO_GEN, AUDIO_EXP)

STEPS: tuple[Step, ...] = (
    Heading("audio_xck_gen"),
    Build(
        "audio_xck_gen", "xckg", ("audio_xck_gen",), (), ("acc:31", "armed")
    ),
    XCKG.bmc(
        (
            "the master clock flips floor(k * step / modulus) times "
            "after k updates, the accumulator stays below the "
            "modulus (bounded, 20 cycles)"
        ),
        20,
        "",
        "xckg_safety",
    ),
    XCKG.cover(
        (
            "cover: several flips, and a flip at every cycle when "
            "step equals modulus, are reachable"
        ),
        14,
        "-DCOVER",
        "xckg_cover",
    ),
    Heading("audio_frame_clocks"),
    Build("audio_frame_clocks", "fclk", ("audio_frame_clocks",), ()),
    FCLK.bmc(
        (
            "BCLK flips every divisor master flips, LRCK every "
            "slot-length BCLK falls, both low when disabled "
            "(bounded, 24 cycles)"
        ),
        24,
        "",
        "fclk_safety",
    ),
    FCLK.cover(
        (
            "cover: the BCLK and the LRCK flip with divisor and slot "
            "length of one"
        ),
        24,
        "-DCOVER",
        "fclk_cover",
    ),
    Heading("audio"),
    Build("audio", "audio", AUDIO_SRCS, AUDIO_GEN, AUDIO_EXP),
    AUDIO.bmc(
        (
            "registers read back, queue levels, status flags, "
            "interrupt and master clock gating follow the contract "
            "(bounded, 20 cycles, 3-word queues)"
        ),
        20,
        "",
        "audio_safety",
    ),
    AUDIO.cover(
        (
            "cover: a dropped write, a full queue, an underflow, a "
            "queue interrupt and a consumed word are reachable"
        ),
        40,
        "-DCOVER",
        "audio_cover",
    ),
    AUDIO_XCK_GEN.mutant(
        "xckg_wrap_late",
        "audio_xck_gen",
        "",
        20,
        Sub("if acc >= dec then", "if acc > dec then"),
    ),
    AUDIO_XCK_GEN.mutant(
        "xckg_no_discount",
        "audio_xck_gen",
        "",
        20,
        Sub("acc <= acc - dec;", "acc <= acc + unsigned(i_step);"),
    ),
    AUDIO_XCK_GEN.mutant(
        "xckg_no_toggle",
        "audio_xck_gen",
        "",
        20,
        Sub("xck <= not xck;", "xck <= xck;"),
    ),
    AUDIO_FRAME_CLOCKS.mutant(
        "fclk_div_short",
        "audio_frame_clocks",
        "",
        24,
        Sub(
            "if edge_count + 1 >= unsigned(i_bclk_div) then",
            "if edge_count >= unsigned(i_bclk_div) then",
        ),
    ),
    AUDIO_FRAME_CLOCKS.mutant(
        "fclk_lrck_on_rise",
        "audio_frame_clocks",
        "",
        24,
        Sub("if bclk = '1' then", "if bclk = '0' then"),
    ),
    AUDIO_FRAME_CLOCKS.mutant(
        "fclk_slot_short",
        "audio_frame_clocks",
        "",
        24,
        Sub(
            "if slot_count + 1 >= unsigned(i_slot_bits) then",
            "if slot_count >= unsigned(i_slot_bits) then",
        ),
    ),
    AUDIO_2.mutant(
        "audio_tx_irq_strict",
        "audio",
        "",
        20,
        Sub(
            "to_sl(tx_level <= to_integer(unsigned(tx_thr)))",
            "to_sl(tx_level < to_integer(unsigned(tx_thr)))",
        ),
    ),
    AUDIO_2.mutant(
        "audio_rx_irq_mask_ignored",
        "audio",
        "",
        20,
        Sub(
            (
                "(rx_irq_en and to_sl(rx_level >= "
                "to_integer(unsigned(rx_thr))))"
            ),
            "to_sl(rx_level >= to_integer(unsigned(rx_thr)))",
        ),
    ),
    AUDIO_2.mutant(
        "audio_drop_flag_always",
        "audio",
        "",
        20,
        Sub(
            "if tx_push = '1' and tx_push_ok = '0' then",
            "if tx_push = '1' then",
        ),
    ),
    AUDIO_2.mutant(
        "audio_thresholds_swapped",
        "audio",
        "",
        20,
        Sub(
            "tx_thr <= i_data_in(15 downto 0);",
            "tx_thr <= i_data_in(31 downto 16);",
        ),
    ),
    AUDIO_2.mutant(
        "audio_status_full_inverted",
        "audio",
        "",
        20,
        Sub(
            "value(STAT_TX_NOT_FULL) := not tx_full;",
            "value(STAT_TX_NOT_FULL) := tx_full;",
        ),
    ),
    AUDIO_2.mutant(
        "audio_w1c_wrong_bit",
        "audio",
        "",
        20,
        Sub(
            "if i_data_in(STAT_TX_DROPPED) = '1' then",
            "if i_data_in(STAT_RX_OVERFLOW) = '1' then",
        ),
    ),
    AUDIO_2.mutant(
        "audio_word_bits_lost",
        "audio",
        "",
        20,
        Sub(
            "word_sel <= i_data_in(9 downto 8);",
            "word_sel <= i_data_in(8 downto 7);",
        ),
    ),
    AUDIO_2.mutant(
        "audio_clock_not_gated",
        "audio",
        "",
        20,
        Sub("i_enable => clk_en,", "i_enable => '1',"),
    ),
)
