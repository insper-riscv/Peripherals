"""Provas e mutantes de i2c.

Cobre i2c_core e i2c_master.
"""

from flow.model import Build, Heading, Prover, ReSub, Step, Sub, Target
from suite.sets import I2C_EXP

I2CCORE = Prover("i2ccore.v", "i2c_core_props.sv")
I2CM = Prover("i2cm.v", "i2c_master_props.sv")
I2C_MASTER = Target(
    "i2c_master",
    "i2c_master_props.sv",
    ("config_pkg", "i2c_consts", "i2c_core", "i2c_master"),
    ("-gclk_freq=100", "-gscl_freq=5"),
    I2C_EXP,
)
I2C_CORE = Target("i2c_core", "i2c_core_props.sv", ("i2c_core",))

STEPS: tuple[Step, ...] = (
    Heading("i2c_core"),
    Build("i2c_core", "i2ccore", ("i2c_core",), ()),
    I2CCORE.bmc(
        (
            "the done pulse lasts one cycle and ends the command; "
            "reset, abort and disabled release both lines; the line "
            "state is idle or SCL held low between commands; no "
            "arbitration loss on lines it alone drives (bounded, 60 "
            "cycles)"
        ),
        60,
        "",
        "i2ccore_safety",
    ),
    I2CCORE.cover(
        (
            "cover: a start and a stop complete a transaction, and a "
            "sent byte gets a NACK"
        ),
        220,
        "-DCOVER",
        "i2ccore_cover",
    ),
    Heading("i2c_master"),
    Build(
        "i2c_master",
        "i2cm",
        ("config_pkg", "i2c_consts", "i2c_core", "i2c_master"),
        ("-gclk_freq=100", "-gscl_freq=5"),
        I2C_EXP,
    ),
    I2CM.bmc(
        (
            "registers, sticky bits, the read of every address, the "
            "interrupt and the released lines follow the model "
            "(bounded, 14 cycles)"
        ),
        14,
        "",
        "i2cm_safety",
    ),
    I2CM.cover(
        (
            "cover: an accepted and a refused command, an error "
            "interrupt and a clear of a sticky bit are reachable"
        ),
        14,
        "-DCOVER",
        "i2cm_cover",
    ),
    I2CM.cover(
        (
            "cover: a command ends, its done interrupt rises and the "
            "status read shows done with busy clear"
        ),
        40,
        "-DCOVER_DONE",
        "i2cm_cover_done",
    ),
    I2C_MASTER.mutant(
        "i2cm_clear_ignored",
        "i2c_master",
        "",
        44,
        Sub(
            "st_done <= st_done and not i_data_in(ST_DONE_BIT);",
            "st_done <= st_done;",
        ),
    ),
    I2C_MASTER.mutant(
        "i2cm_done_mask_ignored",
        "i2c_master",
        "",
        44,
        Sub("(st_done = '1' and irq_done_en = '1')", "(st_done = '1')"),
    ),
    I2C_MASTER.mutant(
        "i2cm_error_mask_ignored",
        "i2c_master",
        "",
        14,
        Sub("and irq_err_en = '1')", ")"),
    ),
    I2C_MASTER.mutant(
        "i2cm_divider_unclamped",
        "i2c_master",
        "",
        14,
        Sub(
            ("divider <= std_logic_vector(to_unsigned(MIN_DIVIDER, 16));"),
            "divider <= i_data_in(15 downto 0);",
        ),
    ),
    I2C_MASTER.mutant(
        "i2cm_reject_not_flagged",
        "i2c_master",
        "",
        14,
        Sub("st_rejected <= '1';", "null;"),
    ),
    I2C_MASTER.mutant(
        "i2cm_busy_hides_done",
        "i2c_master",
        "",
        40,
        Sub("<= core_busy or core_done;", "<= core_busy;"),
    ),
    I2C_MASTER.mutant(
        "i2cm_read_ungated",
        "i2c_master",
        "",
        14,
        Sub("read_word when i_read = '1' else", "read_word when true else"),
    ),
    I2C_MASTER.mutant(
        "i2cm_command_while_busy",
        "i2c_master",
        "",
        14,
        Sub("ctrl_enable = '1' and core_busy = '0'", "ctrl_enable = '1'"),
    ),
    I2C_MASTER.mutant(
        "i2cm_tx_address",
        "i2c_master",
        "",
        14,
        Sub(
            "tx_data <= i_data_in(7 downto 0);",
            "tx_data <= i_data_in(8 downto 1);",
        ),
    ),
    I2C_CORE.mutant(
        "i2ccore_done_stuck",
        "i2c_core",
        "",
        60,
        ReSub("^ done_pulse <= '0';", " null;"),
    ),
    I2C_CORE.mutant(
        "i2ccore_start_not_active",
        "i2c_core",
        "",
        60,
        Sub("bus_active <= '1';", "bus_active <= '0';"),
    ),
    I2C_CORE.mutant(
        "i2ccore_arb_always",
        "i2c_core",
        "",
        60,
        Sub("if i_sda = '0' then", "if i_sda = '1' then"),
    ),
)
