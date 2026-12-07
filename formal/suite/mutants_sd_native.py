"""Mutantes de sd_native.

Cobre sd_crc7, sd_crc16 e sd_cmd.
"""

from flow.model import Step, Sub, Target

SD_CRC7 = Target("sd_crc7", "sd_crc_props.sv", ("sd_crc7",))
SD_CRC16 = Target("sd_crc16", "sd_crc_props.sv", ("sd_crc16",))
SD_CMD = Target(
    "sd_cmd",
    "sd_cmd_props.sv",
    ("sd_native_pkg", "sd_crc7", "sd_cmd"),
    ("-gncr_clocks=4", "-ggap_clocks=2"),
)

STEPS: tuple[Step, ...] = (
    SD_CRC7.mutant(
        "sdcrc7_poly", "sd_crc7", "", 52, Sub(':= "0001001";', ':= "0001011";')
    ),
    SD_CRC7.mutant(
        "sdcrc7_poly_vec",
        "sd_crc7",
        "-DVEC",
        44,
        Sub(':= "0001001";', ':= "0001101";'),
    ),
    SD_CRC7.mutant(
        "sdcrc7_no_feedback_input",
        "sd_crc7",
        "",
        52,
        Sub("feedback := crc(6) xor i_bit;", "feedback := crc(6);"),
    ),
    SD_CRC7.mutant(
        "sdcrc7_clear_ignored",
        "sd_crc7",
        "",
        52,
        Sub("if i_rst = '1' or i_clear = '1' then", "if i_rst = '1' then"),
    ),
    SD_CRC7.mutant(
        "sdcrc7_enable_ignored",
        "sd_crc7",
        "",
        52,
        Sub("elsif i_enable = '1' then", "elsif true then"),
    ),
    SD_CRC7.mutant(
        "sdcrc7_shift_right",
        "sd_crc7",
        "-DRESIDUE",
        56,
        Sub("crc <= crc(5 downto 0) & '0';", "crc <= '0' & crc(6 downto 1);"),
    ),
    SD_CRC16.mutant(
        "sdcrc16_poly",
        "sd_crc16",
        "-DCRC16",
        52,
        Sub(':= "0001000000100001";', ':= "0001000000100011";'),
    ),
    SD_CRC16.mutant(
        "sdcrc16_poly_vec",
        "sd_crc16",
        "-DCRC16 -DVEC",
        76,
        Sub(':= "0001000000100001";', ':= "0001000000100101";'),
    ),
    SD_CRC16.mutant(
        "sdcrc16_no_feedback_input",
        "sd_crc16",
        "-DCRC16",
        52,
        Sub("feedback := crc(15) xor i_bit;", "feedback := crc(15);"),
    ),
    SD_CRC16.mutant(
        "sdcrc16_clear_ignored",
        "sd_crc16",
        "-DCRC16",
        52,
        Sub("if i_rst = '1' or i_clear = '1' then", "if i_rst = '1' then"),
    ),
    SD_CRC16.mutant(
        "sdcrc16_enable_ignored",
        "sd_crc16",
        "-DCRC16",
        52,
        Sub("elsif i_enable = '1' then", "elsif true then"),
    ),
    SD_CRC16.mutant(
        "sdcrc16_shift_right",
        "sd_crc16",
        "-DCRC16 -DRESIDUE",
        70,
        Sub(
            "crc <= crc(14 downto 0) & '0';", "crc <= '0' & crc(15 downto 1);"
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_end_bit_low",
        "sd_cmd",
        "-DFAST",
        106,
        Sub("state <= S_SEND_END;", "state <= S_SEND_END; cmd_out <= '0';"),
    ),
    SD_CMD.mutant(
        "sdcmd_crc_bit_order",
        "sd_cmd",
        "-DFAST",
        106,
        Sub(
            "cmd_out <= crc_value(CMD_LAST_POS - 1 - pos);",
            "cmd_out <= crc_value(pos - CMD_HEADER_BITS);",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_short_header",
        "sd_cmd",
        "-DFAST",
        106,
        Sub(
            "if pos < CMD_HEADER_BITS then",
            "if pos < CMD_HEADER_BITS - 1 then",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_crc_wrong_bit",
        "sd_cmd",
        "-DFAST",
        106,
        Sub(
            "crc_bit <= frame(CMD_HEADER_BITS - 1);",
            "crc_bit <= frame(CMD_HEADER_BITS - 2);",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_launch_on_rise",
        "sd_cmd",
        "-DFAST",
        106,
        Sub("if i_fall = '1' then", "if i_rise = '1' then"),
    ),
    SD_CMD.mutant(
        "sdcmd_timeout_late",
        "sd_cmd",
        "-DTIMEOUT",
        124,
        Sub(
            "elsif wait_cnt = ncr_clocks - 1 then",
            "elsif wait_cnt = ncr_clocks then",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_gap_short",
        "sd_cmd",
        "-DTIMEOUT",
        124,
        Sub(
            "if wait_cnt = gap_clocks - 1 then",
            "if wait_cnt = gap_clocks - 2 then",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_crc_check_inverted",
        "sd_cmd",
        "-DFAST -DRESP",
        208,
        Sub("and rx_crc /= crc_value then", "and rx_crc = crc_value then"),
    ),
    SD_CMD.mutant(
        "sdcmd_index_check_off",
        "sd_cmd",
        "-DFAST -DRESP -DBADIDX",
        208,
        Sub(
            (
                "if response_r = RSP_SHORT and rsp_shift(37 downto 32) "
                "/= index_r then"
            ),
            (
                "if response_r = RSP_NONE and rsp_shift(37 downto 32) /= "
                "index_r then"
            ),
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_body_first_late",
        "sd_cmd",
        "-DFAST -DRESP",
        208,
        Sub(
            "if pos >= body_first and pos <= body_last then",
            "if pos > body_first and pos <= body_last then",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_crc_range_short",
        "sd_cmd",
        "-DFAST -DRESP",
        208,
        Sub(
            "bit_cnt <= SHORT_HEAD_LAST then", "bit_cnt < SHORT_HEAD_LAST then"
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_rx_crc_range",
        "sd_cmd",
        "-DFAST -DRESP",
        208,
        Sub(
            "if pos > body_last and pos <= crc_last then",
            "if pos > body_last + 1 and pos <= crc_last then",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_end_check_off",
        "sd_cmd",
        "-DFAST -DRESP -DBADEND",
        208,
        Sub("if i_cmd /= '1' then", "if i_cmd /= '1' and false then"),
    ),
    SD_CMD.mutant(
        "sdcmd_ok_on_error",
        "sd_cmd",
        "-DFAST -DRESP -DBADCRC",
        208,
        Sub(
            "resp_ok <= not (crc_bad or index_bad or frame_bad);",
            "resp_ok <= '1';",
        ),
    ),
    SD_CMD.mutant(
        "sdcmd_busy_polarity",
        "sd_cmd",
        "-DFAST -DRESP -DBUSY",
        216,
        Sub("if i_dat0 = '1' then", "if i_dat0 = '0' then"),
    ),
    SD_CMD.mutant(
        "sdcmd_abort_ignored",
        "sd_cmd",
        "-DABORT",
        24,
        Sub("if i_rst = '1' or i_abort = '1' then", "if i_rst = '1' then"),
    ),
)
