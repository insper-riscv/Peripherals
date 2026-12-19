-- =============================================================================
-- Destino de trace nos pinos (PIB)
--
-- Componente PIB Sink da Trace Control Interface 1.0: registradores trPibControl e trPibImpl, a porta que liga e
-- desliga o fluxo em fronteira de pacote, as sequências de sincronização da E-Trace (trPibAsyncFreq), a fila que
-- entrega pacotes inteiros e o serializador dos pinos. pib_width é o número de pinos de dados da plataforma: com zero
-- só existem os modos seriais, no pino 0. trPibMode é WARL e recusa os modos paralelos mais largos que pib_width.
--
-- O estado depois de ligar o componente tem os pinos desligados e o divisor em divider_reset. Desligado por
-- trPibEnable, o PIB termina o que está na fila e descarta o resto; com o modo desligado, também descarta. Na
-- calibração o fluxo não é consumido. O mapa é o do trace_control_pkg num bloco de 4 KiB, com i_address em palavras.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.utils_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_pib is
    generic (
        -- Pinos de dados do paralelo: 0, 1, 2, 4, 8 ou 16.
        pib_width : natural range 0 to 16 := DBG_TRACE_PIB_WIDTH;
        -- Divisor depois de ligar o componente, um valor seguro para a placa.
        divider_reset : natural range 0 to 65535 := 1;
        -- Protocolo do fluxo.
        trace_format : dbg_trace_format_t := DBG_TRACE_FORMAT;
        -- Bytes de carimbo de tempo no envelope de um pacote.
        time_bytes : natural := DBG_TRACE_TIME_BITS / 8;
        -- Bytes inteiros de srcID no envelope de um pacote.
        source_bytes : natural := 0
    );
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset síncrono, ativo em '1'.
        i_rst : in    std_logic;

        -- Endereço de palavra dentro do bloco de 4 KiB.
        i_address : in    std_logic_vector(TR_COMPONENT_ADDR_WIDTH - 3 downto 0);
        -- Dado de escrita vindo do processador.
        i_data_in : in    word_st;
        -- Pulso de escrita.
        i_write : in    std_logic;
        -- Dado de leitura.
        o_data_out : out   word_st;

        -- Fluxo de trace de entrada.
        i_trace : in    trace_stream_t;
        -- A transferência foi aceita.
        o_trace_ready : out   std_logic;

        -- TRC_CLK.
        o_trc_clk : out   std_logic;
        -- TRC_DATA; com pib_width zero, um pino só, o serial.
        o_trc_data : out   std_logic_vector(maximum(pib_width, 1) - 1 downto 0)
    );
end entity trace_pib;

architecture rtl of trace_pib is

    -- Índice de trPibControl.
    constant REG_CONTROL : natural := TR_PIB_CONTROL / 4;
    -- Índice de trPibImpl.
    constant REG_IMPL : natural := TR_PIB_IMPL / 4;

    -- O hardware tem o modo de pinos pedido.

    function mode_exists (mode : tr_pib_mode_st) return boolean is
    begin

        return mode = TR_PIB_MODE_OFF or mode = TR_PIB_MODE_SWT_MANCHESTER or mode = TR_PIB_MODE_SWT_UART or
               (mode = TR_PIB_MODE_PARALLEL_1 and pib_width >= 1) or
               (mode = TR_PIB_MODE_PARALLEL_2 and pib_width >= 2) or
               (mode = TR_PIB_MODE_PARALLEL_4 and pib_width >= 4) or
               (mode = TR_PIB_MODE_PARALLEL_8 and pib_width >= 8) or
               (mode = TR_PIB_MODE_PARALLEL_16 and pib_width >= 16);

    end function mode_exists;

    -- trPibActive.
    signal active : std_logic := '0';
    -- trPibEnable.
    signal enable : std_logic := '0';
    -- trPibMode.
    signal mode : tr_pib_mode_st := TR_PIB_MODE_OFF;
    -- trPibClkCenter.
    signal clk_center : std_logic := '0';
    -- trPibCalibrate.
    signal calibrate : std_logic := '0';
    -- trPibAsyncFreq.
    signal async_freq : std_logic_vector(2 downto 0) := "000";
    -- trPibDivider.
    signal divider : std_logic_vector(15 downto 0) := std_logic_vector(to_unsigned(divider_reset, 16));
    -- Fluxo depois da porta.
    signal gated : trace_stream_t;
    -- A sincronização aceita a transferência da porta.
    signal gated_ready : std_logic;
    -- Fluxo depois das sequências de sincronização.
    signal synced : trace_stream_t;
    -- A fila aceita a transferência.
    signal synced_ready : std_logic;
    -- Fluxo de pacotes inteiros para o serializador.
    signal queued : trace_stream_t;
    -- O serializador consumiu a transferência.
    signal queued_ready : std_logic;
    -- Um pacote está pela metade na porta.
    signal gate_busy : std_logic;
    -- A fila está vazia.
    signal fifo_empty : std_logic;
    -- Um pacote está pela metade nos pinos.
    signal wire_busy : std_logic;
    -- A porta está aberta.
    signal gate_open : std_logic;
    -- A calibração está ligada.
    signal calibrating : std_logic;
    -- Reset do caminho do fluxo e dos pinos.
    signal stream_rst : std_logic;
    -- Índice do registrador endereçado.
    signal reg : natural range 0 to 2 ** (TR_COMPONENT_ADDR_WIDTH - 2) - 1;
    -- Valor de leitura de 32 bits.
    signal data_out : std_logic_vector(31 downto 0);

begin

    assert pib_width = 0 or is_power_of_two(pib_width)
        report "pib_width deve ser 0, 1, 2, 4, 8 ou 16"
        severity failure;

    reg         <= to_integer(unsigned(i_address));
    stream_rst  <= i_rst or not active;
    gate_open   <= active and enable and to_sl(mode /= TR_PIB_MODE_OFF);
    calibrating <= enable and calibrate;

    inst_gate : entity work.trace_gate
        port map (
            i_clk         => i_clk,
            i_rst         => i_rst,
            i_open        => gate_open,
            i_trace       => i_trace,
            o_trace_ready => o_trace_ready,
            o_trace       => gated,
            i_trace_ready => gated_ready,
            o_busy        => gate_busy
        );

    inst_sync : entity work.trace_sync_insert
        generic map (
            trace_format => trace_format,
            time_bytes   => time_bytes,
            source_bytes => source_bytes
        )
        port map (
            i_clk         => i_clk,
            i_rst         => stream_rst,
            i_interval    => async_freq,
            i_trace       => gated,
            o_trace_ready => gated_ready,
            o_trace       => synced,
            i_trace_ready => synced_ready
        );

    inst_fifo : entity work.trace_pib_fifo
        port map (
            i_clk         => i_clk,
            i_rst         => stream_rst,
            i_trace       => synced,
            o_trace_ready => synced_ready,
            o_trace       => queued,
            i_trace_ready => queued_ready,
            o_empty       => fifo_empty
        );

    inst_serializer : entity work.trace_pib_serializer
        generic map (
            data_pins    => maximum(pib_width, 1),
            trace_format => trace_format
        )
        port map (
            i_clk         => i_clk,
            i_rst         => stream_rst,
            i_mode        => mode,
            i_clk_center  => clk_center,
            i_calibrate   => calibrating,
            i_divider     => divider,
            i_trace       => queued,
            o_trace_ready => queued_ready,
            o_busy        => wire_busy,
            o_trc_clk     => o_trc_clk,
            o_trc_data    => o_trc_data
        );

    proc_state : process (i_clk) is

        -- Modo pedido pela escrita.
        variable wanted : tr_pib_mode_st;

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' or active = '0' then
                enable     <= '0';
                mode       <= TR_PIB_MODE_OFF;
                clk_center <= '0';
                calibrate  <= '0';
                async_freq <= "000";
                divider    <= std_logic_vector(to_unsigned(divider_reset, 16));
                active     <= '0';
                if i_rst = '0' and i_write = '1' and reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                end if;
            elsif i_write = '1' and reg = REG_CONTROL then
                active     <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                enable     <= i_data_in(TR_CONTROL_ENABLE_BIT);
                clk_center <= i_data_in(TR_PIB_CONTROL_CLK_CENTER_BIT);
                calibrate  <= i_data_in(TR_PIB_CONTROL_CALIBRATE_BIT);
                divider    <= i_data_in(TR_PIB_CONTROL_DIVIDER_MSB downto TR_PIB_CONTROL_DIVIDER_LSB);
                wanted     := i_data_in(TR_PIB_CONTROL_MODE_MSB downto TR_PIB_CONTROL_MODE_LSB);
                if mode_exists(wanted) then
                    mode <= wanted;
                end if;
                if trace_format = ETRACE then
                    async_freq <= i_data_in(TR_PIB_CONTROL_ASYNC_FREQ_MSB downto TR_PIB_CONTROL_ASYNC_FREQ_LSB);
                end if;
            end if;
        end if;

    end process proc_state;

    proc_read : process (reg, active, enable, mode, clk_center, calibrate, async_freq, divider, gate_busy,
                         fifo_empty, wire_busy) is
    begin

        data_out <= (others => '0');
        if reg = REG_CONTROL then
            data_out(TR_CONTROL_ACTIVE_BIT) <= active;
            data_out(TR_CONTROL_ENABLE_BIT) <= enable;
            data_out(TR_CONTROL_EMPTY_BIT)  <= fifo_empty and (not gate_busy) and (not wire_busy);
            data_out(TR_PIB_CONTROL_MODE_MSB downto TR_PIB_CONTROL_MODE_LSB) <= mode;
            data_out(TR_PIB_CONTROL_CLK_CENTER_BIT) <= clk_center;
            data_out(TR_PIB_CONTROL_CALIBRATE_BIT)  <= calibrate;
            data_out(TR_PIB_CONTROL_ASYNC_FREQ_MSB downto TR_PIB_CONTROL_ASYNC_FREQ_LSB) <= async_freq;
            data_out(TR_PIB_CONTROL_DIVIDER_MSB downto TR_PIB_CONTROL_DIVIDER_LSB) <= divider;
        elsif reg = REG_IMPL then
            data_out <= tr_impl_value(TR_COMP_PIB_SINK);
        end if;

    end process proc_read;

    o_data_out <= std_logic_vector(resize(unsigned(data_out), XLEN));

end architecture rtl;
