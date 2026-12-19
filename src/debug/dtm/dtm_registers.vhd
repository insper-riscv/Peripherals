-- =============================================================================
-- Registradores de dados do Debug Transport Module
--
-- IDCODE, dtmcs, dmi e BYPASS, no domínio de TCK. Recebe os sinais de captura,
-- deslocamento e atualização do TAP (jtag_tap) ou do Virtual JTAG do
-- fabricante, e pede os acessos à DMI por uma interface de um pedido por vez
-- (dmi_cdc).
--
-- Se o hospedeiro captura ou atualiza dmi com um acesso em andamento, o DTM
-- responde "ocupado" (op = 3) e ignora os pedidos até dtmcs.dmireset.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.dtm_consts.all;

entity dtm_registers is
    generic (
        -- Valor do registrador IDCODE (o bit 0 é sempre '1').
        idcode : std_logic_vector(31 downto 0) := x"10000001"
    );
    port (
        -- Clock de teste.
        i_tck        : in    std_logic;
        -- Reset de teste, ativo em '0'.
        i_trst_n     : in    std_logic;
        -- Instrução carregada no TAP.
        i_ir         : in    std_logic_vector(IR_BITS - 1 downto 0);
        -- Captura o registrador selecionado.
        i_capture    : in    std_logic;
        -- Desloca o registrador selecionado.
        i_shift      : in    std_logic;
        -- Aplica o valor deslocado.
        i_update     : in    std_logic;
        -- Dado serial de entrada.
        i_tdi        : in    std_logic;
        -- Bit que sai do registrador selecionado.
        o_tdo        : out   std_logic;
        -- Há um acesso à DMI em andamento.
        i_busy       : in    std_logic;
        -- Dado lido pelo último acesso.
        i_rdata      : in    std_logic_vector(DMI_DBITS - 1 downto 0);
        -- Pulso: começa um acesso à DMI.
        o_req        : out   std_logic;
        -- O acesso é uma escrita.
        o_req_write  : out   std_logic;
        -- Endereço do acesso.
        o_req_addr   : out   std_logic_vector(DMI_ABITS - 1 downto 0);
        -- Dado de escrita.
        o_req_wdata  : out   std_logic_vector(DMI_DBITS - 1 downto 0)
    );
end entity dtm_registers;

architecture rtl of dtm_registers is

    -- Registrador de deslocamento, da largura do maior registrador (dmi).
    signal shift_q   : std_logic_vector(DMI_BITS - 1 downto 0)  := (others => '0');
    -- Endereço do último acesso, devolvido na captura de dmi.
    signal addr_q    : std_logic_vector(DMI_ABITS - 1 downto 0) := (others => '0');
    -- Um acesso foi pedido com outro em andamento e ainda não houve dmireset.
    signal sticky_q  : std_logic                                := '0';
    -- A captura ou a atualização atual encontra a DMI ocupada.
    signal blocked   : std_logic;
    -- A atualização pede um acesso de leitura ou escrita.
    signal dmi_start : std_logic;
    -- Valor de dtmcs.
    signal dtmcs     : std_logic_vector(DTM_REG_BITS - 1 downto 0);

begin

    blocked <= sticky_q or i_busy;

    dmi_start <= '1' when (i_update = '1' and i_ir = IR_DMI and blocked = '0' and
                              (shift_q(DMI_OPBITS - 1 downto 0) = DMI_OP_READ or
                               shift_q(DMI_OPBITS - 1 downto 0) = DMI_OP_WRITE)) else
                 '0';

    dtmcs <= (16 downto 0 => '0') & DTMCS_IDLE & sticky_q & sticky_q &
             std_logic_vector(to_unsigned(DMI_ABITS, 6)) & DTMCS_VERSION;

    proc_registers : process (i_tck, i_trst_n) is
    begin

        if i_trst_n = '0' then
            shift_q  <= (others => '0');
            addr_q   <= (others => '0');
            sticky_q <= '0';
        elsif rising_edge(i_tck) then
            if i_capture = '1' then
                shift_q <= (others => '0');

                case i_ir is

                    when IR_IDCODE =>

                        shift_q(DTM_REG_BITS - 1 downto 0) <= idcode(31 downto 1) & '1';

                    when IR_DTMCS =>

                        shift_q(DTM_REG_BITS - 1 downto 0) <= dtmcs;

                    when IR_DMI =>

                        shift_q(DMI_BITS - 1 downto DMI_DBITS + DMI_OPBITS) <= addr_q;
                        shift_q(DMI_DBITS + DMI_OPBITS - 1 downto DMI_OPBITS) <= i_rdata;
                        if blocked = '1' then
                            shift_q(DMI_OPBITS - 1 downto 0) <= DMI_STAT_BUSY;
                            sticky_q <= '1';
                        else
                            shift_q(DMI_OPBITS - 1 downto 0) <= DMI_STAT_OK;
                        end if;

                    when others =>

                        null;

                end case;

            elsif i_shift = '1' then
                shift_q <= '0' & shift_q(DMI_BITS - 1 downto 1);

                case i_ir is

                    when IR_IDCODE | IR_DTMCS =>

                        shift_q(DTM_REG_BITS - 1) <= i_tdi;

                    when IR_DMI =>

                        shift_q(DMI_BITS - 1) <= i_tdi;

                    when others =>

                        shift_q(0) <= i_tdi;

                end case;

            elsif i_update = '1' then
                if i_ir = IR_DTMCS then
                    if shift_q(DTMCS_DMIRESET_BIT) = '1' or shift_q(DTMCS_DTMHARDRESET_BIT) = '1' then
                        sticky_q <= '0';
                    end if;
                elsif i_ir = IR_DMI then
                    if i_busy = '1' and shift_q(DMI_OPBITS - 1 downto 0) /= DMI_OP_NOP then
                        sticky_q <= '1';
                    elsif dmi_start = '1' then
                        addr_q <= shift_q(DMI_BITS - 1 downto DMI_DBITS + DMI_OPBITS);
                    end if;
                end if;
            end if;
        end if;

    end process proc_registers;

    o_tdo       <= shift_q(0);
    o_req       <= dmi_start;
    o_req_write <= '1' when shift_q(DMI_OPBITS - 1 downto 0) = DMI_OP_WRITE else '0';
    o_req_addr  <= shift_q(DMI_BITS - 1 downto DMI_DBITS + DMI_OPBITS);
    o_req_wdata <= shift_q(DMI_DBITS + DMI_OPBITS - 1 downto DMI_OPBITS);

end architecture rtl;
