"""Provas e mutantes de eth.

Cobre eth_crc32, eth_async_fifo, eth_regs e eth_speed.
"""

from flow.model import Build, Heading, Prover, Step, Sub, Target
from suite.sets import ETH_REGS_EXP, ETH_REGS_GEN

ETHCRC = Prover("ethcrc.v", "eth_crc32_props.sv")
ETHFIFO = Prover("ethfifo.v", "eth_async_fifo_props.sv", True)
ETHREGS = Prover("ethregs.v", "eth_regs_props.sv")
ETH_CRC32 = Target(
    "eth_crc32", "eth_crc32_props.sv", ("eth_consts", "eth_crc32")
)
ETH_ASYNC_FIFO = Target(
    "eth_async_fifo",
    "eth_async_fifo_props.sv",
    ("eth_dpram", "eth_async_fifo"),
    ("-gdata_width=3", "-gaddr_bits=2"),
    ("wbin:2", "rbin:2", "wgray:2", "rgray:2"),
    False,
    True,
)
ETH_REGS = Target(
    "eth_regs",
    "eth_regs_props.sv",
    ("eth_consts", "eth_regs"),
    ETH_REGS_GEN,
    ETH_REGS_EXP,
)
ETHSPEED = Prover("ethspeed.v", "eth_speed_props.sv")
ETH_SPEED = Target(
    "eth_speed",
    "eth_speed_props.sv",
    ("eth_consts", "eth_gmii_consts", "eth_speed"),
    ("-gpoll_cycles=3", "-gphy_addr=16"),
    ("mode:1", "learned:1", "state:1"),
)

STEPS: tuple[Step, ...] = (
    Heading("eth_crc32"),
    Build("eth_crc32", "ethcrc", ("eth_consts", "eth_crc32"), ()),
    ETHCRC.prove(
        (
            "the state mirrors an independent non-reflected CRC-32 "
            "model, o_residue_ok is exactly the residue, and the "
            "complement of any state leads to the residue (induction)"
        ),
        2,
        "",
        "ethcrc_safety",
    ),
    ETHCRC.cover(
        (
            "cover: the residue is reached and the register returns "
            "to its initial value"
        ),
        20,
        "-DCOVER",
        "ethcrc_cover",
    ),
    Heading("eth_async_fifo"),
    Build(
        "eth_async_fifo",
        "ethfifo",
        ("eth_dpram", "eth_async_fifo"),
        ("-gdata_width=3", "-gaddr_bits=2"),
        ("wbin:2", "rbin:2", "wgray:2", "rgray:2"),
    ),
    ETHFIFO.bmc(
        (
            "occupancy within 0 and the depth, a write is never "
            "accepted when full nor a read when empty, the pointers "
            "are Gray codes that change one bit per edge (bounded, "
            "free clocks, 4 words)"
        ),
        30,
        "",
        "ethfifo_safety",
    ),
    ETHFIFO.cover(
        ("cover: the queue fills up, holds one word, and empties after use"),
        40,
        "-DCOVER",
        "ethfifo_cover",
    ),
    Heading("eth_regs"),
    Build(
        "eth_regs",
        "ethregs",
        ("eth_consts", "eth_regs"),
        ETH_REGS_GEN,
        ETH_REGS_EXP,
    ),
    ETHREGS.prove(
        (
            "control, mask, pending interrupts, MAC address, length, "
            "pointer and transmitter state follow the ideal model; "
            "the interrupt is pending AND enabled; the start pulse "
            "needs a free transmitter and a non-zero length "
            "(induction)"
        ),
        3,
        "",
        "ethregs_safety",
    ),
    ETHREGS.cover(
        (
            "cover: the interrupt rises, a transmission starts and a "
            "start is refused while busy"
        ),
        12,
        "-DCOVER",
        "ethregs_cover",
    ),
    ETH_CRC32.mutant(
        "ethcrc_poly", "eth_consts", "", 6, Sub('x"EDB88320"', 'x"EDB88321"')
    ),
    ETH_CRC32.mutant(
        "ethcrc_residue",
        "eth_consts",
        "",
        10,
        Sub('x"DEBB20E3"', 'x"DEBB20E4"'),
    ),
    ETH_CRC32.mutant(
        "ethcrc_bit_order",
        "eth_consts",
        "",
        6,
        Sub(
            "feedback := state(0) xor nibble(i);",
            "feedback := state(0) xor nibble(3 - i);",
        ),
    ),
    ETH_CRC32.mutant(
        "ethcrc_clear_ignored",
        "eth_crc32",
        "",
        6,
        Sub("if i_rst = '1' or i_clear = '1' then", "if i_rst = '1' then"),
    ),
    ETH_CRC32.mutant(
        "ethcrc_wide_ignored",
        "eth_crc32",
        "",
        6,
        Sub("when i_wide = '1' else low", "when i_wide = '0' else low"),
    ),
    ETH_CRC32.mutant(
        "ethcrc_wide_low_twice",
        "eth_crc32",
        "",
        6,
        Sub("crc32_nibble(low, i_nibble_hi)", "crc32_nibble(low, i_nibble)"),
    ),
    ETH_CRC32.mutant(
        "ethcrc_wide_order",
        "eth_crc32",
        "",
        6,
        Sub(
            "low <= crc32_nibble(crc, i_nibble);",
            "low <= crc32_nibble(crc, i_nibble_hi);",
        ),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_write_when_full",
        "eth_async_fifo",
        "",
        30,
        Sub("wr_ok <= i_wr_en and not full;", "wr_ok <= i_wr_en;"),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_binary_pointer",
        "eth_async_fifo",
        "",
        30,
        Sub(
            "wgray <= to_gray(wbin_next);",
            "wgray <= std_logic_vector(wbin_next);",
        ),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_never_empty",
        "eth_async_fifo",
        "",
        30,
        Sub("empty <= '1' when rgray = wgray_sync else '0';", "empty <= '0';"),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_full_compare",
        "eth_async_fifo",
        "",
        30,
        Sub(
            ("(not rgray_sync(addr_bits) & not rgray_sync(addr_bits - 1)"),
            "(rgray_sync(addr_bits) & not rgray_sync(addr_bits - 1)",
        ),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_read_when_empty",
        "eth_async_fifo",
        "",
        30,
        Sub("rd_ok <= i_rd_en and not empty;", "rd_ok <= i_rd_en;"),
    ),
    ETH_ASYNC_FIFO.mutant(
        "ethfifo_full_next_never",
        "eth_async_fifo",
        "",
        30,
        Sub("o_full_next <= '1' when", "o_full_next <= '0' when"),
    ),
    ETH_REGS.mutant(
        "ethregs_start_while_busy",
        "eth_regs",
        "",
        8,
        Sub(
            "and not tx_busy and to_sl(tx_len /= 0);",
            "and to_sl(tx_len /= 0);",
        ),
    ),
    ETH_REGS.mutant(
        "ethregs_start_zero_length",
        "eth_regs",
        "",
        8,
        Sub("and not tx_busy and to_sl(tx_len /= 0);", "and not tx_busy;"),
    ),
    ETH_REGS.mutant(
        "ethregs_irq_or_enable",
        "eth_regs",
        "",
        8,
        Sub(
            "(irq_pending & i_phy_int) and (irq_enable",
            "(irq_pending & i_phy_int) or (irq_enable",
        ),
    ),
    ETH_REGS.mutant(
        "ethregs_ctrl_shift",
        "eth_regs",
        "",
        8,
        Sub(
            "ctrl <= i_data_in(6 downto 0);",
            "ctrl <= i_data_in(5 downto 0) & '0';",
        ),
    ),
    ETH_REGS.mutant(
        "ethregs_length_while_busy",
        "eth_regs",
        "",
        8,
        Sub(
            "if wr_tx_len = '1' and tx_busy = '0' then",
            "if wr_tx_len = '1' then",
        ),
    ),
    ETH_REGS.mutant(
        "ethregs_busy_never_set",
        "eth_regs",
        "",
        8,
        Sub("tx_busy <= '1';", "tx_busy <= '0';"),
    ),
    ETH_REGS.mutant(
        "ethregs_error_not_pending",
        "eth_regs",
        "",
        8,
        Sub(
            "irq_pending(IRQ_ERROR) <= '1';", "irq_pending(IRQ_ERROR) <= '0';"
        ),
    ),
    ETH_REGS.mutant(
        "ethregs_reset_ctrl",
        "eth_regs",
        "",
        8,
        Sub('ctrl <= "0000100";', 'ctrl <= "0000000";'),
    ),
    Heading("eth_speed"),
    Build(
        "eth_speed",
        "ethspeed",
        ("eth_consts", "eth_gmii_consts", "eth_speed"),
        ("-gpoll_cycles=3", "-gphy_addr=16"),
        ("mode:1", "learned:1", "state:1"),
    ),
    ETHSPEED.prove(
        (
            "the mode is the data written to SPEED, the speed in use "
            "is the learned one in automatic mode and the forced one "
            "otherwise, the word read is exact, and the poll never "
            "starts with a request of the program (induction)"
        ),
        3,
        "",
        "ethspeed_safety",
    ),
    ETHSPEED.bmc(
        (
            "the learned speed changes only at the end of an "
            "answered read with link and resolved speed, and takes "
            "the bits 15 to 14 (bounded, 14 cycles)"
        ),
        14,
        "-DSEQ",
        "ethspeed_learned",
    ),
    ETHSPEED.cover(
        (
            "cover: a speed is learned, the poll starts and a "
            "request of the program meets the poll"
        ),
        14,
        "-DCOVER",
        "ethspeed_cover",
    ),
    ETH_SPEED.mutant(
        "ethspeed_forced_ignored",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            "speed <= learned when mode = MODE_AUTO else forced;",
            "speed <= learned when mode = MODE_AUTO else learned;",
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_link_ignored",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            "i_mdio_rdata(PHY_STATUS_LINK) = '1'",
            "i_mdio_rdata(PHY_STATUS_RESOLVED) = '1'",
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_reserved_code",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            'i_mdio_rdata(15 downto 14) /= "11"',
            "i_mdio_rdata(PHY_STATUS_RESOLVED) = '1'",
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_start_over_request",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            (
                "o_mdio_start <= '1' when state = S_REQUEST and "
                "i_sw_start = '0' else '0';"
            ),
            "o_mdio_start <= '1' when state = S_REQUEST else '0';",
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_hold_idle",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            "o_mdio_hold <= '0' when state = S_IDLE else '1';",
            "o_mdio_hold <= '0' when state = S_WAIT else '1';",
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_mode_shift",
        "eth_speed",
        "-DSEQ",
        14,
        Sub(
            "mode <= i_data_in(1 downto 0);", "mode <= i_data_in(2 downto 1);"
        ),
    ),
    ETH_SPEED.mutant(
        "ethspeed_wrong_register",
        "eth_gmii_consts",
        "-DSEQ",
        14,
        Sub(
            'PHY_STATUS_REG : std_logic_vector(4 downto 0) := "10001"',
            'PHY_STATUS_REG : std_logic_vector(4 downto 0) := "10000"',
        ),
    ),
)
