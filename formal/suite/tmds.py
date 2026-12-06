"""Provas e mutantes de tmds.

Cobre tmds_encoder.
"""

from flow.model import After, Build, Heading, Prover, Step, Sub, Target

TMDSENC = Prover("tmdsenc.v", "tmds_encoder_props.sv")
TMDS_ENCODER = Target(
    "tmds_encoder",
    "tmds_encoder_props.sv",
    ("tmds_consts", "tmds_encoder"),
    (),
    ("disparity:5",),
)

STEPS: tuple[Step, ...] = (
    Heading("tmds_encoder"),
    Build(
        "tmds_encoder",
        "tmdsenc",
        ("tmds_consts", "tmds_encoder"),
        (),
        ("disparity:5",),
    ),
    TMDSENC.prove(
        (
            "a reset gives the control token 00, blanking gives the "
            "token of C1 C0, a data token decodes back to the byte, "
            "and the running disparity is the sum of the tokens "
            "sent, never above 8 in modulus (induction)"
        ),
        3,
        "",
        "tmdsenc_safety",
    ),
    TMDSENC.cover(
        (
            "cover: an inverted and a plain data token, a control "
            "token and the return of the disparity to zero are "
            "reachable"
        ),
        8,
        "-DCOVER",
        "tmdsenc_cover",
    ),
    TMDS_ENCODER.mutant(
        "tmdsenc_xor_flag_flipped",
        "tmds_encoder",
        "",
        6,
        Sub("q_m(PIXEL_BITS) := '1';", "q_m(PIXEL_BITS) := '0';"),
    ),
    TMDS_ENCODER.mutant(
        "tmdsenc_no_inversion",
        "tmds_encoder",
        "",
        6,
        Sub(
            "q_out(7 downto 0) := not q_m(7 downto 0);",
            "q_out(7 downto 0) := q_m(7 downto 0);",
        ),
    ),
    TMDS_ENCODER.mutant(
        "tmdsenc_blank_keeps_disparity",
        "tmds_encoder",
        "",
        6,
        After("elsif i_de = .0. then", "disparity <= 0;", "null;"),
    ),
    TMDS_ENCODER.mutant(
        "tmdsenc_control_swapped",
        "tmds_encoder",
        "",
        6,
        Sub("token <= TOKEN_CTRL_01;", "token <= TOKEN_CTRL_10;"),
    ),
    TMDS_ENCODER.mutant(
        "tmdsenc_count_wrong",
        "tmds_encoder",
        "",
        6,
        Sub("cnt_nx := cnt_nx - 2;", "cnt_nx := cnt_nx;"),
    ),
)
