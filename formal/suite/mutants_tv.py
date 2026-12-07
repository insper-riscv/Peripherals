"""Mutantes de tv.

Cobre tv_regs e tv_capture.
"""

from flow.model import First, Step, Sub, Target
from suite.sets import TV_CAPTURE_GEN

TV_REGS = Target(
    "tv_regs",
    "tv_regs_props.sv",
    ("config_pkg", "tv_consts", "tv_regs"),
    ("-gfb_width=3", "-gfb_height=2"),
)
TV_CAPTURE = Target(
    "tv_capture",
    "tv_capture_props.sv",
    ("tv_consts", "tv_capture"),
    TV_CAPTURE_GEN,
)

STEPS: tuple[Step, ...] = (
    TV_REGS.mutant(
        "tvr_start_when_busy",
        "tv_regs",
        "",
        20,
        Sub(" and busy = '0' then", " then"),
    ),
    TV_REGS.mutant(
        "tvr_config_while_busy",
        "tv_regs",
        "",
        20,
        First("if busy = '0' then", "if true then"),
    ),
    TV_REGS.mutant(
        "tvr_zero_divisor",
        "tv_regs",
        "",
        20,
        Sub("if unsigned(i_data_in(7 downto 0)) = 0 then", "if false then"),
    ),
    TV_REGS.mutant(
        "tvr_w1c_wrong_bit",
        "tv_regs",
        "",
        20,
        Sub(
            ("if i_data_in(STATUS_READY_BIT) = '1' and done_event = '0' then"),
            ("if i_data_in(STATUS_ERROR_BIT) = '1' and done_event = '0' then"),
        ),
    ),
    TV_REGS.mutant(
        "tvr_count_always",
        "tv_regs",
        "",
        20,
        Sub("if i_cap_ok = '1' then", "if true then"),
    ),
    TV_REGS.mutant(
        "tvr_irq_mask_ignored",
        "tv_regs",
        "",
        20,
        Sub(
            (
                "o_irq <= (frame_irq and frame_ready) or (error_irq and "
                "sync_error);"
            ),
            "o_irq <= frame_ready or (error_irq and sync_error);",
        ),
    ),
    TV_REGS.mutant(
        "tvr_pointer_no_wrap",
        "tv_regs",
        "",
        20,
        Sub("if rd_ptr = DEPTH - 1 then", "if rd_ptr = DEPTH then"),
    ),
    TV_REGS.mutant(
        "tvr_pointer_unchecked",
        "tv_regs",
        "",
        20,
        Sub(" and unsigned(i_data_in) < DEPTH then", " then"),
    ),
    TV_REGS.mutant(
        "tvr_done_while_idle",
        "tv_regs",
        "",
        20,
        Sub(
            "done_event <= busy and (i_done_tog xor done_seen);",
            "done_event <= i_done_tog xor done_seen;",
        ),
    ),
    TV_CAPTURE.mutant(
        "tvc_column_unbounded",
        "tv_capture",
        "-DFSEL=0",
        28,
        Sub(" and col < fb_width;", ";"),
    ),
    TV_CAPTURE.mutant(
        "tvc_frame_after_first_field",
        "tv_capture",
        "-DFSEL=0",
        28,
        Sub(
            (
                "elsif (both and second = '1' and i_field = '1') or (not "
                "both and field_wanted = '1') then"
            ),
            "elsif true then",
        ),
    ),
    TV_CAPTURE.mutant(
        "tvc_pixel_while_idle",
        "tv_capture",
        "-DFSEL=0",
        28,
        Sub("if accept then", "if accept or i_pix_valid = '1' then"),
    ),
)
