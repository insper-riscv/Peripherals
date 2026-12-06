"""Visões tipadas dos projetos sob teste.

O handle que o cocotb passa a um teste resolve seus sinais pelo nome em
tempo de execução, então um verificador de tipos só enxerga um objeto
sem tipo. Estes protocolos declaram os sinais que cada testbench expõe.
"""

from typing import Protocol

from cocotb.handle import LogicArrayObject, LogicObject


class ClockedDut(Protocol):
    """Um projeto com clock."""

    i_clk: LogicObject


class ResettableDut(ClockedDut, Protocol):
    """Um projeto com clock e reset síncrono."""

    i_rst: LogicObject


class BusDut(ResettableDut, Protocol):
    """Sinais de qualquer periférico no barramento de memória."""

    i_write: LogicObject
    i_read: LogicObject
    i_address: LogicArrayObject
    i_data_in: LogicArrayObject
    o_data_out: LogicArrayObject


class IrqDut(BusDut, Protocol):
    """Um periférico de barramento com saída de interrupção."""

    o_irq: LogicObject


class ClintDut(BusDut, Protocol):
    """Sinais do CLINT."""

    o_irq_timer: LogicObject
    o_irq_software: LogicObject
    o_mtime: LogicArrayObject


class PlicDut(BusDut, Protocol):
    """Sinais do PLIC."""

    i_sources: LogicArrayObject
    o_meip: LogicObject


class PlicGatewayDut(ResettableDut, Protocol):
    """Sinais do gateway de uma fonte do PLIC."""

    i_source: LogicObject
    i_claim: LogicObject
    i_complete: LogicObject
    o_pending: LogicObject


class PlicArbiterDut(Protocol):
    """Sinais do árbitro do PLIC."""

    i_pending: LogicArrayObject
    i_enable: LogicArrayObject
    i_priorities: LogicArrayObject
    i_threshold: LogicArrayObject
    o_id: LogicArrayObject
    o_valid: LogicObject


class GpioGroupDut(IrqDut, Protocol):
    """Sinais de um grupo de GPIO, que não toca nos pads."""

    i_pins: LogicArrayObject
    o_pins_drv: LogicArrayObject
    o_pins_en: LogicArrayObject


class GpioDut(IrqDut, Protocol):
    """Sinais do testbench do GPIO."""

    i_pin_drive: LogicArrayObject
    i_pin_drive_en: LogicArrayObject
    o_pins: LogicArrayObject


class TimerDut(IrqDut, Protocol):
    """Sinais do TIMER."""

    o_pwm: LogicObject
    counter: LogicArrayObject


class UartDut(IrqDut, Protocol):
    """Sinais da UART."""

    i_uart_rx: LogicObject
    o_uart_tx: LogicObject
    phy_new_rx_data: LogicObject


class UartFifoDut(Protocol):
    """Sinais da FIFO síncrona usada pela UART serial."""

    i_clk: LogicObject
    i_rst: LogicObject
    i_push: LogicObject
    i_push_data: LogicArrayObject
    i_pop: LogicObject
    o_pop_data: LogicArrayObject
    o_push_accepted: LogicObject
    o_pop_accepted: LogicObject
    o_full: LogicObject
    o_empty: LogicObject
    o_level: LogicArrayObject


class DecoderDut(Protocol):
    """Entradas compartilhadas pelos decodificadores de operação."""

    i_address: LogicArrayObject
    i_write: LogicObject
    i_read: LogicObject
    o_wr_en: LogicArrayObject
    o_rd_sel: LogicArrayObject


class GpioDecoderDut(DecoderDut, Protocol):
    """Sinais do decodificador de operações do GPIO."""

    o_wr_op: LogicArrayObject
    o_rd_level: LogicObject


class TimerDecoderDut(DecoderDut, Protocol):
    """Sinais do decodificador de operações do TIMER."""

    o_cnt_sel: LogicObject


class ComparatorDut(Protocol):
    """Operandos dos comparadores sem sinal."""

    i_source_1: LogicArrayObject
    o_ge: LogicObject


class AluGeDut(ComparatorDut, Protocol):
    """Sinais do comparador maior-ou-igual da ALU."""

    i_source_2: LogicArrayObject


class CounterOverflowDut(Protocol):
    """Sinais da unidade de overflow do contador."""

    i_counter_value: LogicArrayObject
    i_top_value: LogicArrayObject
    o_overflow: LogicObject


class PrescalerDut(ResettableDut, Protocol):
    """Sinais do prescaler de clock."""

    i_prescaler_in: LogicArrayObject
    o_tick: LogicObject


class GpioCellDut(ResettableDut, Protocol):
    """Sinais do testbench da célula de GPIO."""

    i_data_in: LogicObject
    o_data_out: LogicArrayObject
    i_wr_signals: LogicArrayObject
    i_wr_op: LogicArrayObject
    i_pin_drive: LogicObject
    i_pin_drive_en: LogicObject
    o_pin: LogicObject


class Seg7Dut(Protocol):
    """Sinais do decodificador de dígito hexadecimal."""

    i_digit: LogicArrayObject
    o_seg: LogicArrayObject


class JtagDut(Protocol):
    """Sinais de varredura de um projeto atrás de um Virtual JTAG."""

    i_tck: LogicObject
    i_ir_in: LogicArrayObject
    i_state_cdr: LogicObject
    i_state_sdr: LogicObject
    i_state_udr: LogicObject
    i_state_uir: LogicObject


class JtagScanDut(JtagDut, Protocol):
    """Pinos de dados seriais de uma varredura Virtual JTAG."""

    i_tdi: LogicObject
    o_tdo: LogicObject


class JtagUartDut(JtagDut, ResettableDut, Protocol):
    """Sinais da UART sobre JTAG."""

    i_addr: LogicArrayObject
    i_wdata: LogicArrayObject
    i_we: LogicObject
    i_re: LogicObject
    o_rdata: LogicArrayObject
    o_irq: LogicObject
    i_tdi: LogicObject
    o_tdo: LogicObject


class ConsolePinsDut(ResettableDut, Protocol):
    """Sinais do console com o backend de pinos."""

    i_rx: LogicObject
    o_tx: LogicObject
    i_addr: LogicArrayObject
    i_wdata: LogicArrayObject
    i_we: LogicObject
    i_re: LogicObject
    o_rdata: LogicArrayObject
    o_irq: LogicObject


class FlashControllerDut(BusDut, Protocol):
    """Sinais do controlador de FLASH."""

    o_irq: LogicObject
    o_cmd_valid: LogicObject
    o_cmd_op: LogicArrayObject
    o_cmd_addr: LogicArrayObject
    i_busy: LogicObject
    i_wel: LogicObject
    i_refused: LogicObject
    i_buf_idx: LogicArrayObject
    o_buf_data: LogicArrayObject


class Ps2HostTbDut(ClockedDut, Protocol):
    """Sinais comuns do testbench de dois canais ps2_host."""

    i_rst_n: LogicObject


class Ps2FilterDut(ClockedDut, Protocol):
    """Sinais do filtro de glitch de uma linha PS/2."""

    i_rst_n: LogicObject
    i_d: LogicObject
    o_d: LogicObject


class Ps2KeyboardTbDut(IrqDut, Protocol):
    """Sinais do testbench do teclado PS/2."""

    i_dev_clk_low0: LogicObject
    i_dev_dat_low0: LogicObject
    o_clk0: LogicObject
    o_dat0: LogicObject


class ByteHostDut(ResettableDut, Protocol):
    """Interface de bytes do ps2_host, vista do lado do mouse."""

    i_rx_data: LogicArrayObject
    i_rx_valid: LogicObject
    i_rx_error: LogicObject
    o_tx_data: LogicArrayObject
    o_tx_valid: LogicObject
    i_tx_ready: LogicObject


class AxisAccumulatorDut(ResettableDut, Protocol):
    """Sinais do acumulador saturado de um eixo do mouse."""

    i_clear: LogicObject
    i_add_valid: LogicObject
    i_delta: LogicArrayObject
    o_value: LogicArrayObject
    o_saturated: LogicObject


class MouseDut(IrqDut, ByteHostDut, Protocol):
    """Sinais do mouse PS/2, no barramento e na interface de bytes."""


class MouseDecoderDut(ByteHostDut, Protocol):
    """Sinais do decodificador de protocolo do mouse PS/2."""

    i_restart: LogicObject
    o_streaming: LogicObject
    o_packet_valid: LogicObject
    o_buttons: LogicArrayObject
    o_dx: LogicArrayObject
    o_dy: LogicArrayObject
    o_overflow: LogicObject
    o_error: LogicObject


class MouseOperationDecoderDut(Protocol):
    """Sinais do decodificador de operações do mouse PS/2."""

    i_address: LogicArrayObject
    i_write: LogicObject
    i_read: LogicObject
    o_rd_sel: LogicArrayObject
    o_status_read: LogicObject
    o_dx_read: LogicObject
    o_dy_read: LogicObject
    o_control_write: LogicObject


class Ps2CableTbDut(ResettableDut, Protocol):
    """Sinais comuns do testbench do cabo Y, com teclado e mouse."""


class SdSpiDut(IrqDut, Protocol):
    """Sinais do controlador de cartão SD em modo SPI."""

    o_sd_sclk: LogicObject
    o_sd_mosi: LogicObject
    i_sd_miso: LogicObject
    o_sd_cs_n: LogicObject


class SdSpiPhyDut(ResettableDut, Protocol):
    """Sinais do mestre SPI de um byte do controlador SD."""

    i_divider: LogicArrayObject
    i_start: LogicObject
    i_tx_data: LogicArrayObject
    o_busy: LogicObject
    o_done: LogicObject
    o_rx_data: LogicArrayObject
    o_sclk: LogicObject
    o_mosi: LogicObject
    i_miso: LogicObject


class IrDut(IrqDut, Protocol):
    """Sinais do receptor infravermelho."""

    i_irda_rxd: LogicObject


class LcdDut(IrqDut, Protocol):
    """Sinais do controlador de LCD."""

    i_lcd_data: LogicArrayObject
    o_lcd_data: LogicArrayObject
    o_lcd_data_oe: LogicObject
    o_lcd_rs: LogicObject
    o_lcd_rw: LogicObject
    o_lcd_en: LogicObject
    o_lcd_on: LogicObject
    o_lcd_blon: LogicObject


class LcdRegsDut(BusDut, Protocol):
    """Sinais dos registradores do LCD."""

    o_irq: LogicObject
    o_push: LogicObject
    o_push_rs: LogicObject
    o_push_data: LogicArrayObject
    i_push_accepted: LogicObject
    i_fifo_full: LogicObject
    i_fifo_empty: LogicObject
    i_fifo_level: LogicArrayObject
    i_phy_busy: LogicObject
    i_init_busy: LogicObject
    i_timeout: LogicObject
    o_poll_enable: LogicObject
    o_delay: LogicArrayObject
    o_delay_long: LogicArrayObject
    o_lcd_on: LogicObject
    o_lcd_blon: LogicObject


class LcdPhyDut(ResettableDut, Protocol):
    """Sinais da camada física do LCD."""

    i_start: LogicObject
    i_rs: LogicObject
    i_data: LogicArrayObject
    i_poll: LogicObject
    i_delay: LogicArrayObject
    i_busy_flag: LogicObject
    o_ready: LogicObject
    o_timeout: LogicObject
    o_lcd_rs: LogicObject
    o_lcd_rw: LogicObject
    o_lcd_en: LogicObject
    o_lcd_data: LogicArrayObject
    o_lcd_data_oe: LogicObject


class LcdInitDut(ResettableDut, Protocol):
    """Sinais da sequência de inicialização do LCD."""

    i_phy_ready: LogicObject
    o_start: LogicObject
    o_data: LogicArrayObject
    o_delay: LogicArrayObject
    o_busy: LogicObject


class I2cDut(IrqDut, Protocol):
    """Sinais do testbench do mestre I2C."""

    i_slave_scl_low: LogicObject
    i_slave_sda_low: LogicObject
    o_scl: LogicObject
    o_sda: LogicObject


class I2cCoreDut(ResettableDut, Protocol):
    """Sinais da máquina de estados de linha do mestre I2C."""

    i_enable: LogicObject
    i_abort: LogicObject
    i_divider: LogicArrayObject
    i_cmd_valid: LogicObject
    i_cmd_start: LogicObject
    i_cmd_stop: LogicObject
    i_cmd_read: LogicObject
    i_cmd_write: LogicObject
    i_cmd_nack: LogicObject
    i_tx_data: LogicArrayObject
    i_scl: LogicObject
    i_sda: LogicObject
    o_busy: LogicObject
    o_bus_active: LogicObject
    o_done: LogicObject
    o_nack: LogicObject
    o_arb_lost: LogicObject
    o_rx_data: LogicArrayObject
    o_scl_low: LogicObject
    o_sda_low: LogicObject


class AudioDut(IrqDut, Protocol):
    """Sinais do periférico de áudio I2S."""

    o_xck: LogicObject
    i_bclk: LogicObject
    o_bclk: LogicObject
    o_bclk_oe: LogicObject
    i_adclrck: LogicObject
    o_adclrck: LogicObject
    i_daclrck: LogicObject
    o_daclrck: LogicObject
    i_adcdat: LogicObject
    o_dacdat: LogicObject


class AudioXckGenDut(ResettableDut, Protocol):
    """Sinais do gerador do clock mestre do áudio."""

    i_enable: LogicObject
    i_step: LogicArrayObject
    i_mod: LogicArrayObject
    o_xck: LogicObject
    o_edge: LogicObject


class AudioFrameClocksDut(ResettableDut, Protocol):
    """Sinais dos clocks de bit e de canal do áudio."""

    i_enable: LogicObject
    i_xck_edge: LogicObject
    i_bclk_div: LogicArrayObject
    i_slot_bits: LogicArrayObject
    o_bclk: LogicObject
    o_lrck: LogicObject


class AudioToneDut(ResettableDut, Protocol):
    """Sinais do gerador de tom do áudio."""

    i_enable: LogicObject
    i_half: LogicArrayObject
    i_advance: LogicObject
    o_level: LogicObject


class AudioTxDut(ResettableDut, Protocol):
    """Sinais do serializador I2S de reprodução."""

    i_enable: LogicObject
    i_bclk: LogicObject
    i_lrck: LogicObject
    i_available: LogicObject
    i_data: LogicArrayObject
    o_load: LogicObject
    o_right_slot: LogicObject
    o_underflow: LogicObject
    o_sdata: LogicObject


class AudioRxDut(ResettableDut, Protocol):
    """Sinais do desserializador I2S de gravação."""

    i_enable: LogicObject
    i_word_bits: LogicArrayObject
    i_bclk: LogicObject
    i_lrck: LogicObject
    i_sdata: LogicObject
    o_valid: LogicObject
    o_right: LogicObject
    o_word: LogicArrayObject


class TvDut(IrqDut, Protocol):
    """Sinais do periférico de captura de TV."""

    i_td_clk27: LogicObject
    i_td_data: LogicArrayObject
    o_td_reset_n: LogicObject


class TvRxDut(ResettableDut, Protocol):
    """Sinais do receptor BT.656 da captura de TV."""

    i_data: LogicArrayObject
    o_line_start: LogicObject
    o_field_start: LogicObject
    o_field_end: LogicObject
    o_error: LogicObject
    o_field: LogicObject
    o_present: LogicObject
    o_pix_valid: LogicObject
    o_y: LogicArrayObject
    o_cb: LogicArrayObject
    o_cr: LogicArrayObject


class TvColorDut(ClockedDut, Protocol):
    """Sinais da conversão de cor da captura de TV."""

    i_we: LogicObject
    i_index: LogicArrayObject
    i_format: LogicObject
    i_y: LogicArrayObject
    i_cb: LogicArrayObject
    i_cr: LogicArrayObject
    o_we: LogicArrayObject
    o_waddr: LogicArrayObject
    o_wdata: LogicArrayObject


class TvRegsDut(IrqDut, Protocol):
    """Sinais do bloco de registradores da captura de TV."""

    i_present: LogicObject
    i_done_tog: LogicObject
    i_cap_ok: LogicObject
    i_err_tog: LogicObject
    i_rd_data: LogicArrayObject
    o_start_tog: LogicObject
    o_x_div: LogicArrayObject
    o_y_div: LogicArrayObject
    o_field_sel: LogicArrayObject
    o_format: LogicObject
    o_decoder_run: LogicObject
    o_rd_addr: LogicArrayObject


class TvCaptureDut(ResettableDut, Protocol):
    """Sinais do controle de captura da captura de TV."""

    i_start: LogicObject
    i_x_div: LogicArrayObject
    i_y_div: LogicArrayObject
    i_field_sel: LogicArrayObject
    i_format: LogicObject
    i_line_start: LogicObject
    i_field_start: LogicObject
    i_field_end: LogicObject
    i_field: LogicObject
    i_present: LogicObject
    i_pix_valid: LogicObject
    i_y: LogicArrayObject
    i_cb: LogicArrayObject
    i_cr: LogicArrayObject
    o_busy: LogicObject
    o_done: LogicObject
    o_ok: LogicObject
    o_we: LogicObject
    o_index: LogicArrayObject
    o_format: LogicObject
    o_y: LogicArrayObject


class Max10AdcDut(IrqDut, Protocol):
    """Sinais do testbench do periférico ADC MAX 10."""

    i_analog: LogicArrayObject
    o_cmd_valid: LogicObject
    o_cmd_channel: LogicArrayObject
    o_cmd_sop: LogicObject
    o_cmd_eop: LogicObject
    o_cmd_ready: LogicObject


class Max10AdcSequencerDut(ResettableDut, Protocol):
    """Sinais do sequenciador do periférico ADC MAX 10."""

    i_start: LogicObject
    i_mask: LogicArrayObject
    o_cmd_valid: LogicObject
    o_cmd_channel: LogicArrayObject
    o_cmd_sop: LogicObject
    o_cmd_eop: LogicObject
    i_cmd_ready: LogicObject
    i_rsp_valid: LogicObject
    i_rsp_channel: LogicArrayObject
    i_rsp_data: LogicArrayObject
    o_busy: LogicObject
    o_done: LogicObject
    o_sample_valid: LogicObject
    o_sample_channel: LogicArrayObject
    o_sample_data: LogicArrayObject


class UartFlowDut(UartDut, Protocol):
    """Sinais da UART com as linhas RTS e CTS."""

    i_uart_cts: LogicObject
    o_uart_rts: LogicObject


class SdNativeDut(IrqDut, Protocol):
    """Sinais do controlador de cartão SD em modo nativo."""

    o_sd_clk: LogicObject
    o_sd_cmd: LogicObject
    o_sd_cmd_oe: LogicObject
    i_sd_cmd: LogicObject
    o_sd_dat: LogicArrayObject
    o_sd_dat_oe: LogicArrayObject
    i_sd_dat: LogicArrayObject


class SdCrcDut(ResettableDut, Protocol):
    """Sinais de um registrador CRC serial do controlador SD."""

    i_clear: LogicObject
    i_enable: LogicObject
    i_bit: LogicObject
    o_crc: LogicArrayObject


class SdClockGenDut(ResettableDut, Protocol):
    """Sinais do gerador de clock do cartão SD."""

    i_divider: LogicArrayObject
    i_run: LogicObject
    o_sclk: LogicObject
    o_rise: LogicObject
    o_fall: LogicObject


class SdStrobeDut(ResettableDut, Protocol):
    """Sinais de um bloco do SD guiado por pulsos de borda."""

    i_rise: LogicObject
    i_fall: LogicObject


class SdCmdDut(SdStrobeDut, Protocol):
    """Sinais do controlador de comando do cartão SD."""

    i_abort: LogicObject
    i_start: LogicObject
    i_index: LogicArrayObject
    i_argument: LogicArrayObject
    i_response: LogicArrayObject
    i_wait_busy: LogicObject
    i_timeout: LogicArrayObject
    i_cmd: LogicObject
    i_dat0: LogicObject
    o_cmd: LogicObject
    o_cmd_oe: LogicObject
    o_busy: LogicObject
    o_done: LogicObject
    o_resp_ok: LogicObject
    o_response: LogicArrayObject
    o_err_timeout: LogicObject
    o_err_crc: LogicObject
    o_err_index: LogicObject
    o_err_frame: LogicObject


class SdDataDut(SdStrobeDut, Protocol):
    """Sinais do controlador de dados do cartão SD."""

    i_abort: LogicObject
    i_start: LogicObject
    i_write: LogicObject
    i_wide: LogicObject
    i_timeout: LogicArrayObject
    i_dat: LogicArrayObject
    o_dat: LogicArrayObject
    o_dat_oe: LogicArrayObject
    o_buf_address: LogicArrayObject
    o_buf_we: LogicObject
    o_buf_data: LogicArrayObject
    i_buf_data: LogicArrayObject
    o_busy: LogicObject
    o_done: LogicObject
    o_token: LogicArrayObject
    o_err_timeout: LogicObject
    o_err_crc: LogicObject
    o_err_frame: LogicObject
    o_err_write_crc: LogicObject
    o_err_write: LogicObject


class SdBufferDut(ClockedDut, Protocol):
    """Sinais do buffer de blocos do cartão SD."""

    i_write_enable: LogicObject
    i_write_address: LogicArrayObject
    i_write_data: LogicArrayObject
    i_read_address: LogicArrayObject
    o_read_data: LogicArrayObject


class SpiMasterDut(ResettableDut, Protocol):
    """Sinais do motor mestre SPI genérico."""

    i_cpol: LogicObject
    i_cpha: LogicObject
    i_lsb_first: LogicObject
    i_word_bits: LogicArrayObject
    i_divider: LogicArrayObject
    i_tx_drive: LogicObject
    i_start: LogicObject
    i_tx_data: LogicArrayObject
    o_busy: LogicObject
    o_done: LogicObject
    o_rx_data: LogicArrayObject
    o_sclk: LogicObject
    o_mosi: LogicObject
    o_mosi_oe: LogicObject
    i_miso: LogicObject


class SpiDut(IrqDut, Protocol):
    """Sinais do mestre SPI mapeado em memória."""

    o_sclk: LogicObject
    o_mosi: LogicObject
    o_mosi_oe: LogicObject
    i_miso: LogicObject
    o_cs_n: LogicArrayObject


class AdcSweepDut(IrqDut, Protocol):
    """Sinais da varredura compartilhada dos ADCs de oito canais."""

    channel_latency: LogicObject
    o_frame_start: LogicObject
    o_frame_channel: LogicArrayObject
    i_frame_done: LogicObject
    i_frame_data: LogicArrayObject
    o_divider: LogicArrayObject


class Adc128Dut(IrqDut, Protocol):
    """Sinais do controlador ADC128S022."""

    o_adc_cs_n: LogicObject
    o_adc_sclk: LogicObject
    o_adc_saddr: LogicObject
    i_adc_sdat: LogicObject


class Ltc2308Dut(IrqDut, Protocol):
    """Sinais do controlador LTC2308."""

    o_adc_convst: LogicObject
    o_adc_sck: LogicObject
    o_adc_sdi: LogicObject
    i_adc_sdo: LogicObject


class Adxl345Dut(IrqDut, Protocol):
    """Sinais do controlador ADXL345."""

    three_wire: LogicObject
    o_adxl_cs_n: LogicObject
    o_adxl_sclk: LogicObject
    o_adxl_mosi: LogicObject
    o_adxl_mosi_oe: LogicObject
    i_adxl_miso: LogicObject
    i_adxl_int1: LogicObject


class Adxl345I2cDut(I2cDut, Protocol):
    """Sinais do controlador ADXL345 em I2C, com seu testbench."""

    o_adxl_cs_n: LogicObject
    o_adxl_sdo: LogicObject
    i_adxl_int1: LogicObject
    i_adxl_int2: LogicObject
    address_select_high: LogicObject


class GpioInputDut(IrqDut, Protocol):
    """Sinais do GPIO somente de entrada."""

    i_pins: LogicArrayObject


class TmdsEncoderDut(ResettableDut, Protocol):
    """Sinais do codificador TMDS de um canal."""

    i_de: LogicObject
    i_c0: LogicObject
    i_c1: LogicObject
    i_d: LogicArrayObject
    o_q: LogicArrayObject


class TmdsTxDut(Protocol):
    """Sinais do transmissor TMDS."""

    i_clk_pixel: LogicObject
    i_clk_x5: LogicObject
    i_rst: LogicObject
    i_rgb: LogicArrayObject
    i_de: LogicObject
    i_hsync: LogicObject
    i_vsync: LogicObject
    o_data: LogicArrayObject
    o_clk: LogicObject


class TmdsSerializerDut(Protocol):
    """Sinais do serializador TMDS de um canal."""

    i_clk_pixel: LogicObject
    i_clk_x5: LogicObject
    i_token: LogicArrayObject
    o_h: LogicObject
    o_l: LogicObject


class MipiLaneDut(ResettableDut, Protocol):
    """Sinais do receptor de uma lane da câmera MIPI."""

    i_arm: LogicObject
    i_bit_early: LogicObject
    i_bit_late: LogicObject
    o_locked: LogicObject
    o_valid: LogicObject
    o_byte: LogicArrayObject


class MipiPacketDut(ResettableDut, Protocol):
    """Sinais da camada de pacotes CSI-2 da câmera MIPI."""

    i_lane_locked: LogicArrayObject
    i_lane_valid: LogicArrayObject
    i_lane_data: LogicArrayObject
    o_arm: LogicObject
    o_hdr_valid: LogicObject
    o_hdr_bad: LogicObject
    o_hdr_long: LogicObject
    o_hdr_dt: LogicArrayObject
    o_hdr_wc: LogicArrayObject
    o_pix_valid: LogicObject
    o_pix_data: LogicArrayObject
    o_pix_mask: LogicArrayObject
    o_pkt_end: LogicObject
    o_crc_ok: LogicObject


class MipiCaptureDut(ResettableDut, Protocol):
    """Sinais do controle de captura de quadros da câmera MIPI."""

    i_start: LogicObject
    i_dt: LogicArrayObject
    i_y_step: LogicArrayObject
    i_hdr_valid: LogicObject
    i_hdr_long: LogicObject
    i_hdr_dt: LogicArrayObject
    i_hdr_wc: LogicArrayObject
    i_pix_valid: LogicObject
    i_pix_data: LogicArrayObject
    i_pix_mask: LogicArrayObject
    i_pkt_end: LogicObject
    i_crc_ok: LogicObject
    o_busy: LogicObject
    o_done: LogicObject
    o_ok: LogicObject
    o_lines: LogicArrayObject
    o_last_wc: LogicArrayObject
    o_ev_crc: LogicObject
    o_ev_drop: LogicObject
    o_we: LogicArrayObject
    o_waddr: LogicArrayObject
    o_wdata: LogicArrayObject


class MipiRegsDut(IrqDut, Protocol):
    """Sinais do bloco de registradores da câmera MIPI."""

    i_seen: LogicObject
    i_done_tog: LogicObject
    i_cap_ok: LogicObject
    i_cap_lines: LogicArrayObject
    i_cap_wc: LogicArrayObject
    i_ecc_tog: LogicObject
    i_crc_tog: LogicObject
    i_drop_tog: LogicObject
    o_start_tog: LogicObject
    o_dt: LogicArrayObject
    o_y_step: LogicArrayObject
    o_enable: LogicObject
    o_rd_addr: LogicArrayObject
    i_rd_data: LogicArrayObject


class MipiDut(IrqDut, Protocol):
    """Sinais do periférico receptor da câmera MIPI."""

    i_mipi_clk: LogicObject
    i_mipi_early: LogicArrayObject
    i_mipi_late: LogicArrayObject


class WifiRegsDut(BusDut, Protocol):
    """Sinais do bloco de controle da ponte do módulo Wi-Fi."""

    o_irq: LogicObject
    i_wm_ack: LogicObject
    o_wm_reset_n: LogicObject
    o_wm_gpio0: LogicObject
    o_wm_gpio0_oe: LogicObject


class WifiDut(WifiRegsDut, Protocol):
    """Sinais do periférico de ponte do módulo Wi-Fi."""

    o_wm_sck: LogicObject
    o_wm_copi: LogicObject
    i_wm_cipo: LogicObject
    o_wm_cs_n: LogicObject
    i_wm_tx: LogicObject
    o_wm_rx: LogicObject
    i_wm_rts: LogicObject
    o_wm_cts: LogicObject


class GpioPadsDut(Protocol):
    """Sinais dos pinos do GPIO."""

    io_pins: LogicArrayObject
    i_data: LogicArrayObject
    i_enable: LogicArrayObject
    o_data: LogicArrayObject
