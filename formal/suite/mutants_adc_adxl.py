"""Mutantes de adc_adxl.

Cobre adc_sweep, adc128s022, ltc2308 e adxl345.
"""

from flow.model import Step, Sub, Target
from suite.sets import (
    ADXL_GEN_THREE_WIRE_FALSE,
    ADXL_GEN_THREE_WIRE_TRUE,
    LTC_GEN,
)

ADC_SWEEP = Target(
    "adc_sweep",
    "adc_sweep_props.sv",
    ("config_pkg", "adc_sweep"),
    ("-gchannel_latency=1", "-greset_divider=3"),
)
ADC_SWEEP_2 = Target(
    "adc_sweep",
    "adc_sweep_props.sv",
    ("config_pkg", "adc_sweep"),
    ("-gchannel_latency=0", "-greset_divider=3"),
)
ADC128S022 = Target(
    "adc128s022",
    "adc_frame_props.sv",
    ("config_pkg", "spi_master", "adc_sweep", "adc128s022"),
    ("-gclock_hz=2", "-gsclk_hz=1"),
    ("frame_start", "frame_done", "frame_ch:2"),
)
LTC2308 = Target(
    "ltc2308",
    "adc_frame_props.sv",
    ("config_pkg", "spi_master", "adc_sweep", "ltc2308"),
    LTC_GEN,
    ("frame_start", "frame_done", "frame_ch:2"),
)
ADXL345 = Target(
    "adxl345",
    "adxl345_props.sv",
    ("config_pkg", "spi_master", "adxl345"),
    ADXL_GEN_THREE_WIRE_TRUE,
)
ADXL345_2 = Target(
    "adxl345",
    "adxl345_props.sv",
    ("config_pkg", "spi_master", "adxl345"),
    ADXL_GEN_THREE_WIRE_FALSE,
)

STEPS: tuple[Step, ...] = (
    ADC_SWEEP.mutant(
        "sweep_wrong_channel",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub(
            "channels(frame - channel_latency) <= i_frame_data;",
            "channels(frame mod 8) <= i_frame_data;",
        ),
    ),
    ADC_SWEEP.mutant(
        "sweep_short",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("if frame = LAST_FRAME then", "if frame = 7 then"),
    ),
    ADC_SWEEP.mutant(
        "sweep_w1c_ignored",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub(
            "sweep_done <= sweep_done and not i_data_in(1);",
            "sweep_done <= sweep_done;",
        ),
    ),
    ADC_SWEEP.mutant(
        "sweep_irq_mask",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("o_irq <= irq_enable and sweep_done;", "o_irq <= sweep_done;"),
    ),
    ADC_SWEEP.mutant(
        "sweep_never_stops",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("state <= S_IDLE;", "state <= S_ISSUE;"),
    ),
    ADC_SWEEP.mutant(
        "sweep_start_bit",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("i_data_in(2) = '1'", "i_data_in(3) = '1'"),
    ),
    ADC_SWEEP.mutant(
        "sweep_channel_wrap",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("to_unsigned(frame mod 8, 3)", "to_unsigned(frame mod 4, 3)"),
    ),
    ADC_SWEEP.mutant(
        "sweep_valid_missing",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("valid <= '1';", "valid <= '0';"),
    ),
    ADC_SWEEP.mutant(
        "sweep_irq_enable_bit",
        "adc_sweep",
        "-DLAT=1",
        40,
        Sub("irq_enable <= i_data_in(1);", "irq_enable <= i_data_in(2);"),
    ),
    ADC_SWEEP_2.mutant(
        "sweep0_result_shifted",
        "adc_sweep",
        "-DLAT=0",
        40,
        Sub("if frame >= channel_latency then", "if frame >= 1 then"),
    ),
    ADC128S022.mutant(
        "adc128_address_shifted",
        "adc128s022",
        "",
        120,
        Sub(
            'tx_word <= "00" & frame_ch & "00000000000";',
            'tx_word <= "0" & frame_ch & "000000000000";',
        ),
    ),
    ADC128S022.mutant(
        "adc128_cs_never_low",
        "adc128s022",
        "",
        120,
        Sub("cs_n <= '0';", "cs_n <= '1';"),
    ),
    ADC128S022.mutant(
        "adc128_short_word", "adc128s022", "", 120, Sub('"010000"', '"001111"')
    ),
    ADC128S022.mutant(
        "adc128_idle_low",
        "adc128s022",
        "",
        120,
        Sub("i_cpol => '1',", "i_cpol => '0',"),
    ),
    LTC2308.mutant(
        "ltc_config_swapped",
        "ltc2308",
        "-DLTC",
        170,
        Sub(
            "frame_ch(0) & frame_ch(2) & frame_ch(1)",
            "frame_ch(0) & frame_ch(1) & frame_ch(2)",
        ),
    ),
    LTC2308.mutant(
        "ltc_bipolar",
        "ltc2308",
        "-DLTC",
        170,
        Sub('"10" & "000000"', '"00" & "000000"'),
    ),
    LTC2308.mutant(
        "ltc_conversion_short",
        "ltc2308",
        "-DLTC",
        170,
        Sub("if wait_cnt = CONVERSION_CYCLES then", "if wait_cnt = 1 then"),
    ),
    LTC2308.mutant(
        "ltc_convst_long",
        "ltc2308",
        "-DLTC",
        170,
        Sub(
            "if wait_cnt = CONVST_CYCLES then",
            "if wait_cnt = CONVST_CYCLES + 1 then",
        ),
    ),
    LTC2308.mutant(
        "ltc_short_word", "ltc2308", "-DLTC", 170, Sub('"001100"', '"001011"')
    ),
    LTC2308.mutant(
        "ltc_idle_high",
        "ltc2308",
        "-DLTC",
        170,
        Sub("i_cpol => '0',", "i_cpol => '1',"),
    ),
    ADXL345.mutant(
        "adxl_rate_command",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub(
            ('constant CMD_BW_RATE : std_logic_vector(7 downto 0) := x"2C";'),
            ('constant CMD_BW_RATE : std_logic_vector(7 downto 0) := x"2D";'),
        ),
    ),
    ADXL345.mutant(
        "adxl_spi_bit",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub(
            "data_format := '0' & spi_bit & \"00\"",
            "data_format := '0' & '0' & \"00\"",
        ),
    ),
    ADXL345.mutant(
        "adxl_int_enable",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub(
            (
                "constant INT_DATA_READY : std_logic_vector(7 downto 0) "
                ':= x"80";'
            ),
            (
                "constant INT_DATA_READY : std_logic_vector(7 downto 0) "
                ':= x"40";'
            ),
        ),
    ),
    ADXL345.mutant(
        "adxl_power_ctl",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub(
            (
                "constant POWER_MEASURE : std_logic_vector(7 downto 0) "
                ':= x"08";'
            ),
            (
                "constant POWER_MEASURE : std_logic_vector(7 downto 0) "
                ':= x"00";'
            ),
        ),
    ),
    ADXL345.mutant(
        "adxl_read_drives_mosi",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub("spi_drive <= is_write;", "spi_drive <= '1';"),
    ),
    ADXL345.mutant(
        "adxl_rate_nibble",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub('wdata <= "0000" & rate;', 'wdata <= "0001" & rate;'),
    ),
    ADXL345.mutant(
        "adxl_config_short",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub("elsif step = LAST_CONFIG_STEP then", "elsif step = 3 then"),
    ),
    ADXL345.mutant(
        "adxl_cs_gap",
        "adxl345",
        "-DTHREE=1",
        380,
        Sub("if gap_cnt /= CS_HIGH_CYCLES then", "if gap_cnt /= 1 then"),
    ),
    ADXL345_2.mutant(
        "adxl_spi_bit_four_wire",
        "adxl345",
        "-DTHREE=0",
        380,
        Sub("return '0';", "return '1';"),
    ),
)
