"""Conjuntos de fontes, generics e sinais repetidos nas provas."""

ADXL_GEN: tuple[str, ...] = (
    "-gclock_hz=20000000",
    "-gsclk_hz=10000000",
    "-gsample_hz=1000000",
    "-gcs_high_ns=150",
)
HDMI_TIMING_GEN: tuple[str, ...] = (
    "-gfb_width=2",
    "-gfb_height=2",
    "-gscale=2",
    "-gh_visible=6",
    "-gh_front_porch=2",
    "-gh_sync=3",
    "-gh_back_porch=4",
    "-gv_visible=5",
    "-gv_front_porch=1",
    "-gv_sync=2",
    "-gv_back_porch=3",
)
HDMI_REGS_GEN: tuple[str, ...] = (
    "-gaddr_width=11",
    "-ginit_entries=4",
    "-gmode_id=4",
    "-gpixel_clock_khz=74250",
)
TIMER_SRCS: tuple[str, ...] = (
    "alu_ge_unsigned",
    "counter_overflow",
    "clock_prescaler",
    "timer_operation_decoder",
    "timer",
)
TIMER_EXP: tuple[str, ...] = (
    "counter:31",
    "top_reg:31",
    "duty_reg:31",
    "prescaler_reg:31",
    "config_reg:3",
    "overflow_status",
    "overflow_prev",
    "tick",
    "pwm_inverted",
)
CLINT_SRCS: tuple[str, ...] = (
    "alu_ge_unsigned",
    "clint_consts",
    "config_pkg",
    "counter64",
    "clint",
)
CLINT_EXP: tuple[str, ...] = (
    "msip",
    "cmp_lo:31",
    "cmp_hi:31",
    "mtime_lo:31",
    "mtime_hi:31",
    "gen_tick_divided_phase:1",
)
GPIO_BLOCK_SRCS: tuple[str, ...] = (
    "config_pkg",
    "gpio_pkg",
    "gpio_operation_decoder",
    "gpio_cell",
    "gpio_group",
    "gpio_pads",
    "gpio",
)
GPIO_A: tuple[str, ...] = (
    "-gpin_count=9",
    "-ggroup_count=3",
    "-gmember_count=7",
    "-ggroup_sizes=000000010000001000000100",
    "-ggroup_members=00000111000001100000010100000011000000100000000100000000",
    "-gpin_dirs=000001001001001000",
    "-gpin_active_low=000110010",
)
GPIO_B: tuple[str, ...] = (
    "-gpin_count=6",
    "-ggroup_count=2",
    "-gmember_count=6",
    "-ggroup_sizes=0000001000000100",
    "-ggroup_members=000001010000010000000000000000010000001000000011",
    "-gpin_dirs=000000000000",
    "-gpin_active_low=000000",
)
DISPLAY_SRCS: tuple[str, ...] = (
    "config_pkg",
    "gpio_pkg",
    "hex_to_seg7",
    "seg_display",
)
DISPLAY_GEN_A: tuple[str, ...] = (
    "-gdigits=8",
    "-ggroup_count=2",
    "-gmember_count=6",
    "-ggroup_sizes=0000001000000100",
    "-ggroup_members=000001100000010100000011000000100000000100000000",
)
DISPLAY_GEN_B: tuple[str, ...] = (
    "-gdigits=6",
    "-ggroup_count=1",
    "-gmember_count=1",
    "-ggroup_sizes=00000001",
    "-ggroup_members=00000001",
)
DISPLAY_GEN_C: tuple[str, ...] = (
    "-gdigits=8",
    "-ggroup_count=2",
    "-gmember_count=6",
    "-ggroup_sizes=0000001000000100",
    "-ggroup_members=000001100000010100000011000000100000000100000000",
    "-ghas_dp=true",
)
DISPLAY_GEN_D: tuple[str, ...] = (
    "-gdigits=6",
    "-ggroup_count=1",
    "-gmember_count=1",
    "-ggroup_sizes=00000001",
    "-ggroup_members=00000001",
    "-ghas_dp=true",
)
UART_SRCS: tuple[str, ...] = (
    "baudGen",
    "uartRx",
    "uartTx",
    "uart2BusTop_pkg",
    "uartTop",
    "uart_fifo",
    "uart",
)
UART_EXP: tuple[str, ...] = (
    "rx_overrun",
    "tx_dropped",
    "rx_irq_enable",
    "tx_irq_enable",
    "err_irq_enable",
    "phy_new_rx_data",
    "phy_tx_busy",
    "phy_new_tx_data",
    "phy_rx_data:7",
    "phy_tx_data:7",
    "rx_fifo_data:7",
    "rx_fifo_level:1",
    "tx_fifo_level:1",
    "frame_error",
    "parity_error",
    "parity_enable",
    "parity_odd",
    "stop_bits_2",
    "line_irq_enable",
    "phy_frame_error",
    "phy_parity_error",
)
UART_GEN: tuple[str, ...] = (
    "-gbaud_freq=0",
    "-gbaud_limit=0",
    "-grx_fifo_depth=3",
    "-gtx_fifo_depth=3",
)
UART_FLOW_EXP: tuple[str, ...] = (
    "flow_enable",
    "rts_inactive",
    "cts_ok",
    "phy_new_tx_data",
    "phy_tx_busy",
    "phy_new_rx_data",
    "rts_threshold:7",
    "cts_sync:1",
    "rx_fifo_level:1",
    "tx_fifo_level:1",
)
UART_FLOW_GEN: tuple[str, ...] = (
    "-gbaud_freq=0",
    "-gbaud_limit=0",
    "-grx_fifo_depth=3",
    "-gtx_fifo_depth=3",
    "-ghas_flow_control=true",
)
SD_SRCS: tuple[str, ...] = (
    "config_pkg",
    "uart_fifo",
    "spi_master",
    "sd_spi_phy",
    "sd_spi",
)
SD_EXP: tuple[str, ...] = (
    "phy_busy",
    "phy_done",
    "tx_fifo_empty",
    "rx_fifo_empty",
    "done_flag",
    "rx_overrun",
    "tx_dropped",
    "cs_assert",
    "divider:15",
)
SD_SPI_GEN: tuple[str, ...] = (
    "-gclock_hz=2",
    "-ginit_sclk_hz=1",
    "-grx_fifo_depth=3",
    "-gtx_fifo_depth=3",
)
LTC_GEN: tuple[str, ...] = (
    "-gclock_hz=20000000",
    "-gsclk_hz=10000000",
    "-gconvst_ns=150",
    "-gconversion_ns=250",
    "-gacquisition_ns=100",
)
CONSOLE_SRCS: tuple[str, ...] = (
    "baudGen",
    "uartRx",
    "uartTx",
    "uart2BusTop_pkg",
    "uartTop",
    "uart_fifo",
    "uart",
    "synchronizer",
    "config_pkg",
    "jtag_uart",
    "console",
    "console_equiv",
)
CONSOLE_GEN_PINS: tuple[str, ...] = (
    "-gbackend=pinos",
    "-gbaud_freq=0",
    "-gbaud_limit=0",
    "-grx_fifo_depth=3",
    "-gtx_fifo_depth=3",
)
CONSOLE_GEN_INV: tuple[str, ...] = (
    "-gbackend=pinos",
    "-gbaud_freq=0",
    "-gbaud_limit=0",
    "-grx_fifo_depth=3",
    "-gtx_fifo_depth=3",
    "-gtx_invert=true",
    "-grx_invert=true",
)
TV_CAPTURE_GEN: tuple[str, ...] = (
    "-gfb_width=3",
    "-gfb_height=2",
    "-gsrc_width=8",
    "-gsrc_height=6",
)
USB_SRCS: tuple[str, ...] = (
    "config_pkg",
    "usb_consts",
    "usb_bus_master",
    "usb_regs",
    "usb_bridge",
)
I2C_EXP: tuple[str, ...] = (
    "ctrl_enable",
    "irq_done_en",
    "irq_err_en",
    "divider:15",
    "tx_data:7",
    "st_done",
    "st_nack",
    "st_arb_lost",
    "st_rejected",
    "core_busy",
    "core_active",
    "core_done",
    "core_nack",
    "core_arb_lost",
    "core_rx:7",
)
AUDIO_SRCS: tuple[str, ...] = (
    "config_pkg",
    "uart_fifo",
    "audio_consts",
    "audio_xck_gen",
    "audio_frame_clocks",
    "audio_i2s_tx",
    "audio_i2s_rx",
    "audio_tone",
    "audio",
)
AUDIO_EXP: tuple[str, ...] = (
    "tx_level:1",
    "rx_level:1",
    "tx_push_ok",
    "tx_pop",
    "tx_underflow",
    "rx_valid",
    "rx_right",
    "rx_space",
)
AUDIO_GEN: tuple[str, ...] = (
    "-gmaster=false",
    "-gtx_fifo_depth=3",
    "-grx_fifo_depth=3",
)
PLIC_ARBITER_GEN: tuple[str, ...] = (
    "-gn_sources=6",
    "-gpriority_bits=3",
    "-gid_width=3",
)
PLIC_SRCS: tuple[str, ...] = (
    "config_pkg",
    "plic_consts",
    "plic_gateway",
    "plic_arbiter",
    "plic",
)
PLIC_EXP: tuple[str, ...] = (
    "pending:3",
    "enable_reg:3",
    "priorities:7",
    "threshold:1",
)
PLIC_GEN: tuple[str, ...] = (
    "-gn_sources=4",
    "-gpriority_bits=2",
    "-gaddr_width=20",
)
LCD_REGS_GEN: tuple[str, ...] = (
    "-gfifo_depth=3",
    "-gdelay_reset=5",
    "-gdelay_long_reset=9",
)
LCD_PHY_GEN: tuple[str, ...] = (
    "-gsetup_cycles=2",
    "-gpulse_cycles=3",
    "-ghold_cycles=2",
    "-gtimeout_cycles=8",
)
ETH_REGS_EXP: tuple[str, ...] = (
    "ctrl:6",
    "irq_enable:4",
    "irq_pending:3",
    "mac_addr:47",
    "tx_len:4",
    "tx_ptr:2",
    "tx_busy",
)
ETH_REGS_GEN: tuple[str, ...] = (
    "-gtx_buffer_addr_bits=2",
    "-grx_buffer_addr_bits=2",
)
HDMI_TIMING_EXP: tuple[str, ...] = (
    "h_cnt:3",
    "v_cnt:3",
    "fb_x:0",
    "x_sub:0",
    "fb_y:0",
    "y_acc:0",
)
HDMI_REGS_EXP: tuple[str, ...] = (
    "irq_en:1",
    "irq_pend:1",
    "vblank_prev",
    "int_prev",
    "seq_start_q",
)
HDMI_INIT_AUDIO_GEN: tuple[str, ...] = (
    "-ginit_table=9803",
    "-gaudio_table=0100AF16",
    "-gauto_start=true",
)
HDMI_AUDIO_SRCS: tuple[str, ...] = (
    "config_pkg",
    "uart_fifo",
    "audio_consts",
    "audio_xck_gen",
    "audio_frame_clocks",
    "audio_i2s_tx",
    "audio_i2s_rx",
    "audio_tone",
    "audio",
    "hdmi_audio",
)
HDMI_AUDIO_GEN_128: tuple[str, ...] = (
    "-gclk_freq=8192000",
    "-gsample_rate=32000",
    "-gmclk_ratio=128",
    "-gword_bits=16",
    "-gtx_fifo_depth=2",
    "-gautostart=true",
)
HDMI_AUDIO_GEN_256: tuple[str, ...] = (
    "-gclk_freq=16384000",
    "-gsample_rate=32000",
    "-gmclk_ratio=256",
    "-gword_bits=16",
    "-gtx_fifo_depth=2",
    "-gautostart=true",
)
HDMI_TMDS_SRCS: tuple[str, ...] = (
    "config_pkg",
    "video_consts",
    "video_timing",
    "video_dpram",
    "video_regs",
    "hdmi_consts",
    "hdmi_i2c_writer",
    "hdmi_init_seq",
    "hdmi_scanout",
    "hdmi_out",
    "hdmi_regs",
    "hdmi_tx",
    "tmds_consts",
    "tmds_encoder",
    "tmds_serializer",
    "tmds_ddr_out",
    "tmds_tx",
    "hdmi_tmds_tx",
)
HDMI_TMDS_GEN: tuple[str, ...] = (
    "-gaddr_width=11",
    "-gfb_width=4",
    "-gfb_height=2",
    "-gscale=2",
    "-gh_visible=10",
    "-gh_front_porch=1",
    "-gh_sync=2",
    "-gh_back_porch=1",
    "-gv_visible=6",
    "-gv_front_porch=1",
    "-gv_sync=1",
    "-gv_back_porch=1",
)
ADXL_GEN_THREE_WIRE_TRUE: tuple[str, ...] = (*ADXL_GEN, "-gthree_wire=true")
ADXL_GEN_THREE_WIRE_FALSE: tuple[str, ...] = (*ADXL_GEN, "-gthree_wire=false")
LCD_REGS_GEN_HAS_RW_FALSE: tuple[str, ...] = (*LCD_REGS_GEN, "-ghas_rw=false")
HDMI_TIMING_GEN_POSITIVE: tuple[str, ...] = (
    *HDMI_TIMING_GEN,
    "-gh_sync_positive=true",
    "-gv_sync_positive=true",
)
HDMI_REGS_GEN_INIT_ENABLE_TRUE: tuple[str, ...] = (
    *HDMI_REGS_GEN,
    "-ginit_enable=true",
)
HDMI_REGS_GEN_INIT_ENABLE_FALSE: tuple[str, ...] = (
    *HDMI_REGS_GEN,
    "-ginit_enable=false",
)
