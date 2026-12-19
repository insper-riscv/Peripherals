-- =============================================================================
-- Sequenciador dos comandos abstratos do Debug Module
--
-- Executa um comando entregando instruções ao hart parado, uma por vez, pela
-- interface de instrução: primeiro a transferência de um registrador inteiro
-- (csrw 0x7B4, xN para ler e csrr xN, 0x7B4 para escrever) e depois as
-- palavras do buffer de programa, até um EBREAK ou a última palavra
-- (dmstatus.impebreak). Uma instrução que termina em exceção encerra o
-- comando com erro.
--
-- Um comando começa com i_start, e o_busy fica em '1' até a última instrução
-- terminar.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.dm_consts.all;

entity dm_abstract is
    port (
        -- Clock do sistema.
        i_clk         : in    std_logic;
        -- Reset, ativo em '1'; também usado quando o Debug Module é desativado.
        i_rst         : in    std_logic;
        -- Pulso: executa o comando descrito pelas entradas seguintes.
        i_start       : in    std_logic;
        -- O comando transfere um registrador.
        i_transfer    : in    std_logic;
        -- A transferência escreve no registrador.
        i_write       : in    std_logic;
        -- Registrador da transferência.
        i_regno       : in    std_logic_vector(4 downto 0);
        -- O buffer de programa é executado depois da transferência.
        i_postexec    : in    std_logic;
        -- Buffer de programa.
        i_progbuf     : in    progbuf_t;
        -- O comando está em andamento.
        o_busy        : out   std_logic;
        -- Pulso: uma instrução do comando terminou em exceção e ele foi encerrado.
        o_error       : out   std_logic;
        -- O hart oferece aceitar uma instrução.
        i_instr_ready : in    std_logic;
        -- Pulso: a instrução aceita terminou.
        i_instr_done  : in    std_logic;
        -- Com i_instr_done: a instrução terminou em exceção.
        i_instr_err   : in    std_logic;
        -- Há uma instrução oferecida.
        o_instr_valid : out   std_logic;
        -- Instrução oferecida.
        o_instr       : out   dm_word_st
    );
end entity dm_abstract;

architecture rtl of dm_abstract is

    -- Etapa do comando.
    type state_t is (ST_IDLE, ST_REG_ISSUE, ST_REG_WAIT, ST_PB_ISSUE, ST_PB_WAIT);

    -- Etapa atual.
    signal state_q   : state_t                               := ST_IDLE;
    -- O comando escreve no registrador.
    signal write_q   : std_logic                             := '0';
    -- Registrador da transferência.
    signal regno_q   : std_logic_vector(4 downto 0)          := (others => '0');
    -- Executar o buffer de programa depois da transferência.
    signal postexec_q : std_logic                            := '0';
    -- Palavra do buffer de programa em execução.
    signal index_q   : natural range 0 to PROGBUF_WORDS - 1  := 0;
    -- Pulso de erro.
    signal error_q   : std_logic                             := '0';
    -- Instrução de transferência do registrador.
    signal reg_instr : dm_word_st;

begin

    proc_reg_instr : process (write_q, regno_q) is
    begin

        if write_q = '1' then
            reg_instr              <= INSTR_CSRR_DATA;
            reg_instr(11 downto 7) <= regno_q;
        else
            reg_instr               <= INSTR_CSRW_DATA;
            reg_instr(19 downto 15) <= regno_q;
        end if;

    end process proc_reg_instr;

    proc_sequence : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            error_q <= '0';
            if i_rst = '1' then
                state_q <= ST_IDLE;
            else

                case state_q is

                    when ST_IDLE =>

                        if i_start = '1' then
                            write_q    <= i_write;
                            regno_q    <= i_regno;
                            postexec_q <= i_postexec;
                            index_q    <= 0;
                            if i_transfer = '1' then
                                state_q <= ST_REG_ISSUE;
                            elsif i_postexec = '1' then
                                state_q <= ST_PB_ISSUE;
                            end if;
                        end if;

                    when ST_REG_ISSUE =>

                        if i_instr_ready = '1' then
                            state_q <= ST_REG_WAIT;
                        end if;

                    when ST_REG_WAIT =>

                        if i_instr_done = '1' then
                            if i_instr_err = '1' then
                                error_q <= '1';
                                state_q <= ST_IDLE;
                            elsif postexec_q = '1' then
                                state_q <= ST_PB_ISSUE;
                            else
                                state_q <= ST_IDLE;
                            end if;
                        end if;

                    when ST_PB_ISSUE =>

                        if i_instr_ready = '1' then
                            state_q <= ST_PB_WAIT;
                        end if;

                    when ST_PB_WAIT =>

                        if i_instr_done = '1' then
                            if i_instr_err = '1' then
                                error_q <= '1';
                                state_q <= ST_IDLE;
                            elsif i_progbuf(index_q) = INSTR_EBREAK or index_q = PROGBUF_WORDS - 1 then
                                state_q <= ST_IDLE;
                            else
                                index_q <= index_q + 1;
                                state_q <= ST_PB_ISSUE;
                            end if;
                        end if;

                end case;

            end if;
        end if;

    end process proc_sequence;

    o_busy        <= '0' when state_q = ST_IDLE else '1';
    o_error       <= error_q;
    o_instr_valid <= '1' when (state_q = ST_REG_ISSUE or state_q = ST_PB_ISSUE) else '0';
    o_instr       <= reg_instr when state_q = ST_REG_ISSUE or state_q = ST_REG_WAIT else i_progbuf(index_q);

end architecture rtl;
