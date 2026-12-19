-- =============================================================================
-- Ponte ATB do trace
--
-- Componente ATB Bridge da Trace Control Interface 1.0: leva o fluxo de trace ao barramento de trace da Arm (AMBA 4
-- ATB 1.1), com o mesmo clock do trace (ATCLK = i_clk). Cada transferência do fluxo vira uma do ATB, com ATBYTES e o
-- identificador de trAtbBridgeID, que recusa os valores reservados (0x00 e 0x70 a 0x7F). Na E-Trace,
-- trAtbBridgeAsyncFreq (em trAtbBridgeImpl) insere as sequências de sincronização; o padrão é zero, desligadas.
-- Desligada, a ponte consome e descarta. AFREADY responde ao pedido de esvaziamento assim que não há pacote pela
-- metade. O mapa é o do trace_control_pkg num bloco de 4 KiB, com i_address em palavras.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_atb_bridge is
    generic (
        -- Identificador no barramento ATB depois de ligar o componente.
        atb_id : positive range 1 to 111 := 1;
        -- Protocolo do fluxo.
        trace_format : dbg_trace_format_t := DBG_TRACE_FORMAT;
        -- Bytes de carimbo de tempo no envelope de um pacote.
        time_bytes : natural := DBG_TRACE_TIME_BITS / 8;
        -- Bytes inteiros de srcID no envelope de um pacote.
        source_bytes : natural := 0
    );
    port (
        -- Clock do módulo e do ATB.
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

        -- ATVALID.
        o_atvalid : out   std_logic;
        -- ATREADY.
        i_atready : in    std_logic;
        -- ATDATA.
        o_atdata : out   std_logic_vector(31 downto 0);
        -- ATBYTES, bytes válidos menos um.
        o_atbytes : out   std_logic_vector(1 downto 0);
        -- ATID.
        o_atid : out   std_logic_vector(6 downto 0);
        -- AFVALID, pedido de esvaziamento.
        i_afvalid : in    std_logic := '0';
        -- AFREADY, esvaziamento concluído.
        o_afready : out   std_logic
    );
end entity trace_atb_bridge;

architecture rtl of trace_atb_bridge is

    -- Índice de trAtbBridgeControl.
    constant REG_CONTROL : natural := TR_ATB_CONTROL / 4;
    -- Índice de trAtbBridgeImpl.
    constant REG_IMPL : natural := TR_ATB_IMPL / 4;
    -- Primeiro bit de trAtbBridgeAsyncFreq em trAtbBridgeImpl.
    constant ASYNC_LSB : natural := 12;

    -- trAtbBridgeActive.
    signal active : std_logic := '0';
    -- trAtbBridgeEnable.
    signal enable : std_logic := '0';
    -- trAtbBridgeID.
    signal id : std_logic_vector(6 downto 0) := std_logic_vector(to_unsigned(atb_id, 7));
    -- trAtbBridgeAsyncFreq.
    signal async_freq : std_logic_vector(2 downto 0) := "000";
    -- Fluxo depois da porta.
    signal gated : trace_stream_t;
    -- A sincronização aceita a transferência da porta.
    signal gated_ready : std_logic;
    -- Fluxo entregue ao ATB.
    signal synced : trace_stream_t;
    -- Um pacote está pela metade.
    signal gate_busy : std_logic;
    -- A porta está aberta.
    signal gate_open : std_logic;
    -- Reset da inserção de sincronização.
    signal stream_rst : std_logic;
    -- Índice do registrador endereçado.
    signal reg : natural range 0 to 2 ** (TR_COMPONENT_ADDR_WIDTH - 2) - 1;
    -- Valor de leitura de 32 bits.
    signal data_out : std_logic_vector(31 downto 0);

begin

    reg        <= to_integer(unsigned(i_address));
    gate_open  <= active and enable;
    stream_rst <= i_rst or not active;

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
            i_trace_ready => i_atready
        );

    o_atvalid <= synced.valid;
    o_atdata  <= synced.data;
    o_atbytes <= synced.bytes;
    o_atid    <= id;
    o_afready <= i_afvalid and (not gate_busy) and (not synced.valid);

    proc_state : process (i_clk) is

        -- Identificador pedido pela escrita.
        variable wanted : unsigned(6 downto 0);

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' or active = '0' then
                enable     <= '0';
                id         <= std_logic_vector(to_unsigned(atb_id, 7));
                async_freq <= "000";
                active     <= '0';
                if i_rst = '0' and i_write = '1' and reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                end if;
            elsif i_write = '1' then
                if reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                    enable <= i_data_in(TR_CONTROL_ENABLE_BIT);
                    wanted := unsigned(i_data_in(TR_ATB_CONTROL_ID_MSB downto TR_ATB_CONTROL_ID_LSB));
                    if wanted /= 0 and wanted < 16#70# then
                        id <= std_logic_vector(wanted);
                    end if;
                elsif reg = REG_IMPL and trace_format = ETRACE then
                    async_freq <= i_data_in(ASYNC_LSB + 2 downto ASYNC_LSB);
                end if;
            end if;
        end if;

    end process proc_state;

    proc_read : process (reg, active, enable, id, async_freq, gate_busy, synced) is
    begin

        data_out <= (others => '0');
        if reg = REG_CONTROL then
            data_out(TR_CONTROL_ACTIVE_BIT) <= active;
            data_out(TR_CONTROL_ENABLE_BIT) <= enable;
            data_out(TR_CONTROL_EMPTY_BIT)  <= not (gate_busy or synced.valid);
            data_out(TR_ATB_CONTROL_ID_MSB downto TR_ATB_CONTROL_ID_LSB) <= id;
        elsif reg = REG_IMPL then
            data_out <= tr_impl_value(TR_COMP_ATB_BRIDGE);
            data_out(ASYNC_LSB + 2 downto ASYNC_LSB) <= async_freq;
        end if;

    end process proc_read;

    o_data_out <= std_logic_vector(resize(unsigned(data_out), XLEN));

end architecture rtl;
