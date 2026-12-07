"""Mutantes de sd_spi.

Cobre sd_spi e spi_master.
"""

from flow.model import Step, Sub, Target
from suite.sets import SD_EXP, SD_SPI_GEN, SD_SRCS

SD_SPI = Target("sd_spi", "sd_spi_props.sv", SD_SRCS, SD_SPI_GEN, SD_EXP)
SPI_MASTER = Target(
    "spi_master",
    "spi_master_props.sv",
    ("spi_master",),
    ("-gword_width=4", "-gdivider_width=2"),
)

STEPS: tuple[Step, ...] = (
    SD_SPI.mutant(
        "sdspi_cs_bit",
        "sd_spi",
        "",
        24,
        Sub("cs_assert <= i_data_in(0);", "cs_assert <= i_data_in(1);"),
    ),
    SD_SPI.mutant(
        "sdspi_done_enable_bit",
        "sd_spi",
        "",
        24,
        Sub(
            "done_irq_enable <= i_data_in(3);",
            "done_irq_enable <= i_data_in(4);",
        ),
    ),
    SD_SPI.mutant(
        "sdspi_divider_address",
        "sd_spi",
        "",
        24,
        Sub(
            "if i_write = '1' and i_address = DIVIDER_ADDRESS then",
            "if i_write = '1' and i_address = CONTROL_ADDRESS then",
        ),
    ),
    SD_SPI.mutant(
        "sdspi_done_not_cleared",
        "sd_spi",
        "",
        24,
        Sub(
            "done_flag <= done_flag and not i_data_in(5);",
            "done_flag <= done_flag;",
        ),
    ),
    SD_SPI.mutant(
        "sdspi_rx_valid_inverted",
        "sd_spi",
        "",
        24,
        Sub("value(0) := not rx_fifo_empty;", "value(0) := rx_fifo_empty;"),
    ),
    SD_SPI.mutant(
        "sdspi_busy_ignores_done",
        "sd_spi",
        "",
        24,
        Sub(
            "value(3) := phy_busy or phy_done or not tx_fifo_empty;",
            "value(3) := phy_busy or not tx_fifo_empty;",
        ),
    ),
    SD_SPI.mutant(
        "sdspi_phy_short_byte",
        "spi_master",
        "-DBYTE",
        40,
        Sub("if bits_left = 1 then", "if bits_left = 2 then"),
    ),
    SD_SPI.mutant(
        "sdspi_phy_mosi_low",
        "spi_master",
        "-DBYTE",
        40,
        Sub(
            "tx_shift <= '1' & tx_shift(word_width - 1 downto 1);",
            "tx_shift <= '0' & tx_shift(word_width - 1 downto 1);",
        ),
    ),
    SPI_MASTER.mutant(
        "spim_short_word",
        "spi_master",
        "",
        50,
        Sub("if bits_left = 1 then", "if bits_left = 2 then"),
    ),
    SPI_MASTER.mutant(
        "spim_early_shift",
        "spi_master",
        "",
        50,
        Sub(
            "if cpha = '1' and bits_left /= word_bits then",
            "if cpha = '1' then",
        ),
    ),
    SPI_MASTER.mutant(
        "spim_phase_swapped",
        "spi_master",
        "",
        50,
        Sub("if cpha = '0' then", "if cpha = '1' then"),
    ),
    SPI_MASTER.mutant(
        "spim_idle_sclk",
        "spi_master",
        "",
        50,
        Sub("sclk <= i_cpol;", "sclk <= '0';"),
    ),
    SPI_MASTER.mutant(
        "spim_drive_ignored",
        "spi_master",
        "",
        50,
        Sub("drive <= i_tx_drive;", "drive <= '1';"),
    ),
    SPI_MASTER.mutant(
        "spim_order_swapped",
        "spi_master",
        "",
        50,
        Sub("if lsb_first = '1' then", "if lsb_first = '0' then"),
    ),
    SPI_MASTER.mutant(
        "spim_period",
        "spi_master",
        "",
        50,
        Sub(
            "divider <= unsigned(i_divider);",
            "divider <= unsigned(i_divider) + 1;",
        ),
    ),
    SPI_MASTER.mutant(
        "spim_miso_stuck",
        "spi_master",
        "",
        50,
        Sub("arrived := i_miso & rx_shift", "arrived := '1' & rx_shift"),
    ),
    SPI_MASTER.mutant(
        "spim_mosi_idle_low",
        "spi_master",
        "",
        50,
        Sub("tx_shift <= (others => '1');", "tx_shift <= (others => '0');"),
    ),
)
