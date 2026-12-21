"""Mutantes de gpio_display.

Cobre gpio_cell, gpio e seg_display.
"""

from flow.model import Step, Sub, Target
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

GPIO_CELL = Target("gpio_cell", "gpio_cell_props.sv", ("gpio_cell",))
GPIO_CELL_2 = Target(
    "gpio_cell", "gpio_cell_props.sv", ("gpio_cell",), ("-gactive_low=true",)
)
GPIO_CELL_3 = Target(
    "gpio_cell", "gpio_cell_props.sv", ("gpio_cell",), ("-gdir_mode=1",)
)
GPIO_CELL_4 = Target(
    "gpio_cell", "gpio_cell_props.sv", ("gpio_cell",), ("-gdir_mode=2",)
)
GPIO = Target("gpio", "gpio_props.sv", GPIO_BLOCK_SRCS, GPIO_A, (), True)
GPIO_2 = Target("gpio", "gpio_props.sv", GPIO_BLOCK_SRCS, GPIO_B, (), True)
SEG_DISPLAY = Target(
    "seg_display", "seg_display_props.sv", DISPLAY_SRCS, DISPLAY_GEN_A
)
SEG_DISPLAY_2 = Target(
    "seg_display", "seg_display_props.sv", DISPLAY_SRCS, DISPLAY_GEN_B
)
SEG_DISPLAY_3 = Target(
    "seg_display", "seg_display_props.sv", DISPLAY_SRCS, DISPLAY_GEN_C
)
SEG_DISPLAY_4 = Target(
    "seg_display", "seg_display_props.sv", DISPLAY_SRCS, DISPLAY_GEN_D
)

STEPS: tuple[Step, ...] = (
    GPIO_CELL.mutant(
        "cell_dir_always",
        "gpio_cell",
        "",
        10,
        Sub("i_enable => i_wr_signals(0),", "i_enable => '1',"),
    ),
    GPIO_CELL.mutant(
        "cell_no_set_clear",
        "gpio_cell",
        "",
        10,
        Sub(
            (
                "out_enable <= i_wr_signals(1) or (i_wr_signals(2) and "
                "i_data_in);"
            ),
            "out_enable <= i_wr_signals(1);",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_toggle_is_load",
        "gpio_cell",
        "",
        10,
        Sub("i_d3 => toggle_vector,", "i_d3 => load_vector,"),
    ),
    GPIO_CELL.mutant(
        "cell_mask_ignored",
        "gpio_cell",
        "",
        10,
        Sub(
            "irq_set <= interrupt_logic and irq_mask;",
            "irq_set <= interrupt_logic;",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_fall_uses_rise",
        "gpio_cell",
        "",
        10,
        Sub(
            "(irq_fall_mask and (not pin_input and prev_pin_input))",
            "(irq_rise_mask and (not pin_input and prev_pin_input))",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_status_not_cleared",
        "gpio_cell",
        "",
        10,
        Sub(
            "irq_clear_write <= i_wr_signals(6) and i_data_in;",
            "irq_clear_write <= '0';",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_clear_beats_set",
        "gpio_cell",
        "",
        10,
        Sub(
            "irq_set or (irq_status and not irq_clear_write)",
            "(irq_set or irq_status) and not irq_clear_write",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_clear_ignores_data",
        "gpio_cell",
        "",
        10,
        Sub(
            "irq_clear_write <= i_wr_signals(6) and i_data_in;",
            "irq_clear_write <= i_wr_signals(6);",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_level_ignored",
        "gpio_cell",
        "",
        16,
        Sub(
            (
                "interrupt_logic <= level_logic when irq_level_mode = "
                "'1' else edge_logic;"
            ),
            "interrupt_logic <= edge_logic;",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_level_fall_is_high",
        "gpio_cell",
        "",
        16,
        Sub(
            "(irq_fall_mask and not pin_input)",
            "(irq_fall_mask and pin_input)",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_level_mode_write",
        "gpio_cell",
        "",
        16,
        Sub("i_enable => i_wr_signals(7),", "i_enable => i_wr_signals(3),"),
    ),
    GPIO_CELL_2.mutant(
        "cell_low_drive_not_inverted",
        "gpio_cell",
        "-DACTIVE_LOW",
        10,
        Sub(
            "drive_logic <= not out_reg when active_low else out_reg;",
            "drive_logic <= out_reg;",
        ),
    ),
    GPIO_CELL_2.mutant(
        "cell_low_input_not_inverted",
        "gpio_cell",
        "-DACTIVE_LOW",
        10,
        Sub(
            "pin_logic <= not i_pin when active_low else i_pin;",
            "pin_logic <= i_pin;",
        ),
    ),
    GPIO_CELL.mutant(
        "cell_pin_not_driven",
        "gpio_cell",
        "",
        10,
        Sub("o_pin_en <= dir_reg;", "o_pin_en <= '0';"),
    ),
    GPIO_CELL_3.mutant(
        "cell_fixed_in_follows_write",
        "gpio_cell",
        "-DFIXED_IN",
        10,
        Sub(
            (
                "dir_reg <= dir_written when dir_mode = 0 else '0' when "
                "dir_mode = 1 else '1';"
            ),
            "dir_reg <= dir_written;",
        ),
    ),
    GPIO_CELL_4.mutant(
        "cell_fixed_out_follows_write",
        "gpio_cell",
        "-DFIXED_OUT",
        10,
        Sub(
            (
                "dir_reg <= dir_written when dir_mode = 0 else '0' when "
                "dir_mode = 1 else '1';"
            ),
            "dir_reg <= dir_written;",
        ),
    ),
    GPIO.mutant(
        "gpio_block_all_groups_hit",
        "gpio",
        "-DPART_A",
        8,
        Sub("hit <= '1' when group_sel = g else '0';", "hit <= '1';"),
    ),
    GPIO_2.mutant(
        "gpio_block_pin_reversed",
        "gpio",
        "-DPART_B",
        8,
        Sub(
            (
                "constant PIN : natural := field_value(group_members, "
                "FIRST + k);"
            ),
            (
                "constant PIN : natural := field_value(group_members, "
                "FIRST + SIZE - 1 - k);"
            ),
        ),
    ),
    GPIO.mutant(
        "gpio_block_hold_active_high",
        "gpio",
        "-DPART_A",
        8,
        Sub("pad_data(p) <= LOWS(p);", "pad_data(p) <= '0';"),
    ),
    GPIO.mutant(
        "gpio_block_float_off_output",
        "gpio",
        "-DPART_A",
        8,
        Sub("pad_data(p) <= '0';", "pad_data(p) <= '1';"),
        Sub("pad_enable(p) <= '0';", "pad_enable(p) <= '1';"),
    ),
    GPIO.mutant(
        "gpio_block_read_last_wins",
        "gpio",
        "-DPART_A",
        8,
        Sub("acc := acc or group_rdata(g);", "acc := group_rdata(g);"),
    ),
    GPIO.mutant(
        "gpio_pkg_polarity_by_bit",
        "gpio_pkg",
        "-DPART_A",
        8,
        Sub(
            "result(k) := l(field_value(members, first + k));",
            "result(k) := l(k);",
        ),
    ),
    GPIO.mutant(
        "gpio_pkg_dir_by_bit",
        "gpio_pkg",
        "-DPART_A",
        8,
        Sub(
            ("result(2 * k + 1 downto 2 * k) := d(2 * p + 1 downto 2 * p);"),
            ("result(2 * k + 1 downto 2 * k) := d(2 * k + 1 downto 2 * k);"),
        ),
    ),
    GPIO.mutant(
        "gpio_group_fixed_ignored",
        "gpio_group",
        "-DPART_A",
        8,
        Sub(
            "dir_mode => to_mode(MODES(2 * i + 1 downto 2 * i)),",
            "dir_mode => 0,",
        ),
    ),
    SEG_DISPLAY.mutant(
        "disp_read_by_position",
        "seg_display",
        "-DPART_A",
        8,
        Sub(
            (
                "o_rdata(4 * k + 3 downto 4 * k) <= value(4 * m + 3 "
                "downto 4 * m);"
            ),
            (
                "o_rdata(4 * k + 3 downto 4 * k) <= value(4 * k + 3 "
                "downto 4 * k);"
            ),
        ),
    ),
    SEG_DISPLAY.mutant(
        "disp_write_by_position",
        "seg_display",
        "-DPART_A",
        8,
        Sub(
            (
                "value(4 * m + 3 downto 4 * m) <= i_data_in(4 * k + 3 "
                "downto 4 * k);"
            ),
            (
                "value(4 * k + 3 downto 4 * k) <= i_data_in(4 * k + 3 "
                "downto 4 * k);"
            ),
        ),
    ),
    SEG_DISPLAY.mutant(
        "disp_off_digit_lit",
        "seg_display",
        "-DPART_A",
        8,
        Sub(
            "seg_low(7 * n + 6 downto 7 * n) <= (others => '1');",
            "seg_low(7 * n + 6 downto 7 * n) <= (others => '0');",
        ),
    ),
    SEG_DISPLAY.mutant(
        "disp_group_zero",
        "seg_display",
        "-DPART_A",
        8,
        Sub("if sel = g then", "if sel = 0 then"),
    ),
    SEG_DISPLAY_2.mutant(
        "disp_any_word_writes",
        "seg_display",
        "-DPART_B",
        8,
        Sub(
            (
                "elsif i_write = '1' and digits > 0 and i_address(3 "
                'downto 0) = "0000" then'
            ),
            "elsif i_write = '1' and digits > 0 then",
        ),
    ),
    SEG_DISPLAY_3.mutant(
        "dp_polarity_inverted",
        "seg_display",
        "-DPART_A -DDP",
        8,
        Sub(
            (
                "o_hex(DIGIT_BITS * n + 7) <= not dp(n) when active_low "
                "else dp(n);"
            ),
            (
                "o_hex(DIGIT_BITS * n + 7) <= dp(n) when active_low else "
                "not dp(n);"
            ),
        ),
    ),
    SEG_DISPLAY_3.mutant(
        "dp_read_by_position",
        "seg_display",
        "-DPART_A -DDP",
        8,
        Sub("o_rdata(k) <= dp(m);", "o_rdata(k) <= dp(k);"),
    ),
    SEG_DISPLAY_3.mutant(
        "dp_write_by_position",
        "seg_display",
        "-DPART_A -DDP",
        8,
        Sub("dp(m) <= i_data_in(k);", "dp(k) <= i_data_in(k);"),
    ),
    SEG_DISPLAY_3.mutant(
        "dp_not_cleared_by_reset",
        "seg_display",
        "-DPART_A -DDP",
        8,
        Sub("dp <= (others => '0');", "null;"),
    ),
    SEG_DISPLAY_4.mutant(
        "dp_any_word_writes",
        "seg_display",
        "-DPART_B -DDP",
        8,
        Sub(
            (
                "and i_write = '1' and digits > 0 and i_address(3 downto "
                '0) = "0001" then'
            ),
            "and i_write = '1' and digits > 0 then",
        ),
    ),
)
