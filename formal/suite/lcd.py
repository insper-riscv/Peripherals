"""Provas e mutantes de lcd.

Cobre lcd_regs e lcd_phy.
"""

from flow.model import Build, Heading, Prover, ReSub, Step, Sub, Target
from suite.sets import LCD_PHY_GEN, LCD_REGS_GEN, LCD_REGS_GEN_HAS_RW_FALSE

LCDR = Prover("lcdr.v", "lcd_regs_props.sv")
LCDR_NORW = Prover("lcdr_norw.v", "lcd_regs_props.sv")
LCDP = Prover("lcdp.v", "lcd_phy_props.sv")
LCD_REGS = Target(
    "lcd_regs", "lcd_regs_props.sv", ("lcd_consts", "lcd_regs"), LCD_REGS_GEN
)
LCD_REGS_2 = Target(
    "lcd_regs",
    "lcd_regs_props.sv",
    ("lcd_consts", "lcd_regs"),
    LCD_REGS_GEN_HAS_RW_FALSE,
)
LCD_PHY = Target(
    "lcd_phy", "lcd_phy_props.sv", ("lcd_consts", "lcd_phy"), LCD_PHY_GEN
)

STEPS: tuple[Step, ...] = (
    Heading("lcd_regs"),
    Build("lcd_regs", "lcdr", ("lcd_consts", "lcd_regs"), LCD_REGS_GEN),
    LCDR.bmc(
        (
            "CONTROL, DELAY and DELAY_LONG keep what is written and "
            "reset to their values; DROPPED and TIMEOUT rise on "
            "their events and fall only by writing 1 (an event wins "
            "over the clear); the push is only a write to COMMAND or "
            "DATA with RS from the address; the IRQ is the empty "
            "queue enabled and not initializing; every address reads "
            "as the model (bounded, 14 cycles, 3 words)"
        ),
        14,
        "",
        "lcdr_safety",
    ),
    LCDR.cover(
        (
            "cover: DROPPED set then cleared, TIMEOUT set, the IRQ "
            "high, and the delays changed are reachable"
        ),
        14,
        "-DCOVER",
        "lcdr_cover",
    ),
    Build(
        "lcd_regs",
        "lcdr_norw",
        ("lcd_consts", "lcd_regs"),
        LCD_REGS_GEN_HAS_RW_FALSE,
    ),
    LCDR_NORW.bmc(
        (
            "without RW the polling bit resets to zero and cannot be "
            "set (bounded, 14 cycles)"
        ),
        14,
        "-DNORW",
        "lcdr_norw_safety",
    ),
    Heading("lcd_phy"),
    Build("lcd_phy", "lcdp", ("lcd_consts", "lcd_phy"), LCD_PHY_GEN),
    LCDP.bmc(
        (
            "no bus conflict, lines steady while EN is high, setup "
            "before and hold after EN, EN high for the pulse time, "
            "the write shows the accepted RS and byte, and a "
            "fixed-delay operation lasts setup + pulse + hold + "
            "delay cycles (bounded, 40 cycles)"
        ),
        40,
        "",
        "lcdp_safety",
    ),
    LCDP.bmc(
        (
            "with the busy flag low the single read doubles the "
            "operation and there is no timeout (bounded, 40 cycles)"
        ),
        40,
        "-DBUSY0",
        "lcdp_busy0",
    ),
    LCDP.bmc(
        (
            "with the busy flag stuck high the layer reads twice, "
            "gives up with a timeout and returns to idle (bounded, "
            "60 cycles)"
        ),
        60,
        "-DBUSY1",
        "lcdp_busy1",
    ),
    LCDP.cover(
        (
            "cover: a data write, a busy read, a timeout and the "
            "longest fixed delay are reachable"
        ),
        60,
        "-DCOVER",
        "lcdp_cover",
    ),
    LCDP.cover(
        ("cover under the stuck busy flag: the timeout is reachable"),
        60,
        "-DBUSY1 -DCOVER",
        "lcdp_cover_busy1",
    ),
    LCD_REGS.mutant(
        "lcdr_dropped_ignored",
        "lcd_regs",
        "",
        14,
        Sub("if push = '1' and i_push_accepted = '0' then", "if false then"),
    ),
    LCD_REGS.mutant(
        "lcdr_event_loses_to_clear",
        "lcd_regs",
        "",
        14,
        Sub(
            "if i_timeout = '1' then",
            (
                "if i_timeout = '1' and not (i_write = '1' and i_address "
                "= STATUS_ADDRESS) then"
            ),
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_timeout_wrong_bit",
        "lcd_regs",
        "",
        14,
        Sub(
            "if i_data_in(STATUS_TIMEOUT) = '1' then",
            "if i_data_in(STATUS_DROPPED) = '1' then",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_irq_ignores_init",
        "lcd_regs",
        "",
        14,
        Sub("i_fifo_empty and not i_init_busy", "i_fifo_empty"),
    ),
    LCD_REGS.mutant(
        "lcdr_irq_mask_ignored",
        "lcd_regs",
        "",
        14,
        Sub("o_irq <= irq_enable and", "o_irq <= '1' and"),
    ),
    LCD_REGS.mutant(
        "lcdr_rs_always_data",
        "lcd_regs",
        "",
        14,
        Sub(
            "o_push_rs <= '1' when i_address = DATA_ADDRESS else '0';",
            "o_push_rs <= '1';",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_push_any_write",
        "lcd_regs",
        "",
        14,
        Sub(
            (
                "when i_write = '1' and (i_address = COMMAND_ADDRESS or "
                "i_address = DATA_ADDRESS) else"
            ),
            "when i_write = '1' else",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_control_bit_swapped",
        "lcd_regs",
        "",
        14,
        Sub(
            "lcd_on <= i_data_in(CONTROL_LCD_ON);",
            "lcd_on <= i_data_in(CONTROL_BACKLIGHT);",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_lcd_on_reset",
        "lcd_regs",
        "",
        14,
        Sub("lcd_on <= '1';", "lcd_on <= '0';"),
    ),
    LCD_REGS_2.mutant(
        "lcdr_poll_ignores_rw",
        "lcd_regs",
        "-DNORW",
        14,
        ReSub("if has_rw then$", "if true then"),
    ),
    LCD_REGS.mutant(
        "lcdr_busy_ignores_queue",
        "lcd_regs",
        "",
        14,
        Sub(
            "i_phy_busy or i_init_busy or not i_fifo_empty",
            "i_phy_busy or i_init_busy",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_delay_long_address",
        "lcd_regs",
        "",
        14,
        Sub(
            "if i_write = '1' and i_address = DELAY_LONG_ADDRESS then",
            "if i_write = '1' and i_address = DELAY_ADDRESS then",
        ),
    ),
    LCD_REGS.mutant(
        "lcdr_level_dropped",
        "lcd_regs",
        "",
        14,
        Sub(
            "to_unsigned(i_fifo_level, LEVEL_BITS)",
            "to_unsigned(0, LEVEL_BITS)",
        ),
    ),
    LCD_PHY.mutant(
        "lcdp_hold_short",
        "lcd_phy",
        "",
        40,
        Sub(
            "count <= phase_count(hold_cycles);",
            "count <= phase_count(setup_cycles - 1);",
        ),
    ),
    LCD_PHY.mutant(
        "lcdp_oe_stays",
        "lcd_phy",
        "",
        40,
        Sub("oe_reg <= '0';", "oe_reg <= '1';"),
    ),
    LCD_PHY.mutant(
        "lcdp_pulse_short",
        "lcd_phy",
        "",
        40,
        ReSub(
            "count <= phase_count\\(pulse_cycles\\);$",
            "count <= phase_count(hold_cycles);",
        ),
    ),
    LCD_PHY.mutant(
        "lcdp_rs_not_latched",
        "lcd_phy",
        "",
        40,
        Sub("rs_reg <= i_rs;", "rs_reg <= '0';"),
    ),
    LCD_PHY.mutant(
        "lcdp_delay_off_by_one",
        "lcd_phy",
        "",
        40,
        Sub("count <= delay_reg - 1;", "count <= delay_reg;"),
    ),
    LCD_PHY.mutant(
        "lcdp_rw_stays",
        "lcd_phy",
        "",
        40,
        ReSub("rw_reg <= '0';$", "rw_reg <= '1';"),
    ),
    LCD_PHY.mutant(
        "lcdp_no_timeout",
        "lcd_phy",
        "-DBUSY1",
        60,
        Sub(
            "if busy_seen = '1' and poll_left /= 0 then",
            "if busy_seen = '1' then",
        ),
    ),
    LCD_PHY.mutant(
        "lcdp_busy_inverted",
        "lcd_phy",
        "-DBUSY0",
        40,
        Sub("busy_seen <= i_busy_flag;", "busy_seen <= not i_busy_flag;"),
    ),
)
