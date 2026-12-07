-- =============================================================================
-- Registrador do display com a sua instância do Virtual JTAG
--
-- Só para a placa: usa o sld_virtual_jtag da Intel e por isso não é analisado
-- na simulação, onde o testbench faz o papel da instância e dirige seg_display
-- direto. O hospedeiro vê a instância de índice 2, ao lado da porta de debug da
-- SDRAM (0) e da UART (1), com registrador de instrução de 2 bits; a instrução 1
-- seleciona o registrador de 4*digits+1 bits de seg_display e a instrução 2, o de 2 bits da
-- bandeira de falha.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

library work;
use work.config_pkg.all;
use work.gpio_pkg.all;

entity seg_display_shell is
    generic (
        -- Número de dígitos de sete segmentos da placa.
        digits        : natural range 1 to 8                           := 6;
        -- Segmentos acesos em nível baixo (placas DE) quando verdadeiro.
        active_low    : boolean                                        := true;
        -- Grupos de dígitos (de 1 a 8).
        group_count   : positive range 1 to 8                          := 1;
        -- Total de índices de dígito listados em group_members.
        member_count  : positive range 1 to 8                          := 6;
        -- Dígitos de cada grupo, um campo de 8 bits por grupo.
        group_sizes   : std_logic_vector                                := DEFAULT_SEG_SIZES;
        -- Índices de dígito de todos os grupos, um campo de 8 bits por membro, na ordem escrita.
        group_members : std_logic_vector                                := DEFAULT_SEG_MEMBERS;
        -- Dígitos com o ponto decimal (oito segmentos) quando verdadeiro.
        has_dp        : boolean                                         := false
    );
    port (
        -- Clock do módulo.
        i_clk     : in    std_logic;
        -- Reset, ativo em '1'.
        i_rst     : in    std_logic;
        -- Endereço do acesso.
        i_address : in    std_logic_vector(7 downto 0);
        -- Dado de escrita.
        i_data_in : in    word_st;
        -- Pulso de escrita ('1' = escreve).
        i_write   : in    std_logic;
        -- Dado lido.
        o_rdata   : out   word_st;
        -- Segmentos dos displays, o dígito 0 nos bits 6:0 e o último nos bits mais altos (polaridade de active_low).
        o_hex     : out   std_logic_vector((7 + boolean'pos(has_dp)) * digits - 1 downto 0);
        -- Bits do ponto decimal guardados, um por dígito (zero sem has_dp).
        o_dp      : out   std_logic_vector(digits - 1 downto 0);
        -- Valor guardado no registrador do display, 4 bits por dígito.
        o_value   : out   std_logic_vector(4 * digits - 1 downto 0);
        -- Bandeira de falha gravada pelo hospedeiro ('1' = houve falha).
        o_fail    : out   std_logic
    );
end entity seg_display_shell;

architecture rtl of seg_display_shell is

    -- Clock da cadeia JTAG.
    signal tck    : std_logic;
    -- Dado serial vindo do hospedeiro.
    signal tdi    : std_logic;
    -- Dado serial para o hospedeiro.
    signal tdo    : std_logic;
    -- Registrador de instrução do Virtual JTAG.
    signal ir_in  : std_logic_vector(1 downto 0);
    -- Estado Capture-DR da cadeia virtual.
    signal st_cdr : std_logic;
    -- Estado Shift-DR da cadeia virtual.
    signal st_sdr : std_logic;
    -- Estado Update-DR da cadeia virtual.
    signal st_udr : std_logic;
    -- Estado Update-IR da cadeia virtual.
    signal st_uir : std_logic;

begin

    inst_vjtag : entity work.virtual_jtag
        generic map (
            instance_index      => 2,
            auto_instance_index => "NO",
            ir_width            => 2
        )
        port map (
            o_tck       => tck,
            o_tdi       => tdi,
            i_tdo       => tdo,
            o_ir_in     => ir_in,
            o_state_cdr => st_cdr,
            o_state_sdr => st_sdr,
            o_state_udr => st_udr,
            o_state_uir => st_uir
        );

    inst_display : entity work.seg_display
        generic map (
            digits        => digits,
            active_low    => active_low,
            group_count   => group_count,
            member_count  => member_count,
            group_sizes   => group_sizes,
            group_members => group_members,
            has_dp        => has_dp
        )
        port map (
            i_clk       => i_clk,
            i_rst       => i_rst,
            i_address   => i_address,
            i_data_in   => i_data_in,
            i_write     => i_write,
            o_rdata     => o_rdata,
            i_tck       => tck,
            i_tdi       => tdi,
            o_tdo       => tdo,
            i_ir_in     => ir_in,
            i_state_cdr => st_cdr,
            i_state_sdr => st_sdr,
            i_state_udr => st_udr,
            i_state_uir => st_uir,
            o_value     => o_value,
            o_fail      => o_fail,
            o_hex       => o_hex,
            o_dp        => o_dp
        );

end architecture rtl;
