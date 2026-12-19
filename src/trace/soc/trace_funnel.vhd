-- =============================================================================
-- Funil de trace
--
-- Componente Trace Funnel da Trace Control Interface 1.0: junta os fluxos de vários codificadores num só. A escolha é
-- circular e troca de entrada só depois da transferência com last, então pacotes de fontes diferentes nunca se
-- misturam e nenhuma fonte fica sem vez; a identificação do hart vai dentro de cada pacote (srcID). Entre dois pacotes
-- há um ciclo de escolha. Entradas desligadas em trFunnelDisInput, e todas com o funil desligado, são consumidas e
-- descartadas. O mapa é o do trace_control_pkg num bloco de 4 KiB, com i_address em palavras.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_funnel is
    generic (
        -- Número de entradas.
        inputs : positive range 1 to TR_FUNNEL_MAX_INPUTS := 2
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

        -- Fluxos de entrada, um por fonte.
        i_traces : in    trace_stream_array_t(0 to inputs - 1);
        -- A transferência da entrada foi aceita, um bit por fonte.
        o_traces_ready : out   std_logic_vector(0 to inputs - 1);
        -- Fluxo de saída.
        o_trace : out   trace_stream_t;
        -- A transferência de saída foi aceita.
        i_trace_ready : in    std_logic
    );
end entity trace_funnel;

architecture rtl of trace_funnel is

    -- Índice de trFunnelControl.
    constant REG_CONTROL : natural := TR_FUNNEL_CONTROL / 4;
    -- Índice de trFunnelImpl.
    constant REG_IMPL : natural := TR_FUNNEL_IMPL / 4;
    -- Índice de trFunnelDisInput.
    constant REG_DIS_INPUT : natural := TR_FUNNEL_DIS_INPUT / 4;

    -- trFunnelActive.
    signal active : std_logic := '0';
    -- trFunnelEnable.
    signal enable : std_logic := '0';
    -- trFunnelDisInput.
    signal disabled : std_logic_vector(inputs - 1 downto 0) := (others => '0');
    -- Fluxos depois das portas.
    signal gated : trace_stream_array_t(0 to inputs - 1);
    -- A saída aceita a transferência da porta, um bit por entrada.
    signal gated_ready : std_logic_vector(0 to inputs - 1);
    -- A porta de cada entrada está aberta.
    signal gate_open : std_logic_vector(0 to inputs - 1);
    -- Há uma entrada escolhida.
    signal busy : std_logic := '0';
    -- Entrada escolhida, ou a última atendida.
    signal grant : natural range 0 to inputs - 1 := inputs - 1;
    -- Próxima entrada com pacote, em ordem circular.
    signal next_grant : natural range 0 to inputs - 1;
    -- Há uma entrada com pacote.
    signal any_valid : std_logic;
    -- Índice do registrador endereçado.
    signal reg : natural range 0 to 2 ** (TR_COMPONENT_ADDR_WIDTH - 2) - 1;
    -- Valor de leitura de 32 bits.
    signal data_out : std_logic_vector(31 downto 0);

begin

    reg <= to_integer(unsigned(i_address));

    gen_gate : for i in 0 to inputs - 1 generate

        gate_open(i) <= active and enable and (not disabled(i));

        inst_gate : entity work.trace_gate
            port map (
                i_clk         => i_clk,
                i_rst         => i_rst,
                i_open        => gate_open(i),
                i_trace       => i_traces(i),
                o_trace_ready => o_traces_ready(i),
                o_trace       => gated(i),
                i_trace_ready => gated_ready(i),
                o_busy        => open
            );

        gated_ready(i) <= i_trace_ready when busy = '1' and grant = i else '0';

    end generate gen_gate;

    proc_choose : process (gated, grant) is

        -- Entrada candidata.
        variable candidate : natural range 0 to inputs - 1;

    begin

        next_grant <= grant;
        any_valid  <= '0';
        -- Da mais distante para a mais próxima depois da última atendida: a última atribuição vale.
        for offset in inputs downto 1 loop

            candidate := (grant + offset) mod inputs;
            if gated(candidate).valid = '1' then
                next_grant <= candidate;
                any_valid  <= '1';
            end if;

        end loop;

    end process proc_choose;

    proc_output : process (gated, grant, busy) is
    begin

        o_trace <= TRACE_STREAM_NONE;
        if busy = '1' then
            o_trace <= gated(grant);
        end if;

    end process proc_output;

    proc_state : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                busy  <= '0';
                grant <= inputs - 1;
            elsif busy = '1' then
                if gated(grant).valid = '1' and gated(grant).last = '1' and i_trace_ready = '1' then
                    busy <= '0';
                end if;
            elsif any_valid = '1' then
                busy  <= '1';
                grant <= next_grant;
            end if;

            if i_rst = '1' or active = '0' then
                enable   <= '0';
                disabled <= (others => '0');
                active   <= '0';
                if i_rst = '0' and i_write = '1' and reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                end if;
            elsif i_write = '1' then
                if reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                    enable <= i_data_in(TR_CONTROL_ENABLE_BIT);
                elsif reg = REG_DIS_INPUT then
                    disabled <= i_data_in(inputs - 1 downto 0);
                end if;
            end if;
        end if;

    end process proc_state;

    proc_read : process (reg, active, enable, busy, disabled) is
    begin

        data_out <= (others => '0');
        if reg = REG_CONTROL then
            data_out(TR_CONTROL_ACTIVE_BIT) <= active;
            data_out(TR_CONTROL_ENABLE_BIT) <= enable;
            data_out(TR_CONTROL_EMPTY_BIT)  <= not busy;
        elsif reg = REG_IMPL then
            data_out <= tr_impl_value(TR_COMP_FUNNEL);
        elsif reg = REG_DIS_INPUT then
            data_out(inputs - 1 downto 0) <= disabled;
        end if;

    end process proc_read;

    o_data_out <= std_logic_vector(resize(unsigned(data_out), XLEN));

end architecture rtl;
