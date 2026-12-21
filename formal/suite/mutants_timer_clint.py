"""Mutantes de timer_clint.

Cobre alu_ge_unsigned, counter_overflow, clock_prescaler, timer e
clint.
"""

from flow.model import Step, Sub, Target
from suite.sets import CLINT_EXP, CLINT_SRCS, TIMER_EXP, TIMER_SRCS

ALU_GE_UNSIGNED = Target(
    "alu_ge_unsigned",
    "alu_ge_unsigned_props.sv",
    ("alu_ge_unsigned",),
    ("-gdata_width=8",),
)
COUNTER_OVERFLOW = Target(
    "counter_overflow",
    "counter_overflow_props.sv",
    ("alu_ge_unsigned", "counter_overflow"),
    ("-gdata_width=8",),
)
CLOCK_PRESCALER = Target(
    "clock_prescaler",
    "clock_prescaler_props.sv",
    ("alu_ge_unsigned", "clock_prescaler"),
    ("-gdata_width=3",),
)
TIMER = Target("timer", "timer_props.sv", TIMER_SRCS, (), TIMER_EXP)
CLINT = Target(
    "clint", "clint_props.sv", CLINT_SRCS, ("-gtick_cycles=3",), CLINT_EXP
)

STEPS: tuple[Step, ...] = (
    ALU_GE_UNSIGNED.mutant(
        "alu_strict",
        "alu_ge_unsigned",
        "-DWIDTH=8",
        2,
        Sub("c(0) <= '1';", "c(0) <= '0';"),
    ),
    ALU_GE_UNSIGNED.mutant(
        "alu_no_invert",
        "alu_ge_unsigned",
        "-DWIDTH=8",
        2,
        Sub("b_inv <= not i_source_2;", "b_inv <= i_source_2;"),
    ),
    COUNTER_OVERFLOW.mutant(
        "ovf_swapped",
        "counter_overflow",
        "-DWIDTH=8",
        2,
        Sub("i_source_1 => i_counter_value,", "i_source_1 => i_top_value,"),
        Sub("i_source_2 => i_top_value, ", "i_source_2 => i_counter_value,"),
    ),
    COUNTER_OVERFLOW.mutant(
        "ovf_strict",
        "alu_ge_unsigned",
        "-DWIDTH=8",
        2,
        Sub("c(0) <= '1';", "c(0) <= '0';"),
    ),
    CLOCK_PRESCALER.mutant(
        "presc_unregistered",
        "clock_prescaler",
        "-DWIDTH=3",
        40,
        Sub("o_tick <= tick_out;", "o_tick <= comp_result;"),
    ),
    CLOCK_PRESCALER.mutant(
        "presc_strict",
        "alu_ge_unsigned",
        "-DWIDTH=3",
        40,
        Sub("c(0) <= '1';", "c(0) <= '0';"),
    ),
    CLOCK_PRESCALER.mutant(
        "presc_no_clear",
        "clock_prescaler",
        "-DWIDTH=3",
        40,
        Sub(
            "counter_clear <= i_rst or comp_result;", "counter_clear <= i_rst;"
        ),
    ),
    TIMER.mutant(
        "timer_top_enable",
        "timer",
        "",
        8,
        Sub("i_enable => wr_en(3),", "i_enable => wr_en(4),"),
    ),
    TIMER.mutant(
        "timer_prescaler_enable",
        "timer",
        "",
        8,
        Sub("i_enable => wr_en(6),", "i_enable => wr_en(5),"),
    ),
    TIMER.mutant(
        "timer_top_reset",
        "timer",
        "",
        8,
        Sub("clear_value => '1'", "clear_value => '0'"),
    ),
    TIMER.mutant(
        "timer_mode_inverted",
        "timer",
        "",
        8,
        Sub("(overflow and not mode_signal)", "(overflow and mode_signal)"),
    ),
    TIMER.mutant(
        "timer_start_ignored",
        "timer",
        "",
        8,
        Sub("start_signal and tick and not", "tick and not"),
    ),
    TIMER.mutant(
        "timer_mask_ignored",
        "timer",
        "",
        8,
        Sub("i_sel => irq_mask,", "i_sel => '1',"),
    ),
    TIMER.mutant(
        "timer_status_not_cleared",
        "timer",
        "",
        8,
        Sub(
            "ovf_clear_write <= wr_en(5) and i_data_in(0);",
            "ovf_clear_write <= '0';",
        ),
    ),
    TIMER.mutant(
        "timer_clear_beats_set",
        "timer",
        "",
        8,
        Sub(
            "overflow_pulse or (overflow_status and not ovf_clear_write)",
            "(overflow_pulse or overflow_status) and not ovf_clear_write",
        ),
    ),
    TIMER.mutant(
        "timer_clear_ignores_data",
        "timer",
        "",
        8,
        Sub(
            "ovf_clear_write <= wr_en(5) and i_data_in(0);",
            "ovf_clear_write <= wr_en(5);",
        ),
    ),
    TIMER.mutant(
        "timer_level_not_edge",
        "timer",
        "",
        8,
        Sub(
            "overflow_pulse <= overflow and not overflow_prev;",
            "overflow_pulse <= overflow;",
        ),
    ),
    TIMER.mutant(
        "timer_pwm_inverted",
        "timer",
        "",
        8,
        Sub("pwm_inverted <= not pwm_alu;", "pwm_inverted <= pwm_alu;"),
    ),
    TIMER.mutant(
        "timer_read_select",
        "timer_operation_decoder",
        "",
        8,
        Sub('"000" when ADDR_TIMER_LOAD,', '"001" when ADDR_TIMER_LOAD,'),
    ),
    TIMER.mutant(
        "timer_write_address",
        "timer_operation_decoder",
        "",
        8,
        Sub(
            ("o_wr_en(WR_LOAD_TOP_I) <= i_write when i_address = ADDR_TOP "),
            (
                "o_wr_en(WR_LOAD_TOP_I) <= i_write when i_address = "
                "ADDR_DUTY_CYCLE "
            ),
        ),
    ),
    CLINT.mutant(
        "clint_msip_bit",
        "clint",
        "-DTICK=3",
        20,
        Sub("i_d => i_data_in(0 downto 0),", "i_d => i_data_in(1 downto 1),"),
    ),
    CLINT.mutant(
        "clint_cmp_reset_zero",
        "clint",
        "-DTICK=3",
        20,
        Sub("clear_value => '1'", "clear_value => '0'"),
    ),
    CLINT.mutant(
        "clint_cmp_hi_address",
        "clint",
        "-DTICK=3",
        20,
        Sub(
            "wr_cmp_hi <= i_write when i_address = ADDR_MTIMECMP_HI",
            "wr_cmp_hi <= i_write when i_address = ADDR_MTIMECMP_LO",
        ),
    ),
    CLINT.mutant(
        "clint_mtip_unregistered",
        "clint",
        "-DTICK=3",
        20,
        Sub("o_irq_timer <= timer_irq;", "o_irq_timer <= timer_ge;"),
    ),
    CLINT.mutant(
        "clint_read_swapped",
        "clint",
        "-DTICK=3",
        20,
        Sub("mtime_lo when ADDR_MTIME_LO,", "mtime_hi when ADDR_MTIME_LO,"),
    ),
    CLINT.mutant(
        "clint_tick_early",
        "clint",
        "-DTICK=3",
        20,
        Sub(
            "tick <= '1' when phase = tick_cycles - 1",
            "tick <= '1' when phase = 0",
        ),
    ),
    CLINT.mutant(
        "clint_mtime_hi_address",
        "clint",
        "-DTICK=3",
        20,
        Sub(
            "wr_mtime_hi <= i_write when i_address = ADDR_MTIME_HI ",
            "wr_mtime_hi <= i_write when i_address = ADDR_MTIME_LO ",
        ),
    ),
    CLINT.mutant(
        "mtime_carry_lost",
        "counter64",
        "-DTICK=3",
        20,
        Sub("lo = LO_ALL_ONES", "lo(lo'high) = '1'"),
    ),
    CLINT.mutant(
        "mtime_hi_incoherent",
        "counter64",
        "-DTICK=3",
        20,
        Sub(
            "unsigned(hi_inc), word_st'length)) when carry = '1' else",
            "unsigned(hi), word_st'length)) when carry = '1' else",
        ),
    ),
    CLINT.mutant(
        "mtime_write_loses",
        "counter64",
        "-DTICK=3",
        20,
        Sub(
            (
                "lo_nxt <= i_wdata(LO_WIDTH - 1 downto 0) when i_we_lo = "
                "'1' else lo_inc;"
            ),
            "lo_nxt <= lo_inc;",
        ),
    ),
    CLINT.mutant(
        "clint_strict_compare",
        "alu_ge_unsigned",
        "-DTICK=3",
        20,
        Sub("c(0) <= '1';", "c(0) <= '0';"),
    ),
    CLINT.mutant(
        "clint_seq_cmp_clear_not_ones",
        "clint",
        "-DTICK=3 -DSEQ",
        20,
        Sub("clear_value => '1'", "clear_value => '0'"),
    ),
)
