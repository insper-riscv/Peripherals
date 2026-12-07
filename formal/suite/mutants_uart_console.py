"""Mutantes de uart_console.

Cobre uart, uart com controle de fluxo e console.
"""

from flow.model import Slurp, Step, Sub, Target
from suite.sets import (
    CONSOLE_GEN_INV,
    CONSOLE_GEN_PINS,
    CONSOLE_SRCS,
    UART_EXP,
    UART_FLOW_EXP,
    UART_FLOW_GEN,
    UART_GEN,
    UART_SRCS,
)

UART = Target("uart", "uart_props.sv", UART_SRCS, UART_GEN, UART_EXP)
UART_2 = Target(
    "uart", "uart_flow_props.sv", UART_SRCS, UART_FLOW_GEN, UART_FLOW_EXP
)
CONSOLE_EQUIV = Target(
    "console_equiv", "console_props.sv", CONSOLE_SRCS, CONSOLE_GEN_INV
)
CONSOLE_EQUIV_2 = Target(
    "console_equiv", "console_props.sv", CONSOLE_SRCS, CONSOLE_GEN_PINS
)
CONSOLE_EQUIV_3 = Target(
    "console_equiv",
    "console_props.sv",
    CONSOLE_SRCS,
    ("-gbackend=jtag", "-glog2_depth=2"),
)

STEPS: tuple[Step, ...] = (
    UART.mutant(
        "uart_overrun_ignored",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("rx_overrun <= '1';", "null;"),
    ),
    UART.mutant(
        "uart_drop_not_flagged",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("tx_dropped <= '1';", "null;"),
    ),
    UART.mutant(
        "uart_w1c_wrong_bit",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("if i_data_in(2) = '1' then", "if i_data_in(3) = '1' then"),
    ),
    UART.mutant(
        "uart_tx_pops_when_busy",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "when phy_tx_busy = '0' and tx_fifo_empty = '0'",
            "when tx_fifo_empty = '0'",
        ),
    ),
    UART.mutant(
        "uart_rx_pops_on_any_read",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "when i_read = '1' and i_address = RX_DATA_ADDRESS",
            "when i_read = '1'",
        ),
    ),
    UART.mutant(
        "uart_irq_mask_ignored",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("((not rx_fifo_empty) and rx_irq_enable)", "(not rx_fifo_empty)"),
    ),
    UART.mutant(
        "uart_irq_tx_empty_inverted",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "or (tx_fifo_empty and tx_irq_enable)",
            "or ((not tx_fifo_empty) and tx_irq_enable)",
        ),
    ),
    UART.mutant(
        "uart_irq_error_ignores_drop",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "((rx_overrun or tx_dropped) and err_irq_enable)",
            "(rx_overrun and err_irq_enable)",
        ),
    ),
    UART.mutant(
        "uart_irq_error_mask_ignored",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "((rx_overrun or tx_dropped) and err_irq_enable)",
            "(rx_overrun or tx_dropped)",
        ),
    ),
    UART.mutant(
        "uart_control_bit_swapped",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "tx_irq_enable <= i_data_in(1);", "tx_irq_enable <= i_data_in(2);"
        ),
    ),
    UART.mutant(
        "uart_status_ready_inverted",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("value(1) := not tx_fifo_full;", "value(1) := tx_fifo_full;"),
    ),
    UART.mutant(
        "uart_idle_ignores_phy",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "value(6) := tx_fifo_empty and not phy_tx_busy;",
            "value(6) := tx_fifo_empty;",
        ),
    ),
    UART.mutant(
        "uart_levels_swapped",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("to_unsigned(rx_fifo_level, 8)", "to_unsigned(tx_fifo_level, 8)"),
    ),
    UART.mutant(
        "uart_tx_stop_low",
        "uartTx",
        "-DTXF -DCFGSET -DS2=1",
        220,
        Sub(
            "dataBuf <= '1' & dataBuf(9 downto 1);",
            "dataBuf <= '0' & dataBuf(9 downto 1);",
        ),
    ),
    UART.mutant(
        "uart_tx_start_high",
        "uartTx",
        "-DTXF",
        200,
        Sub(
            "dataBuf <= parityBit & txData & '0';",
            "dataBuf <= parityBit & txData & '1';",
        ),
    ),
    UART.mutant(
        "uart_tx_short_frame",
        "uartTx",
        "-DTXF",
        200,
        Sub('lastBit <= "1001";', 'lastBit <= "1000";'),
    ),
    UART.mutant(
        "uart_rx_early_sample",
        "uartRx",
        "-DRXF",
        200,
        Sub('count16 = "0111"', 'count16 = "0000"'),
    ),
    UART.mutant(
        "uart_rx_late_sample",
        "uartRx",
        "-DRXF",
        200,
        Sub('count16 = "0111"', 'count16 = "1110"'),
    ),
    UART.mutant(
        "uart_rx_msb_first",
        "uartRx",
        "-DRXF",
        200,
        Sub(
            "dataBuf <= inSync(1) & dataBuf(7 downto 1);",
            "dataBuf <= dataBuf(6 downto 0) & inSync(1);",
        ),
    ),
    UART.mutant(
        "uart_tx_parity_inverted",
        "uartTx",
        "-DTXF -DCFGSET -DPEN=1",
        210,
        Sub("xor cfgParityOdd when", "xor not cfgParityOdd when"),
    ),
    UART.mutant(
        "uart_tx_parity_always_even",
        "uartTx",
        "-DTXF -DCFGSET -DPEN=1 -DPODD=1",
        210,
        Sub("xor cfgParityOdd when", "when"),
    ),
    UART.mutant(
        "uart_tx_stop2_ignored",
        "uartTx",
        "-DTXF -DCFGSET -DS2=1",
        220,
        Sub('lastBit <= "1010";', 'lastBit <= "1001";'),
    ),
    UART.mutant(
        "uart_tx_parity_skipped",
        "uartTx",
        "-DTXF -DCFGSET -DPEN=1",
        210,
        Sub(
            "dataBuf <= parityBit & txData & '0';",
            "dataBuf <= '1' & txData & '0';",
        ),
    ),
    UART.mutant(
        "uart_rx_parity_never_flagged",
        "uartRx",
        "-DRXF -DCFGSET -DPEN=1 -DBADPAR=1",
        240,
        Slurp("parityErr <= dataBuf\\(0\\)[^;]*;", "parityErr <= '0';"),
    ),
    UART.mutant(
        "uart_rx_parity_sense_inverted",
        "uartRx",
        "-DRXF -DCFGSET -DPEN=1 -DPODD=1",
        240,
        Sub("xor inSync(1) xor cfgParityOdd", "xor inSync(1)"),
    ),
    UART.mutant(
        "uart_rx_frame_never_flagged",
        "uartRx",
        "-DRXF -DBADSTOP=1",
        240,
        Sub("frameErr <= '1';", "frameErr <= '0';"),
    ),
    UART.mutant(
        "uart_rx_frame_flagged_on_good_stop",
        "uartRx",
        "-DRXF",
        240,
        Sub("(inSync(1) = '0')) then", "(inSync(1) = '1')) then"),
    ),
    UART.mutant(
        "uart_rx_parity_bit_in_data",
        "uartRx",
        "-DRXF -DCFGSET -DPEN=1",
        240,
        Sub("(unsigned(bitCount) < 8)", "(unsigned(bitCount) < 9)"),
    ),
    UART.mutant(
        "uart_line_irq_mask_ignored",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub(
            "((frame_error or parity_error) and line_irq_enable)",
            "(frame_error or parity_error)",
        ),
    ),
    UART.mutant(
        "uart_frame_w1c_wrong_bit",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("if i_data_in(7) = '1' then", "if i_data_in(6) = '1' then"),
    ),
    UART.mutant(
        "uart_parity_flag_not_sticky",
        "uart",
        "-DREGS -DANYSTATE",
        4,
        Sub("parity_error <= '1';", "parity_error <= '0';"),
    ),
    UART_2.mutant(
        "flow_tx_ignores_cts",
        "uart",
        "",
        14,
        Sub(
            "and tx_fifo_empty = '0' and cts_ok = '1'",
            "and tx_fifo_empty = '0'",
        ),
    ),
    UART_2.mutant(
        "flow_cts_polarity",
        "uart",
        "",
        14,
        Sub("or cts_sync(1) = '0' else", "or cts_sync(1) = '1' else"),
    ),
    UART_2.mutant(
        "flow_cts_ignores_enable",
        "uart",
        "",
        14,
        Sub("or flow_enable = '0' or cts_sync", "or cts_sync"),
    ),
    UART_2.mutant(
        "flow_rts_strict_threshold",
        "uart",
        "",
        14,
        Sub(
            "rx_fifo_level >= to_integer(rts_threshold)",
            "rx_fifo_level > to_integer(rts_threshold)",
        ),
    ),
    UART_2.mutant(
        "flow_rts_ignores_enable",
        "uart",
        "",
        14,
        Sub("if flow_enable = '1' and rx_fifo_level", "if rx_fifo_level"),
    ),
    UART_2.mutant(
        "flow_rts_inverted",
        "uart",
        "",
        14,
        Sub("rts_inactive <= '1';", "rts_inactive <= '0';"),
    ),
    UART_2.mutant(
        "flow_rts_fixed_threshold",
        "uart",
        "",
        14,
        Sub("to_integer(rts_threshold)", "reset_threshold"),
    ),
    UART_2.mutant(
        "flow_enable_not_written",
        "uart",
        "",
        14,
        Sub("flow_enable <= i_data_in(7);", "flow_enable <= '0';"),
    ),
    UART_2.mutant(
        "flow_threshold_wrong_bits",
        "uart",
        "",
        14,
        Sub(
            "rts_threshold <= unsigned(i_data_in(15 downto 8));",
            "rts_threshold <= unsigned(i_data_in(7 downto 0));",
        ),
    ),
    UART_2.mutant(
        "flow_cts_status_inverted",
        "uart",
        "",
        14,
        Sub("value(25) := not cts_sync(1);", "value(25) := cts_sync(1);"),
    ),
    CONSOLE_EQUIV.mutant(
        "console_tx_polarity",
        "console",
        "",
        200,
        Sub(
            "o_tx <= not uart_tx when tx_invert else uart_tx;",
            "o_tx <= uart_tx;",
        ),
    ),
    CONSOLE_EQUIV.mutant(
        "console_rx_polarity",
        "console",
        "",
        200,
        Sub(
            "uart_rx <= not i_rx when rx_invert else i_rx;", "uart_rx <= i_rx;"
        ),
    ),
    CONSOLE_EQUIV_2.mutant(
        "console_address_bits",
        "console",
        "",
        200,
        Sub(
            "i_address => i_addr(1 downto 0),",
            "i_address => i_addr(2 downto 1),",
        ),
    ),
    CONSOLE_EQUIV_2.mutant(
        "console_read_strobe",
        "console",
        "",
        200,
        Sub("i_read => i_re,", "i_read => i_we,"),
    ),
    CONSOLE_EQUIV_3.mutant(
        "console_jtag_write_strobe",
        "console",
        "",
        30,
        Sub("i_we => i_we,", "i_we => i_re,"),
    ),
)
