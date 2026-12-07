"""Provas e mutantes de hdmi_tmds.

Cobre hdmi_tmds_tx.
"""

from flow.model import Build, Heading, Prover, Step, Sub, Target, Write
from suite.sets import HDMI_TMDS_GEN, HDMI_TMDS_SRCS

TMDS_DDR_OUT = """library ieee;
use ieee.std_logic_1164.all;

entity tmds_ddr_out is
    generic (
        width         : positive := 4;
        device_family : string   := "Cyclone 10 LP"
    );
    port (
        i_clk : in    std_logic;
        i_d_h : in    std_logic_vector(width - 1 downto 0);
        i_d_l : in    std_logic_vector(width - 1 downto 0);
        o_q   : out   std_logic_vector(width - 1 downto 0)
    );
end entity tmds_ddr_out;

architecture formal of tmds_ddr_out is

    signal pin : std_logic_vector(width - 1 downto 0) := (others => '0');

begin

    proc_reg : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            pin <= i_d_h;
        end if;

    end process proc_reg;

    o_q <= pin;

end architecture formal;
"""

HDMITMDS = Prover("hdmitmds.v", "hdmi_tmds_tx_props.sv", True)
HDMI_TMDS_TX = Target(
    "hdmi_tmds_tx",
    "hdmi_tmds_tx_props.sv",
    HDMI_TMDS_SRCS,
    HDMI_TMDS_GEN,
    (),
    False,
    True,
)

STEPS: tuple[Step, ...] = (
    Write("tmds_ddr_out_formal.vhd", TMDS_DDR_OUT),
    Heading("hdmi_tmds_tx"),
    Build("hdmi_tmds_tx", "hdmitmds", HDMI_TMDS_SRCS, HDMI_TMDS_GEN),
    HDMITMDS.bmc(
        (
            "status bit 0 is the hot plug pin through the two-stage "
            "synchronizer of the system clock, and the other bits of "
            "the status word are zero without the ADV7513 sequencer "
            "(bounded, free clocks)"
        ),
        12,
        "",
        "hdmitmds_safety",
    ),
    HDMITMDS.cover(
        ("cover: the status word reads the pin as 1 and as 0 after it was 1"),
        12,
        "-DCOVER",
        "hdmitmds_cover",
    ),
    HDMI_TMDS_TX.mutant(
        "hdmitmds_pin_tied",
        "hdmi_tmds_tx",
        "",
        12,
        Sub("i_tx_int => i_hpd,", "i_tx_int => '0',"),
    ),
    HDMI_TMDS_TX.mutant(
        "hdmitmds_pin_inverted",
        "hdmi_tmds_tx",
        "",
        12,
        Sub("int_active_low => false", "int_active_low => true"),
    ),
)
