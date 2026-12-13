"""Provas e mutantes de plic.

Cobre plic_gateway, plic_arbiter e plic.
"""

from flow.model import Build, Heading, Prover, ReSub, Step, Sub, Target
from suite.sets import PLIC_ARBITER_GEN, PLIC_EXP, PLIC_GEN, PLIC_SRCS

PLICGW = Prover("plicgw.v", "plic_gateway_props.sv")
PLICARB = Prover("plicarb.v", "plic_arbiter_props.sv")
PLIC = Prover("plic.v", "plic_props.sv")
PLIC_GATEWAY = Target(
    "plic_gateway", "plic_gateway_props.sv", ("plic_gateway",)
)
PLIC_ARBITER = Target(
    "plic_arbiter",
    "plic_arbiter_props.sv",
    ("plic_arbiter",),
    PLIC_ARBITER_GEN,
)
PLIC_2 = Target("plic", "plic_props.sv", PLIC_SRCS, PLIC_GEN, PLIC_EXP)

STEPS: tuple[Step, ...] = (
    Heading("plic_gateway"),
    Build("plic_gateway", "plicgw", ("plic_gateway",), ()),
    PLICGW.bmc(
        (
            "pending follows the ideal gateway: one request per "
            "service, the claim clears it, only the complete unmasks "
            "(bounded, 16 cycles)"
        ),
        16,
        "",
        "plicgw_safety",
    ),
    PLICGW.cover(
        (
            "cover: a request, a claim and a new request after the "
            "complete are reachable"
        ),
        12,
        "-DCOVER",
        "plicgw_cover",
    ),
    Heading("plic_arbiter"),
    Build("plic_arbiter", "plicarb", ("plic_arbiter",), PLIC_ARBITER_GEN),
    PLICARB.prove(
        (
            "o_id is the pending enabled source of highest nonzero "
            "priority, lowest id on a tie, else zero, at any "
            "threshold; o_irq iff one is above the threshold (6 "
            "sources, 3 bits, induction)"
        ),
        2,
        "",
        "plicarb_safety",
    ),
    PLICARB.cover(
        (
            "cover: the first and the last source win, a winner is "
            "masked by the maximum threshold, and a tie goes to the "
            "lowest id"
        ),
        2,
        "-DCOVER",
        "plicarb_cover",
    ),
    Heading("plic"),
    Build("plic", "plic", PLIC_SRCS, PLIC_GEN, PLIC_EXP),
    PLIC.bmc(
        (
            "MEIP exists exactly when a candidate is above the "
            "threshold; claim is the pending enabled source of "
            "highest nonzero priority at any threshold, lowest id on "
            "a tie, else zero; complete unmasks only the id written; "
            "every register reads as the model (bounded, 14 cycles, "
            "4 sources, 2 bits)"
        ),
        14,
        "",
        "plic_safety",
    ),
    PLIC.cover(
        (
            "cover: MEIP rises, the last source is claimed among "
            "all, a masked line stays quiet, a complete re-arms, a "
            "threshold hides a pending source and it is still claimed"
        ),
        14,
        "-DCOVER",
        "plic_cover",
    ),
    PLIC_GATEWAY.mutant(
        "plicgw_no_mask",
        "plic_gateway",
        "",
        16,
        Sub(
            "if i_source = '1' and inflight = '0' then",
            "if i_source = '1' then",
        ),
    ),
    PLIC_GATEWAY.mutant(
        "plicgw_claim_ignored",
        "plic_gateway",
        "",
        16,
        Sub("if i_claim = '1' then", "if false then"),
    ),
    PLIC_GATEWAY.mutant(
        "plicgw_complete_ignored",
        "plic_gateway",
        "",
        16,
        Sub("if i_complete = '1' then", "if false then"),
    ),
    PLIC_GATEWAY.mutant(
        "plicgw_reset_ignored",
        "plic_gateway",
        "",
        16,
        Sub("if i_rst = '1' then", "if false then"),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_tie_highest",
        "plic_arbiter",
        "",
        2,
        Sub("pri > best_pri then", "pri >= best_pri then"),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_threshold_not_strict",
        "plic_arbiter",
        "",
        2,
        Sub(
            "if pri > unsigned(i_threshold) then",
            "if pri >= unsigned(i_threshold) then",
        ),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_enable_ignored",
        "plic_arbiter",
        "",
        2,
        Sub(" or i_enable(n) /= '1'", ""),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_pending_ignored",
        "plic_arbiter",
        "",
        2,
        Sub("i_pending(n) /= '1' or ", ""),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_threshold_ignored",
        "plic_arbiter",
        "",
        2,
        Sub("pri > unsigned(i_threshold)", "pri > 0"),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_threshold_masks_claim",
        "plic_arbiter",
        "",
        2,
        Sub(
            "best_pri := (others => '0');",
            "best_pri := unsigned(i_threshold);",
        ),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_priority_zero_claimed",
        "plic_arbiter",
        "",
        2,
        Sub(
            "if pri > best_pri then",
            "if pri > best_pri or best_id = 0 then",
        ),
    ),
    PLIC_ARBITER.mutant(
        "plicarb_last_wins",
        "plic_arbiter",
        "",
        2,
        Sub(
            "for n in 1 to n_sources loop", "for n in n_sources downto 1 loop"
        ),
    ),
    PLIC_2.mutant(
        "plic_claim_not_clearing",
        "plic",
        "",
        14,
        Sub(
            "claim_hit(n) <= '1' when claim_read",
            "claim_hit(n) <= '0' when claim_read",
        ),
    ),
    PLIC_2.mutant(
        "plic_complete_any_id",
        "plic",
        "",
        14,
        Sub(" and unsigned(i_data_in) = to_unsigned(n, 32) else", " else"),
    ),
    PLIC_2.mutant(
        "plic_complete_ignores_enable",
        "plic",
        "",
        14,
        ReSub(" and enable_reg\\(n\\) = '1'$", ""),
    ),
    PLIC_2.mutant(
        "plic_complete_any_address",
        "plic",
        "",
        14,
        Sub(
            (
                "compl_write <= '1' when i_write = '1' and addr = "
                "ADDR_CLAIM_COMPLETE else"
            ),
            "compl_write <= '1' when i_write = '1' else",
        ),
    ),
    PLIC_2.mutant(
        "plic_claim_any_address",
        "plic",
        "",
        14,
        Sub(
            (
                "claim_read <= '1' when i_read = '1' and addr = "
                "ADDR_CLAIM_COMPLETE else"
            ),
            "claim_read <= '1' when i_read = '1' else",
        ),
    ),
    PLIC_2.mutant(
        "plic_priority_address",
        "plic",
        "",
        14,
        Sub("if addr = n then", "if addr = n + 1 then"),
    ),
    PLIC_2.mutant(
        "plic_pending_reads_enable",
        "plic",
        "",
        14,
        Sub("ADDR_PENDING_BASE + n / 32", "ADDR_ENABLE_BASE + n / 32"),
    ),
    PLIC_2.mutant(
        "plic_meip_constant",
        "plic",
        "",
        14,
        Sub("o_meip <= notify;", "o_meip <= '1';"),
    ),
    PLIC_2.mutant(
        "plic_meip_ignores_threshold",
        "plic",
        "",
        14,
        Sub(
            "o_meip <= notify;",
            "o_meip <= '1' when unsigned(winner_id) /= 0 else '0';",
        ),
    ),
    PLIC_2.mutant(
        "plic_threshold_shifted",
        "plic",
        "",
        14,
        Sub(
            "threshold <= i_data_in(priority_bits - 1 downto 0);",
            "threshold <= i_data_in(priority_bits downto 1);",
        ),
    ),
    PLIC_2.mutant(
        "plic_claim_reads_zero",
        "plic",
        "",
        14,
        Sub(
            "o_data_out(ID_WIDTH - 1 downto 0) <= winner_id;",
            "o_data_out(ID_WIDTH - 1 downto 0) <= (others => '0');",
        ),
    ),
    PLIC_2.mutant(
        "plic_enable_not_reset",
        "plic",
        "",
        14,
        Sub("enable_reg <= (others => '0');", "null;"),
    ),
    PLIC_2.mutant(
        "plic_enable_bit_shifted",
        "plic",
        "",
        14,
        Sub(
            "enable_reg(n) <= i_data_in(n mod 32);",
            "enable_reg(n) <= i_data_in((n + 1) mod 32);",
        ),
    ),
    PLIC_2.mutant(
        "plic_claim_address",
        "plic_consts",
        "",
        14,
        Sub(
            "ADDR_CLAIM_COMPLETE : natural := 16#80001#",
            "ADDR_CLAIM_COMPLETE : natural := 16#80002#",
        ),
    ),
)
