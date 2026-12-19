-- =============================================================================
-- Porta de um fluxo de trace
--
-- Liga e desliga um fluxo (trace_stream_pkg) só na fronteira de um pacote, para que quem está depois nunca receba um
-- pacote pela metade. Aberta, o fluxo atravessa sem registro. Fechada, os pacotes são consumidos e descartados, de modo
-- que um componente desligado não segura o produtor. A decisão é tomada na primeira transferência de cada pacote e
-- vale até a transferência com last.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.trace_stream_pkg.all;

entity trace_gate is
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset síncrono, ativo em '1'.
        i_rst : in    std_logic;
        -- Os pacotes que começam agora passam ('1') ou são descartados ('0').
        i_open : in    std_logic;
        -- Fluxo de entrada.
        i_trace : in    trace_stream_t;
        -- A transferência de entrada foi aceita.
        o_trace_ready : out   std_logic;
        -- Fluxo de saída.
        o_trace : out   trace_stream_t;
        -- A transferência de saída foi aceita.
        i_trace_ready : in    std_logic;
        -- Um pacote que passa está pela metade.
        o_busy : out   std_logic
    );
end entity trace_gate;

architecture rtl of trace_gate is

    -- Há um pacote pela metade, passando ou sendo descartado.
    signal in_packet : std_logic := '0';
    -- O pacote pela metade é um que passa.
    signal passing_q : std_logic := '0';
    -- A transferência corrente passa.
    signal passing : std_logic;
    -- A transferência corrente foi aceita.
    signal taken : std_logic;

begin

    passing       <= passing_q when in_packet = '1' else i_open;
    o_trace_ready <= i_trace_ready when passing = '1' else '1';
    taken         <= i_trace.valid and (i_trace_ready or not passing);
    o_busy        <= in_packet and passing_q;

    proc_output : process (i_trace, passing) is
    begin

        o_trace       <= i_trace;
        o_trace.valid <= i_trace.valid and passing;

    end process proc_output;

    proc_packet : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                in_packet <= '0';
                passing_q <= '0';
            elsif taken = '1' then
                in_packet <= not i_trace.last;
                passing_q <= passing;
            end if;
        end if;

    end process proc_packet;

end architecture rtl;
