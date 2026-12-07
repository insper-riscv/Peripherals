"""Provas e mutantes de adc.

Cobre max10_adc_sequencer.
"""

from flow.model import Build, Heading, Prover, Step, Sub, Target

ADCSEQ = Prover("adcseq.v", "max10_adc_sequencer_props.sv")
MAX10_ADC_SEQUENCER = Target(
    "max10_adc_sequencer",
    "max10_adc_sequencer_props.sv",
    ("max10_adc_consts", "max10_adc_sequencer"),
)

STEPS: tuple[Step, ...] = (
    Heading("max10_adc_sequencer"),
    Build(
        "max10_adc_sequencer",
        "adcseq",
        ("max10_adc_consts", "max10_adc_sequencer"),
        (),
    ),
    ADCSEQ.bmc(
        (
            "busy is the scan of the model; a command is for the "
            "lowest channel still without a sample of the mask taken "
            "at the start, with no other command awaiting its "
            "response, startofpacket on the first and endofpacket on "
            "the last; the command holds until the ready; a sample "
            "comes only from the response of the requested channel "
            "to an accepted command, and every such response is "
            "taken; the end comes with every channel sampled "
            "(bounded, 22 cycles, any ready, response and mask)"
        ),
        22,
        "",
        "adcseq_safety",
    ),
    ADCSEQ.cover(
        (
            "cover: a scan of three channels ends, a response "
            "follows the ready, a wrong response is ignored and a "
            "command waits for its ready"
        ),
        30,
        "-DCOVER",
        "adcseq_cover",
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_eop_never",
        "max10_adc_sequencer",
        "",
        22,
        Sub("'1' when unsigned(rest) = 0", "'1' when unsigned(pending) = 0"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_sop_stuck",
        "max10_adc_sequencer",
        "",
        22,
        Sub("first <= '0';", "null;"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_highest_first",
        "max10_adc_sequencer",
        "",
        22,
        Sub(
            "for i in mask'low to mask'high loop",
            "for i in mask'high downto mask'low loop",
        ),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_channel_kept",
        "max10_adc_sequencer",
        "",
        22,
        Sub("pending(current) <= '0';", "null;"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_any_channel",
        "max10_adc_sequencer",
        "",
        22,
        Sub(" and to_integer(unsigned(i_rsp_channel)) = current", ""),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_response_before_ready",
        "max10_adc_sequencer",
        "",
        22,
        Sub("(state = S_CMD and i_cmd_ready = '1') or", "(state = S_CMD) or"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_done_each_pick",
        "max10_adc_sequencer",
        "",
        22,
        Sub("'1' when state = S_FINISH", "'1' when state = S_PICK"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_skips_response",
        "max10_adc_sequencer",
        "",
        22,
        Sub("state <= S_RSP;", "state <= S_PICK;"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_busy_drops_early",
        "max10_adc_sequencer",
        "",
        22,
        Sub(
            "'0' when state = S_IDLE else '1'",
            "'0' when state = S_IDLE or state = S_FINISH else '1'",
        ),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_mask_not_latched",
        "max10_adc_sequencer",
        "",
        22,
        Sub("lowest_set(pending)", "lowest_set(pending and i_mask)"),
    ),
    MAX10_ADC_SEQUENCER.mutant(
        "adcseq_valid_drops",
        "max10_adc_sequencer",
        "",
        22,
        Sub(
            "'1' when state = S_CMD else '0'",
            "'1' when state = S_CMD and i_cmd_ready = '0' else '0'",
        ),
    ),
)
