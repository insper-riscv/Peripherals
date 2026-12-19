-- =============================================================================
-- Depuração sem o TAP: registradores do DTM, travessia de clock e Debug Module
--
-- Recebe de quem fica por cima os sinais de varredura no domínio de TCK (o TAP
-- próprio, em jtag_debug, ou o Virtual JTAG do fabricante) e fala com o hart
-- pela interface de depuração do núcleo, no clock do sistema.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity debug_scan is
    generic (
        -- Valor do registrador IDCODE do DTM.
        idcode : std_logic_vector(31 downto 0) := x"10000001"
    );
    port (
        -- Clock de teste.
        i_tck              : in    std_logic;
        -- Reset de teste, ativo em '0'.
        i_trst_n           : in    std_logic;
        -- Instrução carregada no TAP.
        i_ir               : in    std_logic_vector(4 downto 0);
        -- Captura o registrador selecionado.
        i_capture          : in    std_logic;
        -- Desloca o registrador selecionado.
        i_shift            : in    std_logic;
        -- Aplica o valor deslocado.
        i_update           : in    std_logic;
        -- Dado serial de entrada.
        i_tdi              : in    std_logic;
        -- Bit que sai do registrador selecionado.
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
end entity debug_scan;

architecture rtl of debug_scan is

    -- Há um acesso à DMI em andamento (TCK).
    signal busy      : std_logic;
    -- Dado do último acesso (TCK).
    signal rdata     : std_logic_vector(31 downto 0);
    -- Pulso de pedido (TCK).
    signal req       : std_logic;
    -- O pedido é uma escrita.
    signal req_write : std_logic;
    -- Endereço do pedido.
    signal req_addr  : std_logic_vector(6 downto 0);
    -- Dado do pedido.
    signal req_wdata : std_logic_vector(31 downto 0);
    -- Há um acesso à DMI no clock do sistema.
    signal dmi_valid : std_logic;
    -- O acesso é uma escrita.
    signal dmi_write : std_logic;
    -- Endereço do acesso.
    signal dmi_addr  : std_logic_vector(6 downto 0);
    -- Dado de escrita do acesso.
    signal dmi_wdata : std_logic_vector(31 downto 0);
    -- Resposta do Debug Module.
    signal dmi_rdata : std_logic_vector(31 downto 0);

begin

    inst_registers : entity work.dtm_registers
        generic map (
            idcode => idcode
        )
        port map (
            i_tck       => i_tck,
            i_trst_n    => i_trst_n,
            i_ir        => i_ir,
            i_capture   => i_capture,
            i_shift     => i_shift,
            i_update    => i_update,
            i_tdi       => i_tdi,
            o_tdo       => o_tdo,
            i_busy      => busy,
            i_rdata     => rdata,
            o_req       => req,
            o_req_write => req_write,
            o_req_addr  => req_addr,
            o_req_wdata => req_wdata
        );

    inst_cdc : entity work.dmi_cdc
        port map (
            i_tck       => i_tck,
            i_trst_n    => i_trst_n,
            i_req       => req,
            i_req_write => req_write,
            i_req_addr  => req_addr,
            i_req_wdata => req_wdata,
            o_busy      => busy,
            o_rdata     => rdata,
            i_clk       => i_clk,
            i_rst       => i_rst,
            o_dmi_valid => dmi_valid,
            o_dmi_write => dmi_write,
            o_dmi_addr  => dmi_addr,
            o_dmi_wdata => dmi_wdata,
            i_dmi_rdata => dmi_rdata
        );

    inst_debug_module : entity work.debug_module
        port map (
            i_clk          => i_clk,
            i_rst          => i_rst,
            i_dmi_valid    => dmi_valid,
            i_dmi_write    => dmi_write,
            i_dmi_addr     => dmi_addr,
            i_dmi_wdata    => dmi_wdata,
            o_dmi_rdata    => dmi_rdata,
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
