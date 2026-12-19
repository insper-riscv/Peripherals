-- =============================================================================
-- Depuração por pinos JTAG (DBG_JTAG = PINS): TAP, DTM e Debug Module
--
-- Liga os pinos TCK, TMS, TDI, TDO e TRST ao hart pela interface de depuração
-- do núcleo. O SoC leva o_ndmreset ao reset de tudo, menos deste bloco.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity jtag_debug is
    generic (
        -- Valor do registrador IDCODE do TAP.
        idcode : std_logic_vector(31 downto 0) := x"10000001"
    );
    port (
        -- Clock de teste.
        i_tck              : in    std_logic;
        -- Seleção de modo de teste.
        i_tms              : in    std_logic;
        -- Dado serial de entrada.
        i_tdi              : in    std_logic;
        -- Reset de teste, ativo em '0'; sem o pino, fica em '1'.
        i_trst_n           : in    std_logic := '1';
        -- Dado serial de saída.
        o_tdo              : out   std_logic;
        -- Clock do sistema, o mesmo do hart.
        i_clk              : in    std_logic;
        -- Reset de energização, ativo em '1'.
        i_rst              : in    std_logic;
        -- Pedido de parada ao hart.
        o_haltreq          : out   std_logic;
        -- Pedido de retomada ao hart.
        o_resumereq        : out   std_logic;
        -- Pedido de parada logo depois do reset.
        o_resethaltreq     : out   std_logic;
        -- Reconhece o reset do hart.
        o_ackhavereset     : out   std_logic;
        -- O hart está parado.
        i_halted           : in    std_logic;
        -- O hart está rodando.
        i_running          : in    std_logic;
        -- Pulso: o hart atendeu a retomada.
        i_resumeack        : in    std_logic;
        -- O hart passou por um reset não reconhecido.
        i_havereset        : in    std_logic;
        -- Há uma instrução oferecida ao hart.
        o_instr_valid      : out   std_logic;
        -- Instrução oferecida.
        o_instr            : out   std_logic_vector(31 downto 0);
        -- O hart aceita a instrução.
        i_instr_ready      : in    std_logic;
        -- Pulso: a instrução aceita terminou.
        i_instr_done       : in    std_logic;
        -- Com i_instr_done: a instrução terminou em exceção.
        i_instr_err        : in    std_logic;
        -- Valor de data0.
        o_data             : out   std_logic_vector(31 downto 0);
        -- Valor escrito pelo hart em data0.
        i_data             : in    std_logic_vector(31 downto 0);
        -- Pulso de escrita de data0 pelo hart.
        i_data_we          : in    std_logic;
        -- Reset do restante do sistema.
        o_ndmreset         : out   std_logic
    );
end entity jtag_debug;

architecture rtl of jtag_debug is

    -- Instrução carregada no TAP.
    signal ir      : std_logic_vector(4 downto 0);
    -- Capture-DR.
    signal capture : std_logic;
    -- Shift-DR.
    signal shift   : std_logic;
    -- Update-DR.
    signal update  : std_logic;
    -- Bit do registrador de dados selecionado.
    signal dr_tdo  : std_logic;

begin

    inst_tap : entity work.jtag_tap
        port map (
            i_tck     => i_tck,
            i_tms     => i_tms,
            i_tdi     => i_tdi,
            i_trst_n  => i_trst_n,
            i_dr_tdo  => dr_tdo,
            o_tdo     => o_tdo,
            o_ir      => ir,
            o_capture => capture,
            o_shift   => shift,
            o_update  => update
        );

    inst_scan : entity work.debug_scan
        generic map (
            idcode => idcode
        )
        port map (
            i_tck          => i_tck,
            i_trst_n       => i_trst_n,
            i_ir           => ir,
            i_capture      => capture,
            i_shift        => shift,
            i_update       => update,
            i_tdi          => i_tdi,
            o_tdo          => dr_tdo,
            i_clk          => i_clk,
            i_rst          => i_rst,
            o_haltreq      => o_haltreq,
            o_resumereq    => o_resumereq,
            o_resethaltreq => o_resethaltreq,
            o_ackhavereset => o_ackhavereset,
            i_halted       => i_halted,
            i_running      => i_running,
            i_resumeack    => i_resumeack,
            i_havereset    => i_havereset,
            o_instr_valid  => o_instr_valid,
            o_instr        => o_instr,
            i_instr_ready  => i_instr_ready,
            i_instr_done   => i_instr_done,
            i_instr_err    => i_instr_err,
            o_data         => o_data,
            i_data         => i_data,
            i_data_we      => i_data_we,
            o_ndmreset     => o_ndmreset
        );

end architecture rtl;
