"""Mutantes de queues_jtag.

Cobre uart_fifo, ir_fifo, ir_regs e jtag_uart.
"""

from flow.model import Step, Sub, Target

UART_FIFO = Target(
    "uart_fifo", "uart_fifo_props.sv", ("uart_fifo",), ("-gdepth=3",)
)
IR_FIFO = Target(
    "ir_fifo",
    "ir_fifo_props.sv",
    ("ir_fifo",),
    ("-gdata_width=8", "-gdepth=3"),
)
IR_REGS = Target(
    "ir_regs",
    "ir_regs_props.sv",
    ("config_pkg", "ir_consts", "ir_fifo", "ir_regs"),
    ("-gfifo_depth=3",),
)
JTAG_UART = Target(
    "jtag_uart",
    "jtag_uart_props.sv",
    ("synchronizer", "config_pkg", "jtag_uart"),
    ("-glog2_depth=2",),
)

STEPS: tuple[Step, ...] = (
    UART_FIFO.mutant(
        "fifo_no_wrap",
        "uart_fifo",
        "",
        14,
        Sub("return 0;", "return pointer;"),
    ),
    UART_FIFO.mutant(
        "fifo_overwrite_when_full",
        "uart_fifo",
        "",
        14,
        Sub("(count < depth or pop_accepted = '1')", "true"),
    ),
    UART_FIFO.mutant(
        "fifo_no_reuse_on_pop",
        "uart_fifo",
        "",
        14,
        Sub("(count < depth or pop_accepted = '1')", "(count < depth)"),
    ),
    UART_FIFO.mutant(
        "fifo_pop_not_counted",
        "uart_fifo",
        "",
        14,
        Sub("count <= count - 1;", "count <= count;"),
    ),
    UART_FIFO.mutant(
        "fifo_push_not_counted",
        "uart_fifo",
        "",
        14,
        Sub("count <= count + 1;", "count <= count;"),
    ),
    UART_FIFO.mutant(
        "fifo_pop_keeps_head",
        "uart_fifo",
        "",
        14,
        Sub(
            "read_pointer <= next_pointer(read_pointer);", "read_pointer <= 0;"
        ),
    ),
    UART_FIFO.mutant(
        "fifo_empty_shows_data",
        "uart_fifo",
        "",
        14,
        Sub("else (others => '0');", "else memory(read_pointer);"),
    ),
    UART_FIFO.mutant(
        "fifo_pop_when_empty",
        "uart_fifo",
        "",
        14,
        Sub("i_pop = '1' and count > 0", "i_pop = '1'"),
    ),
    IR_FIFO.mutant(
        "irfifo_no_wrap",
        "ir_fifo",
        "",
        14,
        Sub("return 0;", "return pointer;"),
    ),
    IR_FIFO.mutant(
        "irfifo_overwrite_when_full",
        "ir_fifo",
        "",
        14,
        Sub(
            ("do_push <= '1' when i_push = '1' and count < depth else '0';"),
            "do_push <= i_push;",
        ),
    ),
    IR_FIFO.mutant(
        "irfifo_flush_ignored",
        "ir_fifo",
        "",
        14,
        Sub("if i_rst = '1' or i_flush = '1' then", "if i_rst = '1' then"),
    ),
    IR_FIFO.mutant(
        "irfifo_refusal_silent",
        "ir_fifo",
        "",
        14,
        Sub(
            ("o_refused <= '1' when i_push = '1' and count = depth else '0';"),
            "o_refused <= '0';",
        ),
    ),
    IR_FIFO.mutant(
        "irfifo_empty_shows_data",
        "ir_fifo",
        "",
        14,
        Sub("else (others => '0');", "else memory(rd_ptr);"),
    ),
    IR_REGS.mutant(
        "irregs_overflow_clear_bit",
        "ir_regs",
        "",
        12,
        Sub(
            "if i_data_in(STAT_OVERFLOW) = '1' then",
            "if i_data_in(STAT_FRAME_ERR) = '1' then",
        ),
    ),
    IR_REGS.mutant(
        "irregs_irq_mask_ignored",
        "ir_regs",
        "",
        12,
        Sub("(frame_ie_r and not empty)", "(not empty)"),
    ),
    IR_REGS.mutant(
        "irregs_flush_wrong_bit",
        "ir_regs",
        "",
        12,
        Sub(
            "flush <= wr_ctrl and i_data_in(CTRL_FLUSH);",
            "flush <= wr_ctrl and i_data_in(CTRL_RAW_IE);",
        ),
    ),
    IR_REGS.mutant(
        "irregs_ext_reset_off",
        "ir_regs",
        "",
        12,
        Sub("ext_en_r <= '1';", "ext_en_r <= '0';"),
    ),
    IR_REGS.mutant(
        "irregs_full_is_empty",
        "ir_regs",
        "",
        12,
        Sub("v(STAT_FULL) := full;", "v(STAT_FULL) := empty;"),
    ),
    IR_REGS.mutant(
        "irregs_error_not_sticky",
        "ir_regs",
        "",
        12,
        Sub("frame_err_r <= '1';", "null;"),
    ),
    IR_REGS.mutant(
        "irregs_overflow_not_set",
        "ir_regs",
        "",
        12,
        Sub("overflow_r <= '1';", "null;"),
    ),
    IR_REGS.mutant(
        "irregs_pop_on_any_read",
        "ir_regs",
        "",
        12,
        Sub(
            (
                "rd_data <= '1' when i_read = '1' and i_address = "
                "ADDR_DATA else '0';"
            ),
            "rd_data <= i_read;",
        ),
    ),
    IR_REGS.mutant(
        "irregs_raw_swapped",
        "ir_regs",
        "",
        12,
        Sub("raw_mark_r <= i_width;", "raw_space_r <= i_width;"),
    ),
    JTAG_UART.mutant(
        "jtagu_tx_empty_inverted",
        "jtag_uart",
        "",
        14,
        Sub(
            "(tx_empty and tx_irq_enable)",
            "((not tx_empty) and tx_irq_enable)",
        ),
    ),
    JTAG_UART.mutant(
        "jtagu_error_mask_ignored",
        "jtag_uart",
        "",
        14,
        Sub("(lost and err_irq_enable)", "lost"),
    ),
    JTAG_UART.mutant(
        "jtagu_control_bit_swapped",
        "jtag_uart",
        "",
        14,
        Sub("tx_irq_enable <= i_wdata(1);", "tx_irq_enable <= i_wdata(2);"),
    ),
    JTAG_UART.mutant(
        "jtagu_lost_stays", "jtag_uart", "", 14, Sub(" lost <= '0';", " null;")
    ),
)
