"""Provas e mutantes de hdmi.

Cobre hdmi_timing, hdmi_regs, hdmi_init_seq e hdmi_i2c_writer.
"""

from flow.model import After, Build, Heading, Prover, Step, Sub, Target
from suite.sets import (
    HDMI_INIT_AUDIO_GEN,
    HDMI_REGS_EXP,
    HDMI_REGS_GEN_INIT_ENABLE_FALSE,
    HDMI_REGS_GEN_INIT_ENABLE_TRUE,
    HDMI_TIMING_EXP,
    HDMI_TIMING_GEN,
    HDMI_TIMING_GEN_POSITIVE,
)

HDMITIM = Prover("hdmitim.v", "hdmi_timing_props.sv")
HDMITIM_NEG = Prover("hdmitim_neg.v", "hdmi_timing_props.sv")
HDMIREGS = Prover("hdmiregs.v", "hdmi_regs_props.sv")
HDMIREGS_OFF = Prover("hdmiregs_off.v", "hdmi_regs_props.sv")
HDMISEQ = Prover("hdmiseq.v", "hdmi_init_seq_props.sv")
HDMISEQ_AUDIO = Prover("hdmiseq_audio.v", "hdmi_init_seq_props.sv")
HDMISEQ_MANUAL = Prover("hdmiseq_manual.v", "hdmi_init_seq_props.sv")
HDMII2C = Prover("hdmii2c.v", "hdmi_i2c_writer_props.sv")
VIDEO_TIMING = Target(
    "video_timing",
    "hdmi_timing_props.sv",
    ("video_timing",),
    HDMI_TIMING_GEN_POSITIVE,
    HDMI_TIMING_EXP,
)
HDMI_REGS = Target(
    "hdmi_regs",
    "hdmi_regs_props.sv",
    ("video_consts", "hdmi_consts", "hdmi_regs"),
    HDMI_REGS_GEN_INIT_ENABLE_TRUE,
    HDMI_REGS_EXP,
)
HDMI_REGS_2 = Target(
    "hdmi_regs",
    "hdmi_regs_props.sv",
    ("video_consts", "hdmi_consts", "hdmi_regs"),
    HDMI_REGS_GEN_INIT_ENABLE_FALSE,
    HDMI_REGS_EXP,
)
HDMI_INIT_SEQ = Target(
    "hdmi_init_seq",
    "hdmi_init_seq_props.sv",
    ("hdmi_consts", "hdmi_init_seq"),
    ("-ginit_table=98030100AF16", "-gauto_start=true"),
)
HDMI_I2C_WRITER = Target(
    "hdmi_i2c_writer",
    "hdmi_i2c_writer_props.sv",
    ("hdmi_i2c_writer",),
    ("-gclk_freq=8", "-gi2c_freq=1"),
)
HDMI_INIT_SEQ_2 = Target(
    "hdmi_init_seq",
    "hdmi_init_seq_props.sv",
    ("hdmi_consts", "hdmi_init_seq"),
    HDMI_INIT_AUDIO_GEN,
)

STEPS: tuple[Step, ...] = (
    Heading("hdmi_timing"),
    Build(
        "video_timing",
        "hdmitim",
        ("video_timing",),
        HDMI_TIMING_GEN_POSITIVE,
        HDMI_TIMING_EXP,
    ),
    HDMITIM.prove(
        (
            "HS, VS, visible area, image, coordinates and the "
            "registered frame outputs follow the counters of the "
            "generics; the counters are the model (induction)"
        ),
        3,
        "-DINVARIANT",
        "hdmitim_safety",
    ),
    HDMITIM.bmc(
        (
            "measured on the outputs only: HS every line, VS every "
            "frame, HS and VS pulse widths, DE width and the visible "
            "lines per frame (bounded, 280 cycles)"
        ),
        280,
        "-DMEASURE",
        "hdmitim_measure",
    ),
    HDMITIM.cover(
        (
            "cover: the end of the VS pulse and the last pixel of "
            "the image are reachable"
        ),
        140,
        "-DCOVER",
        "hdmitim_cover",
    ),
    Build(
        "video_timing",
        "hdmitim_neg",
        ("video_timing",),
        (
            *HDMI_TIMING_GEN,
            "-gh_sync_positive=false",
            "-gv_sync_positive=false",
        ),
        HDMI_TIMING_EXP,
    ),
    HDMITIM_NEG.prove(
        (
            "negative polarity of both syncs: the same model with "
            "the pulse at the low level (induction)"
        ),
        3,
        "-DINVARIANT -DHPOS=0 -DVPOS=0",
        "hdmitim_neg_safety",
    ),
    HDMITIM_NEG.bmc(
        (
            "negative polarity, measured on the outputs only "
            "(bounded, 280 cycles)"
        ),
        280,
        "-DMEASURE -DHPOS=0 -DVPOS=0",
        "hdmitim_neg_measure",
    ),
    Heading("hdmi_regs"),
    Build(
        "hdmi_regs",
        "hdmiregs",
        ("video_consts", "hdmi_consts", "hdmi_regs"),
        HDMI_REGS_GEN_INIT_ENABLE_TRUE,
        HDMI_REGS_EXP,
    ),
    HDMIREGS.prove(
        (
            "mask, pending (events, write-one-to-clear, event wins), "
            "IRQ, restart pulse and the read of every word follow "
            "the contract (induction)"
        ),
        3,
        "",
        "hdmiregs_safety",
    ),
    HDMIREGS.cover(
        (
            "cover: a frame interrupt, a pin interrupt, a clear, "
            "both pending and the restart pulse are reachable"
        ),
        12,
        "-DCOVER",
        "hdmiregs_cover",
    ),
    Build(
        "hdmi_regs",
        "hdmiregs_off",
        ("video_consts", "hdmi_consts", "hdmi_regs"),
        HDMI_REGS_GEN_INIT_ENABLE_FALSE,
        HDMI_REGS_EXP,
    ),
    HDMIREGS_OFF.prove(
        (
            "without the sequencer the restart pulse never leaves "
            "and the status says so (induction)"
        ),
        3,
        "-DINITOFF",
        "hdmiregs_off_safety",
    ),
    Heading("hdmi_init_seq"),
    Build(
        "hdmi_init_seq",
        "hdmiseq",
        ("hdmi_consts", "hdmi_init_seq"),
        ("-ginit_table=98030100AF16", "-gauto_start=true"),
    ),
    HDMISEQ.bmc(
        (
            "auto start: the table goes out in order, one request at "
            "a time, counters and done follow the ideal list, "
            "restart only when stopped (bounded, 40 cycles, 3 "
            "entries)"
        ),
        40,
        "-DAUTO",
        "hdmiseq_safety",
    ),
    HDMISEQ.cover(
        (
            "cover: a sequence ends with a NACK counted and a second "
            "one runs to the end"
        ),
        40,
        "-DAUTO -DCOVER",
        "hdmiseq_cover",
    ),
    Build(
        "hdmi_init_seq",
        "hdmiseq_audio",
        ("hdmi_consts", "hdmi_init_seq"),
        HDMI_INIT_AUDIO_GEN,
    ),
    HDMISEQ_AUDIO.bmc(
        (
            "audio table: the entries of the init table go out first "
            "and those of the audio table right after, one list of "
            "three entries (bounded, 40 cycles)"
        ),
        40,
        "-DAUTO",
        "hdmiseq_audio_safety",
    ),
    Build(
        "hdmi_init_seq",
        "hdmiseq_manual",
        ("hdmi_consts", "hdmi_init_seq"),
        ("-ginit_table=98030100AF16", "-gauto_start=false"),
    ),
    HDMISEQ_MANUAL.bmc(
        (
            "manual start: nothing is requested until the start "
            "pulse, then the same list (bounded, 40 cycles)"
        ),
        40,
        "",
        "hdmiseq_manual_safety",
    ),
    Heading("hdmi_i2c_writer"),
    Build(
        "hdmi_i2c_writer",
        "hdmii2c",
        ("hdmi_i2c_writer",),
        ("-gclk_freq=8", "-gi2c_freq=1"),
    ),
    HDMII2C.bmc(
        (
            "open drain only, SDA changes with SCL high only at "
            "start and stop, SDA released in the three ACK pulses, "
            "27 data pulses plus the stop pulse, one-cycle done "
            "(bounded, 250 cycles)"
        ),
        250,
        "",
        "hdmii2c_safety",
    ),
    HDMII2C.cover(
        "cover: a transaction ends with and without a missing ACK",
        250,
        "-DCOVER",
        "hdmii2c_cover",
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_hs_late",
        "video_timing",
        "-DINVARIANT",
        30,
        Sub(
            "HS_BEGIN : natural := h_visible + h_front_porch;",
            "HS_BEGIN : natural := h_visible + h_front_porch + 1;",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_vs_wide",
        "video_timing",
        "-DINVARIANT",
        150,
        Sub(
            "v_cnt < VS_BEGIN + v_sync else",
            "v_cnt < VS_BEGIN + v_sync + 1 else",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_line_short",
        "video_timing",
        "-DINVARIANT",
        30,
        Sub(
            "next_h := pick(h_cnt = H_TOTAL - 1, 0, h_cnt + 1);",
            "next_h := pick(h_cnt = H_TOTAL - 2, 0, h_cnt + 1);",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_vs_polarity",
        "video_timing",
        "-DINVARIANT",
        120,
        Sub(
            "o_vs <= VS_LEVEL when vs_pulse = '1' else not VS_LEVEL;",
            "o_vs <= not VS_LEVEL when vs_pulse = '1' else VS_LEVEL;",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_visible_wide",
        "video_timing",
        "-DINVARIANT",
        30,
        Sub(
            "vis_x <= '1' when h_cnt < h_visible else '0';",
            "vis_x <= '1' when h_cnt <= h_visible else '0';",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_vblank_late",
        "video_timing",
        "-DINVARIANT",
        120,
        Sub(
            "vblank_q <= to_sl(v_cnt >= v_visible);",
            "vblank_q <= to_sl(v_cnt > v_visible);",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_image_not_centered",
        "video_timing",
        "-DINVARIANT",
        30,
        Sub(
            "X_OFF : natural := (h_visible - IMAGE_W) / 2;",
            "X_OFF : natural := (h_visible - IMAGE_W) / 3;",
        ),
    ),
    VIDEO_TIMING.mutant(
        "hdmitim_vsync_stuck",
        "video_timing",
        "-DINVARIANT",
        120,
        Sub("vsync_q <= vs_pulse;", "vsync_q <= '0';"),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_event_loses_to_clear",
        "hdmi_regs",
        "",
        8,
        Sub(
            "irq_pend <= (irq_pend and not clear_mask) or events;",
            "irq_pend <= (irq_pend or events) and not clear_mask;",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_mask_ignored",
        "hdmi_regs",
        "",
        8,
        Sub("to_sl((irq_pend and irq_en) /=", "to_sl((irq_pend or irq_en) /="),
    ),
    HDMI_REGS_2.mutant(
        "hdmiregs_start_without_sequencer",
        "hdmi_regs",
        "-DINITOFF",
        8,
        Sub(
            "seq_start_q <= to_sl(init_enable) and i_data_in(0);",
            "seq_start_q <= i_data_in(0);",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_start_wrong_bit",
        "hdmi_regs",
        "",
        8,
        Sub("and i_data_in(0);", "and i_data_in(1);"),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_mask_shifted",
        "hdmi_regs",
        "",
        8,
        Sub(
            "irq_en <= i_data_in(IRQ_BITS - 1 downto 0);",
            "irq_en <= i_data_in(IRQ_BITS downto 1);",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_frame_level",
        "hdmi_regs",
        "",
        8,
        Sub(
            "events(IRQ_FRAME_BIT) <= i_vblank and not vblank_prev;",
            "events(IRQ_FRAME_BIT) <= i_vblank;",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_pin_level",
        "hdmi_regs",
        "",
        8,
        Sub(
            "events(IRQ_INT_BIT) <= i_int_active and not int_prev;",
            "events(IRQ_INT_BIT) <= i_int_active;",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_clear_wrong_bit",
        "hdmi_regs",
        "",
        8,
        Sub(
            "clear_mask <= i_data_in(IRQ_BITS - 1 downto 0)",
            "clear_mask <= i_data_in(IRQ_BITS downto 1)",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_status_swapped",
        "hdmi_regs",
        "",
        8,
        Sub(
            "o_data_out(STATUS_BUSY_BIT) <= i_seq_busy;",
            "o_data_out(STATUS_BUSY_BIT) <= i_seq_done;",
        ),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_mask_not_reset",
        "hdmi_regs",
        "",
        8,
        Sub("irq_en <= (others => '0');", "null;"),
    ),
    HDMI_REGS.mutant(
        "hdmiregs_count_swapped",
        "hdmi_regs",
        "",
        8,
        Sub(
            "o_data_out(7 downto 0) <= i_seq_sent;",
            "o_data_out(7 downto 0) <= i_seq_nacks;",
        ),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_nack_ignored",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub("if i_wr_nack = '1' then", "if false then"),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_index_stuck",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub("index <= index + 1;", "index <= index;"),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_done_early",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub("if index = COUNT - 1 then", "if index = COUNT - 2 then"),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_done_never",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub("done_q <= '1';", "done_q <= '0';"),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_sent_not_counted",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub(
            "sent_q <= pick(sent_q = SAT, SAT, sent_q + 1);",
            "sent_q <= sent_q;",
        ),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_reissues",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub("state <= S_WAIT;", "state <= S_ISSUE;"),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_auto_ignored",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        After(
            "if auto_start and COUNT > 0 then",
            "state <= S_ISSUE;",
            "state <= S_IDLE;",
        ),
    ),
    HDMI_INIT_SEQ.mutant(
        "hdmiseq_register_swapped",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub(
            "o_wr_reg <= ROM(index)(15 downto 8);",
            "o_wr_reg <= ROM(index)(7 downto 0);",
        ),
    ),
    HDMI_I2C_WRITER.mutant(
        "hdmii2c_ack_driven",
        "hdmi_i2c_writer",
        "",
        250,
        After("if bit_idx = 8 then", "sda_low <= '0';", "sda_low <= '1';"),
    ),
    HDMI_I2C_WRITER.mutant(
        "hdmii2c_two_bytes",
        "hdmi_i2c_writer",
        "",
        250,
        Sub("if byte_idx = 2 then", "if byte_idx = 1 then"),
    ),
    HDMI_I2C_WRITER.mutant(
        "hdmii2c_out_high",
        "hdmi_i2c_writer",
        "",
        250,
        Sub("o_sda_out <= '0';", "o_sda_out <= '1';"),
    ),
    HDMI_I2C_WRITER.mutant(
        "hdmii2c_busy_short",
        "hdmi_i2c_writer",
        "",
        250,
        Sub(
            "o_busy <= to_sl(state /= S_IDLE);",
            "o_busy <= to_sl(state = S_DATA);",
        ),
    ),
    HDMI_INIT_SEQ_2.mutant(
        "hdmiseq_audio_overwrites",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub(
            "rom(BASE_COUNT + i) := init_word(audio_table, i);",
            "rom(i) := init_word(audio_table, i);",
        ),
    ),
    HDMI_INIT_SEQ_2.mutant(
        "hdmiseq_audio_dropped",
        "hdmi_init_seq",
        "-DAUTO",
        40,
        Sub(
            "COUNT : natural := BASE_COUNT + init_count(audio_table);",
            "COUNT : natural := BASE_COUNT;",
        ),
    ),
)
