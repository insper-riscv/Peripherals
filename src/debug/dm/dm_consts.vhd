-- =============================================================================
-- Constantes do Debug Module
--
-- Endereços da Debug Module Interface (DMI), campos dos registradores e
-- codificações que o Debug Module monta para o hart, da RISC-V Debug
-- Specification 1.0. O Debug Module não usa ROM: ele entrega instruções ao
-- hart parado, uma por vez, e troca o dado pelo CSR 0x7B4, o espelho de data0.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

package dm_consts is

    -- Palavras do buffer de programa (abstractcs.progbufsize).
    constant PROGBUF_WORDS : natural := 8;
    -- Largura de um registrador da DMI e de uma instrução.
    constant DM_WORD_BITS : natural := 32;
    -- Palavra de um registrador da DMI ou de uma instrução.
    subtype dm_word_st is std_logic_vector(DM_WORD_BITS - 1 downto 0);
    -- Buffer de programa.
    type progbuf_t is array (0 to PROGBUF_WORDS - 1) of dm_word_st;

    -- Endereço de data0.
    constant DM_DATA0        : std_logic_vector(6 downto 0) := 7x"04";
    -- Endereço de dmcontrol.
    constant DM_DMCONTROL    : std_logic_vector(6 downto 0) := 7x"10";
    -- Endereço de dmstatus.
    constant DM_DMSTATUS     : std_logic_vector(6 downto 0) := 7x"11";
    -- Endereço de hartinfo.
    constant DM_HARTINFO     : std_logic_vector(6 downto 0) := 7x"12";
    -- Endereço de abstractcs.
    constant DM_ABSTRACTCS   : std_logic_vector(6 downto 0) := 7x"16";
    -- Endereço de command.
    constant DM_COMMAND      : std_logic_vector(6 downto 0) := 7x"17";
    -- Endereço de abstractauto.
    constant DM_ABSTRACTAUTO : std_logic_vector(6 downto 0) := 7x"18";
    -- Endereço de progbuf0; as palavras seguintes vêm em sequência.
    constant DM_PROGBUF0     : std_logic_vector(6 downto 0) := 7x"20";
    -- Endereço de haltsum0.
    constant DM_HALTSUM0     : std_logic_vector(6 downto 0) := 7x"40";

    -- dmcontrol.haltreq.
    constant DMC_HALTREQ_BIT         : natural := 31;
    -- dmcontrol.resumereq.
    constant DMC_RESUMEREQ_BIT       : natural := 30;
    -- dmcontrol.ackhavereset.
    constant DMC_ACKHAVERESET_BIT    : natural := 28;
    -- dmcontrol.setresethaltreq.
    constant DMC_SETRESETHALTREQ_BIT : natural := 3;
    -- dmcontrol.clrresethaltreq.
    constant DMC_CLRRESETHALTREQ_BIT : natural := 2;
    -- dmcontrol.ndmreset.
    constant DMC_NDMRESET_BIT        : natural := 1;
    -- dmcontrol.dmactive.
    constant DMC_DMACTIVE_BIT        : natural := 0;

    -- dmstatus.version para a especificação 1.0.
    constant DMS_VERSION : std_logic_vector(3 downto 0) := "0011";

    -- hartinfo: nscratch = 2, dataaccess = 0, datasize = 1 e dataaddr = 0x7B4 (o CSR que espelha data0).
    constant HARTINFO_VALUE : dm_word_st := x"002017B4";

    -- abstractcs.datacount.
    constant DATA_COUNT : natural := 1;

    -- cmderr: nenhum erro.
    constant CMDERR_NONE       : std_logic_vector(2 downto 0) := "000";
    -- cmderr: acesso com um comando em andamento.
    constant CMDERR_BUSY       : std_logic_vector(2 downto 0) := "001";
    -- cmderr: comando não suportado.
    constant CMDERR_NOTSUP     : std_logic_vector(2 downto 0) := "010";
    -- cmderr: exceção ao executar o comando.
    constant CMDERR_EXCEPTION  : std_logic_vector(2 downto 0) := "011";
    -- cmderr: o hart não está parado.
    constant CMDERR_HALTRESUME : std_logic_vector(2 downto 0) := "100";

    -- command.cmdtype do acesso a registrador.
    constant CMDTYPE_ACCESS_REGISTER : std_logic_vector(7 downto 0) := x"00";
    -- command.aarsize de 32 bits.
    constant AARSIZE_32              : std_logic_vector(2 downto 0) := "010";
    -- command.aarpostincrement.
    constant CMD_POSTINCREMENT_BIT   : natural := 19;
    -- command.postexec.
    constant CMD_POSTEXEC_BIT        : natural := 18;
    -- command.transfer.
    constant CMD_TRANSFER_BIT        : natural := 17;
    -- command.write.
    constant CMD_WRITE_BIT           : natural := 16;
    -- Parte alta do regno de um registrador inteiro (0x1000 a 0x101F).
    constant REGNO_GPR_PREFIX        : std_logic_vector(10 downto 0) := "00010000000";

    -- csrrs x0, 0x7B4, x0: os campos rd e rs1 recebem o registrador de um acesso.
    constant INSTR_CSRR_DATA : dm_word_st := x"7B402073";
    -- csrrw x0, 0x7B4, x0.
    constant INSTR_CSRW_DATA : dm_word_st := x"7B401073";
    -- ebreak, que encerra o buffer de programa.
    constant INSTR_EBREAK    : dm_word_st := x"00100073";

end package dm_consts;
