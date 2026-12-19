-- =============================================================================
-- Constantes do Debug Transport Module (DTM) sobre JTAG
--
-- Instruções do TAP, larguras e campos dos registradores dtmcs e dmi da RISC-V
-- Debug Specification 1.0, capítulo "JTAG Debug Transport Module".
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

package dtm_consts is

    -- Largura do registrador de instrução do TAP.
    constant IR_BITS : natural := 5;

    -- Instrução que seleciona o registrador IDCODE.
    constant IR_IDCODE : std_logic_vector(IR_BITS - 1 downto 0) := "00001";
    -- Instrução que seleciona o registrador dtmcs.
    constant IR_DTMCS  : std_logic_vector(IR_BITS - 1 downto 0) := "10000";
    -- Instrução que seleciona o registrador dmi.
    constant IR_DMI    : std_logic_vector(IR_BITS - 1 downto 0) := "10001";

    -- Largura do endereço da Debug Module Interface (DMI).
    constant DMI_ABITS : natural := 7;
    -- Largura do dado da DMI.
    constant DMI_DBITS : natural := 32;
    -- Largura do campo op do registrador dmi.
    constant DMI_OPBITS : natural := 2;
    -- Largura do registrador dmi: endereço, dado e operação.
    constant DMI_BITS : natural := DMI_ABITS + DMI_DBITS + DMI_OPBITS;
    -- Largura dos registradores dtmcs e IDCODE.
    constant DTM_REG_BITS : natural := 32;

    -- Campo op na escrita: nenhuma operação.
    constant DMI_OP_NOP   : std_logic_vector(DMI_OPBITS - 1 downto 0) := "00";
    -- Campo op na escrita: leitura.
    constant DMI_OP_READ  : std_logic_vector(DMI_OPBITS - 1 downto 0) := "01";
    -- Campo op na escrita: escrita.
    constant DMI_OP_WRITE : std_logic_vector(DMI_OPBITS - 1 downto 0) := "10";
    -- Campo op na captura: a operação anterior terminou bem.
    constant DMI_STAT_OK   : std_logic_vector(DMI_OPBITS - 1 downto 0) := "00";
    -- Campo op na captura: uma operação foi pedida com outra em andamento.
    constant DMI_STAT_BUSY : std_logic_vector(DMI_OPBITS - 1 downto 0) := "11";

    -- Valor de dtmcs.version para a especificação 1.0.
    constant DTMCS_VERSION : std_logic_vector(3 downto 0) := "0001";
    -- Ciclos de Run-Test/Idle que o DTM sugere ao hospedeiro (dtmcs.idle).
    constant DTMCS_IDLE    : std_logic_vector(2 downto 0) := "001";
    -- Posição de dtmcs.dmireset.
    constant DTMCS_DMIRESET_BIT     : natural := 16;
    -- Posição de dtmcs.dtmhardreset.
    constant DTMCS_DTMHARDRESET_BIT : natural := 17;

end package dtm_consts;
