-- =============================================================================
-- Debug Module de um hart
--
-- Registradores da RISC-V Debug Specification 1.0 atendidos pela Debug Module
-- Interface (DMI), controle de parada, retomada e reset do hart e comandos
-- abstratos de acesso a registrador inteiro, com buffer de programa de 8
-- palavras, ebreak implícito e abstractauto. A memória e os CSRs são
-- acessados pelo depurador com o buffer de programa.
--
-- Não há ROM de depuração: o hart parado executa as instruções que o Debug
-- Module entrega (dm_abstract) e troca o dado com data0 pelo CSR 0x7B4.
--
-- A DMI é atendida em um ciclo: o_dmi_rdata é a leitura do endereço
-- apresentado com i_dmi_valid, e a escrita vale na borda seguinte.
--
-- i_rst é o reset de energização: o reset que o próprio Debug Module pede
-- (o_ndmreset) não pode chegar a ele.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.dm_consts.all;

entity debug_module is
    port (
        -- Clock do sistema, o mesmo do hart.
        i_clk              : in    std_logic;
        -- Reset de energização, ativo em '1'.
        i_rst              : in    std_logic;
        -- Há um acesso à DMI neste ciclo.
        i_dmi_valid        : in    std_logic;
        -- O acesso é uma escrita.
        i_dmi_write        : in    std_logic;
        -- Endereço do acesso.
        i_dmi_addr         : in    std_logic_vector(6 downto 0);
        -- Dado de escrita.
        i_dmi_wdata        : in    dm_word_st;
        -- Dado lido no endereço apresentado.
        o_dmi_rdata        : out   dm_word_st;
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
        o_instr            : out   dm_word_st;
        -- O hart aceita a instrução.
        i_instr_ready      : in    std_logic;
        -- Pulso: a instrução aceita terminou.
        i_instr_done       : in    std_logic;
        -- Com i_instr_done: a instrução terminou em exceção.
        i_instr_err        : in    std_logic;
        -- Valor de data0, lido pelo hart no CSR 0x7B4.
        o_data             : out   dm_word_st;
        -- Valor escrito pelo hart no CSR 0x7B4.
        i_data             : in    dm_word_st;
        -- Pulso de escrita de data0 pelo hart.
        i_data_we          : in    std_logic;
        -- Reset do restante do sistema, sem o Debug Module.
        o_ndmreset         : out   std_logic
    );
end entity debug_module;

architecture rtl of debug_module is

    -- Índice do primeiro registrador do buffer de programa na DMI.
    constant PROGBUF_FIRST : natural := to_integer(unsigned(DM_PROGBUF0));

    -- dmcontrol.dmactive.
    signal active_q       : std_logic                    := '0';
    -- dmcontrol.haltreq.
    signal haltreq_q      : std_logic                    := '0';
    -- Retomada pedida e ainda não atendida.
    signal resumereq_q    : std_logic                    := '0';
    -- dmstatus.allresumeack.
    signal resumeack_q    : std_logic                    := '0';
    -- Parada no reset pedida.
    signal resethalt_q    : std_logic                    := '0';
    -- Pulso de reconhecimento de reset.
    signal ackreset_q     : std_logic                    := '0';
    -- dmcontrol.ndmreset.
    signal ndmreset_q     : std_logic                    := '0';
    -- data0.
    signal data_q         : dm_word_st                   := (others => '0');
    -- Buffer de programa.
    signal progbuf_q      : progbuf_t                    := (others => (others => '0'));
    -- abstractcs.cmderr.
    signal cmderr_q       : std_logic_vector(2 downto 0) := CMDERR_NONE;
    -- Último command escrito, repetido pelo abstractauto.
    signal command_q      : dm_word_st                   := (others => '0');
    -- abstractauto.autoexecdata0.
    signal autodata_q     : std_logic                    := '0';
    -- abstractauto.autoexecprogbuf.
    signal autoprog_q     : std_logic_vector(PROGBUF_WORDS - 1 downto 0) := (others => '0');
    -- Pulso que começa o comando no sequenciador.
    signal start_q        : std_logic                    := '0';
    -- Reset do sequenciador.
    signal abstract_rst   : std_logic;
    -- O sequenciador está executando.
    signal running_cmd    : std_logic;
    -- Há um comando pedido ou em execução (abstractcs.busy).
    signal busy           : std_logic;
    -- Pulso de erro do sequenciador.
    signal cmd_error      : std_logic;
    -- Escrita na DMI com o Debug Module ativo.
    signal wr             : std_logic;
    -- Leitura na DMI com o Debug Module ativo.
    signal rd             : std_logic;
    -- O endereço é data0.
    signal sel_data       : std_logic;
    -- O endereço cai no buffer de programa.
    signal sel_progbuf    : std_logic;
    -- Palavra do buffer de programa endereçada.
    signal pb_index       : natural range 0 to PROGBUF_WORDS - 1;
    -- O hart não está parado nem rodando (em reset).
    signal unavail        : std_logic;
    -- Valor lido de dmstatus.
    signal dmstatus       : dm_word_st;
    -- Valor lido de dmcontrol.
    signal dmcontrol      : dm_word_st;
    -- Valor lido de abstractcs.
    signal abstractcs     : dm_word_st;
    -- Valor lido de abstractauto.
    signal abstractauto   : dm_word_st;
    -- Comando que o acesso atual executa: o que se escreve agora ou o último.
    signal cmd_word       : dm_word_st;
    -- O acesso atual pede a execução de um comando.
    signal cmd_request    : std_logic;
    -- O comando pedido é suportado.
    signal cmd_supported  : std_logic;

begin

    wr <= i_dmi_valid and i_dmi_write and active_q;
    rd <= i_dmi_valid and (not i_dmi_write) and active_q;

    sel_data    <= '1' when i_dmi_addr = DM_DATA0 else '0';
    sel_progbuf <= '1' when (to_integer(unsigned(i_dmi_addr)) >= PROGBUF_FIRST and
                                to_integer(unsigned(i_dmi_addr)) < PROGBUF_FIRST + PROGBUF_WORDS) else
                   '0';
    pb_index    <= to_integer(unsigned(i_dmi_addr(2 downto 0)));

    busy    <= running_cmd or start_q;
    unavail <= (not i_halted) and (not i_running);

    -- ---------------------------------------------------------------------------
    -- Pedido de comando: escrita em command ou acesso com abstractauto
    -- ---------------------------------------------------------------------------

    cmd_word <= i_dmi_wdata when i_dmi_addr = DM_COMMAND else command_q;

    cmd_request <= '1' when (wr = '1' and i_dmi_addr = DM_COMMAND) or
                                ((wr = '1' or rd = '1') and
                                    ((sel_data = '1' and autodata_q = '1') or
                                        (sel_progbuf = '1' and autoprog_q(pb_index) = '1'))) else
                   '0';

    cmd_supported <= '1' when (cmd_word(31 downto 24) = CMDTYPE_ACCESS_REGISTER and
                                  cmd_word(CMD_POSTINCREMENT_BIT) = '0' and
                                  (cmd_word(CMD_TRANSFER_BIT) = '0' or
                                      (cmd_word(22 downto 20) = AARSIZE_32 and
                                          cmd_word(15 downto 5) = REGNO_GPR_PREFIX))) else
                     '0';

    -- ---------------------------------------------------------------------------
    -- Leitura
    -- ---------------------------------------------------------------------------

    proc_status : process (all) is
    begin

        dmstatus              <= (others => '0');
        dmstatus(3 downto 0)  <= DMS_VERSION;
        -- hasresethaltreq, authenticated e impebreak.
        dmstatus(5)           <= '1';
        dmstatus(7)           <= '1';
        dmstatus(22)          <= '1';
        -- Com um só hart, os bits any e all são iguais.
        dmstatus(9 downto 8)  <= (others => i_halted);
        dmstatus(11 downto 10) <= (others => i_running);
        dmstatus(13 downto 12) <= (others => unavail);
        dmstatus(17 downto 16) <= (others => resumeack_q);
        dmstatus(19 downto 18) <= (others => i_havereset);
        dmstatus(24)          <= ndmreset_q;

    end process proc_status;

    proc_control_read : process (all) is
    begin

        dmcontrol                   <= (others => '0');
        dmcontrol(DMC_NDMRESET_BIT) <= ndmreset_q;
        dmcontrol(DMC_DMACTIVE_BIT) <= active_q;

        abstractcs               <= (others => '0');
        abstractcs(3 downto 0)   <= std_logic_vector(to_unsigned(DATA_COUNT, 4));
        abstractcs(10 downto 8)  <= cmderr_q;
        abstractcs(12)           <= busy;
        abstractcs(28 downto 24) <= std_logic_vector(to_unsigned(PROGBUF_WORDS, 5));

        abstractauto                                    <= (others => '0');
        abstractauto(0)                                 <= autodata_q;
        abstractauto(16 + PROGBUF_WORDS - 1 downto 16)  <= autoprog_q;

    end process proc_control_read;

    proc_read : process (all) is
    begin

        o_dmi_rdata <= (others => '0');

        case i_dmi_addr is

            when DM_DMCONTROL =>

                o_dmi_rdata <= dmcontrol;

            when DM_DMSTATUS =>

                o_dmi_rdata <= dmstatus;

            when DM_HARTINFO =>

                o_dmi_rdata <= HARTINFO_VALUE;

            when DM_ABSTRACTCS =>

                o_dmi_rdata <= abstractcs;

            when DM_ABSTRACTAUTO =>

                o_dmi_rdata <= abstractauto;

            when DM_DATA0 =>

                o_dmi_rdata <= data_q;

            when DM_HALTSUM0 =>

                o_dmi_rdata(0) <= i_halted;

            when others =>

                if sel_progbuf = '1' then
                    o_dmi_rdata <= progbuf_q(pb_index);
                end if;

        end case;

        -- Desativado, o Debug Module só responde dmcontrol.
        if active_q = '0' and i_dmi_addr /= DM_DMCONTROL then
            o_dmi_rdata <= (others => '0');
        end if;

    end process proc_read;

    -- ---------------------------------------------------------------------------
    -- Controle do hart (dmcontrol)
    -- ---------------------------------------------------------------------------

    proc_hart_control : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            ackreset_q <= '0';
            if i_resumeack = '1' then
                resumereq_q <= '0';
                resumeack_q <= '1';
            end if;
            if i_dmi_valid = '1' and i_dmi_write = '1' and i_dmi_addr = DM_DMCONTROL then
                active_q   <= i_dmi_wdata(DMC_DMACTIVE_BIT);
                haltreq_q  <= i_dmi_wdata(DMC_HALTREQ_BIT);
                ndmreset_q <= i_dmi_wdata(DMC_NDMRESET_BIT);
                ackreset_q <= i_dmi_wdata(DMC_ACKHAVERESET_BIT);
                if i_dmi_wdata(DMC_SETRESETHALTREQ_BIT) = '1' then
                    resethalt_q <= '1';
                elsif i_dmi_wdata(DMC_CLRRESETHALTREQ_BIT) = '1' then
                    resethalt_q <= '0';
                end if;
                if i_dmi_wdata(DMC_RESUMEREQ_BIT) = '1' and i_dmi_wdata(DMC_HALTREQ_BIT) = '0' and i_halted = '1' then
                    resumereq_q <= '1';
                    resumeack_q <= '0';
                end if;
            end if;
            -- Desativar o Debug Module zera todo o controle.
            if i_rst = '1' or (i_dmi_valid = '1' and i_dmi_write = '1' and i_dmi_addr = DM_DMCONTROL and
                               i_dmi_wdata(DMC_DMACTIVE_BIT) = '0') then
                active_q    <= '0';
                haltreq_q   <= '0';
                resumereq_q <= '0';
                resumeack_q <= '0';
                resethalt_q <= '0';
                ackreset_q  <= '0';
                ndmreset_q  <= '0';
            end if;
        end if;

    end process proc_hart_control;

    -- ---------------------------------------------------------------------------
    -- Comandos abstratos
    -- ---------------------------------------------------------------------------

    proc_abstract : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            start_q <= '0';
            if i_data_we = '1' then
                data_q <= i_data;
            end if;
            if cmd_error = '1' and cmderr_q = CMDERR_NONE then
                cmderr_q <= CMDERR_EXCEPTION;
            end if;
            if busy = '1' then
                -- Com um comando em andamento, escrever nos registradores do comando ou ler data0 e o buffer de
                -- programa é recusado e marcado em cmderr.
                if ((wr = '1' and (i_dmi_addr = DM_COMMAND or i_dmi_addr = DM_ABSTRACTCS or
                                   i_dmi_addr = DM_ABSTRACTAUTO)) or
                    ((wr = '1' or rd = '1') and (sel_data = '1' or sel_progbuf = '1'))) and
                   cmderr_q = CMDERR_NONE and cmd_error = '0' then
                    cmderr_q <= CMDERR_BUSY;
                end if;
            else
                if wr = '1' then
                    if i_dmi_addr = DM_ABSTRACTCS then
                        cmderr_q <= cmderr_q and (not i_dmi_wdata(10 downto 8));
                    elsif i_dmi_addr = DM_ABSTRACTAUTO then
                        autodata_q <= i_dmi_wdata(0);
                        autoprog_q <= i_dmi_wdata(16 + PROGBUF_WORDS - 1 downto 16);
                    elsif sel_data = '1' then
                        data_q <= i_dmi_wdata;
                    elsif sel_progbuf = '1' then
                        progbuf_q(pb_index) <= i_dmi_wdata;
                    end if;
                end if;
                if cmd_request = '1' and cmderr_q = CMDERR_NONE and cmd_error = '0' then
                    command_q <= cmd_word;
                    if i_halted = '0' then
                        cmderr_q <= CMDERR_HALTRESUME;
                    elsif cmd_supported = '0' then
                        cmderr_q <= CMDERR_NOTSUP;
                    else
                        start_q <= '1';
                    end if;
                end if;
            end if;
            if i_rst = '1' or active_q = '0' then
                data_q     <= (others => '0');
                progbuf_q  <= (others => (others => '0'));
                cmderr_q   <= CMDERR_NONE;
                command_q  <= (others => '0');
                autodata_q <= '0';
                autoprog_q <= (others => '0');
                start_q    <= '0';
            end if;
        end if;

    end process proc_abstract;

    abstract_rst <= i_rst or (not active_q);

    inst_abstract : entity work.dm_abstract
        port map (
            i_clk         => i_clk,
            i_rst         => abstract_rst,
            i_start       => start_q,
            i_transfer    => command_q(CMD_TRANSFER_BIT),
            i_write       => command_q(CMD_WRITE_BIT),
            i_regno       => command_q(4 downto 0),
            i_postexec    => command_q(CMD_POSTEXEC_BIT),
            i_progbuf     => progbuf_q,
            o_busy        => running_cmd,
            o_error       => cmd_error,
            i_instr_ready => i_instr_ready,
            i_instr_done  => i_instr_done,
            i_instr_err   => i_instr_err,
            o_instr_valid => o_instr_valid,
            o_instr       => o_instr
        );

    o_haltreq      <= haltreq_q;
    o_resumereq    <= resumereq_q;
    o_resethaltreq <= resethalt_q;
    o_ackhavereset <= ackreset_q;
    o_ndmreset     <= ndmreset_q;
    o_data         <= data_q;

end architecture rtl;
