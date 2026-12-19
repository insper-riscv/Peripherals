-- =============================================================================
-- Depuração pelo Virtual JTAG da Intel (DBG_JTAG = VIRTUAL)
--
-- Exclusiva da placa: precisa do sld_virtual_jtag, então não é analisada em
-- simulação. O DTM e o Debug Module são os mesmos de jtag_debug; o TAP é o do
-- próprio FPGA, e a instrução virtual, de 5 bits, leva os códigos IDCODE,
-- dtmcs e dmi.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity virtual_jtag_debug is
    generic (
        -- Índice da instância do Virtual JTAG que o hospedeiro usa.
        instance_index : natural                       := 3;
        -- Valor do registrador IDCODE do DTM.
        idcode         : std_logic_vector(31 downto 0) := x"10000001"
    );
    port (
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
end entity virtual_jtag_debug;

architecture rtl of virtual_jtag_debug is

    -- Clock da cadeia JTAG.
    signal tck    : std_logic;
    -- Dado serial vindo do hospedeiro.
    signal tdi    : std_logic;
    -- Dado serial para o hospedeiro.
    signal tdo    : std_logic;
    -- Registrador de instrução do Virtual JTAG.
    signal ir     : std_logic_vector(4 downto 0);
    -- Estado Capture-DR da cadeia virtual.
    signal st_cdr : std_logic;
    -- Estado Shift-DR da cadeia virtual.
    signal st_sdr : std_logic;
    -- Estado Update-DR da cadeia virtual.
    signal st_udr : std_logic;

begin

    inst_vjtag : entity work.virtual_jtag
        generic map (
            instance_index      => instance_index,
            auto_instance_index => "NO",
            ir_width            => 5
        )
        port map (
            o_tck       => tck,
            o_tdi       => tdi,
            i_tdo       => tdo,
            o_ir_in     => ir,
            o_state_cdr => st_cdr,
            o_state_sdr => st_sdr,
            o_state_udr => st_udr,
            o_state_uir => open
        );

    inst_scan : entity work.debug_scan
        generic map (
            idcode => idcode
        )
        port map (
            i_tck          => tck,
            i_trst_n       => '1',
            i_ir           => ir,
            i_capture      => st_cdr,
            i_shift        => st_sdr,
            i_update       => st_udr,
            i_tdi          => tdi,
            o_tdo          => tdo,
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
