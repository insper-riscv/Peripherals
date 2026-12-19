-- =============================================================================
-- Testbench do funil de trace
--
-- Expõe as duas entradas do trace_funnel como portas separadas, porque o simulador não dá acesso a um vetor de
-- registros pelo cocotb.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.config_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_funnel_tb is
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset, ativo em '1'.
        i_rst : in    std_logic;
        -- Endereço de palavra do registrador.
        i_address : in    std_logic_vector(TR_COMPONENT_ADDR_WIDTH - 3 downto 0);
        -- Dado de escrita.
        i_data_in : in    word_st;
        -- Pulso de escrita.
        i_write : in    std_logic;
        -- Dado de leitura.
        o_data_out : out   word_st;
        -- Fluxo da fonte 0.
        i_trace_0 : in    trace_stream_t;
        -- Fluxo da fonte 1.
        i_trace_1 : in    trace_stream_t;
        -- A fonte 0 foi aceita.
        o_trace_ready_0 : out   std_logic;
        -- A fonte 1 foi aceita.
        o_trace_ready_1 : out   std_logic;
        -- Fluxo de saída.
        o_trace : out   trace_stream_t;
        -- A saída foi aceita.
        i_trace_ready : in    std_logic
    );
end entity trace_funnel_tb;

architecture sim of trace_funnel_tb is

    -- As duas fontes como vetor.
    signal traces : trace_stream_array_t(0 to 1);
    -- Os dois ready como vetor.
    signal ready : std_logic_vector(0 to 1);

begin

    traces(0)       <= i_trace_0;
    traces(1)       <= i_trace_1;
    o_trace_ready_0 <= ready(0);
    o_trace_ready_1 <= ready(1);

    inst_funnel : entity work.trace_funnel
        port map (
            i_clk          => i_clk,
            i_rst          => i_rst,
            i_address      => i_address,
            i_data_in      => i_data_in,
            i_write        => i_write,
            o_data_out     => o_data_out,
            i_traces       => traces,
            o_traces_ready => ready,
            o_trace        => o_trace,
            i_trace_ready  => i_trace_ready
        );

end architecture sim;
