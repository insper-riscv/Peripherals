"""Mutantes de flash_usb.

Cobre flash_controller e usb_bridge.
"""

from flow.model import Step, Sub, Target
from suite.sets import USB_SRCS

FLASH_CONTROLLER = Target(
    "flash_controller",
    "flash_controller_props.sv",
    ("config_pkg", "flash_controller"),
    ("-gpage_bytes=16",),
)
USB_BRIDGE = Target(
    "usb_bridge", "usb_bridge_props.sv", USB_SRCS, (), ("busy",)
)

STEPS: tuple[Step, ...] = (
    FLASH_CONTROLLER.mutant(
        "flashc_ptr_stuck",
        "flash_controller",
        "",
        14,
        Sub("ptr <= ptr + 1;", "ptr <= ptr;"),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_cmd_any_write",
        "flash_controller",
        "",
        14,
        Sub(
            "wr_cmd <= i_write when i_address = REG_CMD else '0';",
            "wr_cmd <= i_write;",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_status_swapped",
        "flash_controller",
        "",
        14,
        Sub("o_data_out(0) <= i_busy;", "o_data_out(0) <= i_wel;"),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_addr_any_write",
        "flash_controller",
        "",
        14,
        Sub(
            "if i_write = '1' and i_address = REG_ADDR then",
            "if i_write = '1' then",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_op_shifted",
        "flash_controller",
        "",
        14,
        Sub(
            "o_cmd_op <= i_data_in(2 downto 0);",
            "o_cmd_op <= i_data_in(3 downto 1);",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_word_misplaced",
        "flash_controller",
        "",
        14,
        Sub(
            "page(to_integer(ptr)) <= i_data_in;",
            "page(to_integer(ptr + 1)) <= i_data_in;",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_read_ungated",
        "flash_controller",
        "",
        14,
        Sub("if i_read = '1' then", "if true then"),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_ptr_write_ignored",
        "flash_controller",
        "",
        14,
        Sub(
            "if i_write = '1' and i_address = REG_BUF_PTR then",
            "if false then",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_done_on_busy_rising",
        "flash_controller",
        "",
        14,
        Sub(
            "ev_done <= busy_prev and not i_busy;",
            "ev_done <= i_busy and not busy_prev;",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_refused_level",
        "flash_controller",
        "",
        14,
        Sub(
            "ev_refused <= (i_refused and not refused_prev)",
            "ev_refused <= i_refused",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_irq_mask_ignored",
        "flash_controller",
        "",
        14,
        Sub(
            (
                "o_irq <= '1' when (irq_status and irq_enable) /= \"00\" "
                "else '0';"
            ),
            "o_irq <= '1' when irq_status /= \"00\" else '0';",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_w1c_clears_all",
        "flash_controller",
        "",
        14,
        Sub(
            "irq_status <= irq_status and not i_data_in(1 downto 0);",
            "irq_status <= (others => '0');",
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_event_loses_to_clear",
        "flash_controller",
        "",
        14,
        Sub(
            " if ev_done = '1' then",
            (
                " if ev_done = '1' and not (i_write = '1' and i_address "
                "= REG_IRQ_STATUS) then"
            ),
        ),
    ),
    FLASH_CONTROLLER.mutant(
        "flashc_status_bit_lost",
        "flash_controller",
        "",
        14,
        Sub(
            "o_data_out(2) <= i_refused or addr_beyond;",
            "o_data_out(2) <= '0';",
        ),
    ),
    USB_BRIDGE.mutant(
        "usb_rst_not_inverted",
        "usb_bridge",
        "",
        14,
        Sub("o_otg_rst_n <= not chip_reset;", "o_otg_rst_n <= chip_reset;"),
    ),
    USB_BRIDGE.mutant(
        "usb_mask_ignored",
        "usb_regs",
        "",
        14,
        Sub("(int_level and irq_mask)", "(int_level)"),
    ),
    USB_BRIDGE.mutant(
        "usb_error_not_set",
        "usb_regs",
        "",
        14,
        Sub("err <= '1';", "err <= '0';"),
    ),
    USB_BRIDGE.mutant(
        "usb_both_strobes",
        "usb_bus_master",
        "",
        14,
        Sub("wr_n <= is_read;", "wr_n <= '0';"),
    ),
    USB_BRIDGE.mutant(
        "usb_oe_on_read",
        "usb_bus_master",
        "",
        14,
        Sub("data_oe <= not i_is_read;", "data_oe <= '1';"),
    ),
)
