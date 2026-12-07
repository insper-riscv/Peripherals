-- =============================================================================
-- Registrador do display de sete segmentos com acesso do core e do hospedeiro
--
-- Guarda 4 bits por dígito (24 bits para os seis displays HEX5 a HEX0 da placa de
-- referência) que os displays mostram em hexadecimal (o de maior índice é o dígito
-- mais significativo). O número de dígitos é o generic digits, de zero a oito, e a
-- polaridade dos segmentos é o generic active_low; zero dígito deixa o módulo sem
-- registrador e sem segmento. O valor fica no registrador entre dois
-- programas, de modo que o display não pisca durante a troca.
--
-- Lado do core (clock i_clk), um acesso por pulso de i_write; a leitura é combinacional.
-- Os dígitos são reunidos em group_count grupos, cada um com uma palavra de
-- registrador em passos de 64 bytes (o grupo g na palavra 16g do endereço de palavra):
--   palavra 0 do grupo  o dígito k da lista do grupo ocupa os bits 4k+3 a 4k; a leitura
--                       devolve os dígitos do grupo e a escrita os grava
--   outras palavras     leitura: 0; escrita: ignorada
--   grupo inexistente   leitura: 0; escrita: ignorada
-- Um dígito fora de todos os grupos não tem registrador de core e fica apagado, na
-- polaridade da placa. Com um grupo que lista os dígitos de 0 a digits - 1 em ordem, o
-- módulo é o registrador único de 4*digits bits.
--
-- Ponto decimal (generic has_dp, falso por padrão): com has_dp verdadeiro cada dígito tem o oitavo
-- segmento (HEXn[7] da DE10-Lite), o bit 8n+7 de o_hex, e o bit de cada dígito do grupo fica na
-- palavra 1 do grupo (endereço de palavra 16g+1), o dígito k no bit k (1 = ponto aceso). A palavra 0
-- não muda. O registrador do ponto é só do core (o hospedeiro não o acessa), zera no reset e é
-- espelhado em o_dp. Com has_dp falso a palavra 1 lê zero, ignora a escrita e o_hex tem 7 bits por
-- dígito, como antes.
--
-- Lado do hospedeiro: a lógica de uma instância do Virtual JTAG (tck). A
-- instrução 1 seleciona um registrador de 25 bits:
--   entrada   [4*digits-1:0] valor novo; [4*digits] 1 = grava o valor, 0 = só lê
--   saída     [4*digits-1:0] valor do registrador no início da varredura
-- A instrução 2 seleciona o registrador de 2 bits da bandeira de falha:
--   entrada   [0] valor novo; [1] 1 = grava a bandeira, 0 = só lê
--   saída     [0] valor da bandeira no início da varredura
-- A bandeira não passa pelo core: o hospedeiro a liga quando um programa falha,
-- e o topo da placa a mostra em um LED. Só o hospedeiro e a reconfiguração da
-- FPGA a alteram.
-- A gravação do hospedeiro atravessa para i_clk com um toggle e dois
-- flip-flops; o valor fica parado até a varredura seguinte. Se o core grava no
-- mesmo ciclo em que a gravação do hospedeiro chega, vale o core.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

library work;
use work.config_pkg.all;
use work.gpio_pkg.all;

entity seg_display is
    generic (
        -- Número de dígitos de sete segmentos; zero deixa o módulo sem registrador e sem segmento.
        digits     : natural range 0 to 8 := 6;
        -- Segmentos acesos em nível baixo (placas DE) quando verdadeiro; falso acende em nível alto.
        active_low : boolean              := true;
        -- Grupos de dígitos (de 1 a 8); cada grupo é uma palavra de registrador em passos de 64 bytes.
        group_count   : positive range 1 to 8 := 1;
        -- Total de índices de dígito listados em group_members, a soma de group_sizes.
        member_count  : positive range 1 to 8 := 6;
        -- Dígitos de cada grupo, um campo de 8 bits por grupo: o grupo g nos bits 8g+7 a 8g. Os dois vetores não têm
        -- faixa declarada, porque o Quartus Lite recusa um generic cuja faixa depende de outro generic da lista
        -- (erros 10552 e 10556); a largura de cada um, 8 * group_count e 8 * member_count, é conferida na elaboração.
        group_sizes   : std_logic_vector                                := x"06";
        -- Índices de dígito de todos os grupos, em sequência e na ordem escrita, um campo de 8 bits por membro.
        group_members : std_logic_vector                                := x"050403020100";
        -- Dígitos de oito segmentos (com o ponto decimal) quando verdadeiro; falso, sete segmentos.
        has_dp        : boolean                                         := false
    );
    port (
        -- Clock do core.
        i_clk       : in    std_logic;
        -- Reset síncrono, ativo em nível alto.
        i_rst       : in    std_logic;
        -- Deslocamento de palavra dentro da janela do periférico.
        i_address   : in    std_logic_vector(7 downto 0);
        -- Dado escrito pelo core.
        i_data_in   : in    word_st;
        -- Pulso de escrita do core ('1' = escreve).
        i_write     : in    std_logic;
        -- Dado lido pelo core, válido no ciclo do pulso.
        o_rdata     : out   word_st;
        -- Clock da cadeia JTAG.
        i_tck       : in    std_logic;
        -- Dado serial vindo do hospedeiro.
        i_tdi       : in    std_logic;
        -- Dado serial para o hospedeiro.
        o_tdo       : out   std_logic;
        -- Registrador de instrução do Virtual JTAG.
        i_ir_in     : in    std_logic_vector(1 downto 0);
        -- Estado Capture-DR da cadeia virtual.
        i_state_cdr : in    std_logic;
        -- Estado Shift-DR da cadeia virtual.
        i_state_sdr : in    std_logic;
        -- Estado Update-DR da cadeia virtual.
        i_state_udr : in    std_logic;
        -- Estado Update-IR da cadeia virtual.
        i_state_uir : in    std_logic;
        -- Valor guardado no registrador, quatro bits por dígito.
        o_value     : out   std_logic_vector(4 * digits - 1 downto 0);
        -- Bandeira de falha gravada pelo hospedeiro ('1' = houve falha).
        o_fail      : out   std_logic;
        -- Segmentos dos displays, o dígito 0 nos bits 6:0 (7:0 com has_dp, o ponto no bit 7) e o de
        -- maior índice nos bits mais altos (polaridade de active_low).
        o_hex       : out   std_logic_vector((7 + boolean'pos(has_dp)) * digits - 1 downto 0);
        -- Bits do ponto decimal guardados, um por dígito (1 = aceso); zero sem has_dp.
        o_dp        : out   std_logic_vector(digits - 1 downto 0)
    );
end entity seg_display;

architecture rtl of seg_display is

    -- Largura do valor guardado, em bits.
    constant VALUE_BITS    : natural                                   := 4 * digits;
    -- Valor guardado, no domínio de i_clk.
    signal   value         : std_logic_vector(VALUE_BITS - 1 downto 0) := (others => '0');
    -- Segmentos dos dígitos em nível baixo (aceso em '0'), antes da polaridade do generic.
    signal   seg_low       : std_logic_vector(7 * digits - 1 downto 0);
    -- Largura de um dígito de o_hex: 7 segmentos, 8 com o ponto decimal.
    constant DIGIT_BITS    : natural                                   := 7 + boolean'pos(has_dp);
    -- Bit do ponto decimal de cada dígito (1 = aceso), no domínio de i_clk.
    signal   dp            : std_logic_vector(digits - 1 downto 0)     := (others => '0');
    -- Toggle do hospedeiro sincronizado com i_clk.
    signal   tog_sync      : std_logic_vector(0 downto 0);
    -- Último valor do toggle já aplicado em i_clk.
    signal   tog_seen      : std_logic                                 := '0';

    -- Instrução ativa do Virtual JTAG, no domínio de tck.
    signal ir        : std_logic_vector(1 downto 0)              := (others => '0');
    -- Registrador de deslocamento de 4*digits+1 bits, no domínio de tck.
    signal sr        : std_logic_vector(VALUE_BITS downto 0)     := (others => '0');
    -- Registrador de deslocamento de 2 bits da bandeira de falha, no domínio de tck.
    signal fsr       : std_logic_vector(1 downto 0)              := (others => '0');
    -- Bandeira de falha, no domínio de tck.
    signal fail_flag : std_logic                                 := '0';
    -- Bit de passagem para instruções não usadas.
    signal bypass    : std_logic                                 := '0';
    -- Valor da gravação do hospedeiro, parado até a próxima varredura.
    signal host_val  : std_logic_vector(VALUE_BITS - 1 downto 0) := (others => '0');
    -- Toggle que sinaliza uma gravação do hospedeiro, no domínio de tck.
    signal host_tog  : std_logic                                 := '0';

begin

    assert group_sizes'length = 8 * group_count
        report "seg_display: group_sizes tem " & integer'image(group_sizes'length) & " bits, e group_count pede " &
               integer'image(8 * group_count)
        severity failure;

    assert group_members'length = 8 * member_count
        report "seg_display: group_members tem " & integer'image(group_members'length) &
               " bits, e member_count pede " & integer'image(8 * member_count)
        severity failure;

    -- Leva o toggle de gravação do domínio de tck ao de i_clk.
    inst_sync_tog : entity work.synchronizer
        port map (
            i_clk  => i_clk,
            i_d(0) => host_tog,
            o_d    => tog_sync
        );

    o_value <= value;

    -- Leitura do core: só a palavra 0 de cada grupo existente tem conteúdo; o dígito k do grupo
    -- aparece nos bits 4k+3 a 4k, e um dígito fora de todos os grupos não aparece em palavra alguma.
    proc_read : process (i_address, value, dp) is

        -- Grupo endereçado.
        variable sel : natural;
        -- Índice do dígito que ocupa a posição k do grupo.
        variable m   : natural;

    begin

        o_rdata <= (others => '0');

        if digits > 0 and i_address(3 downto 0) = "0000" then
            sel := to_integer(unsigned(i_address(7 downto 4)));

            for g in 0 to group_count - 1 loop

                if sel = g then

                    for k in 0 to field_value(group_sizes, g) - 1 loop

                        m := field_value(group_members, field_sum(group_sizes, g) + k);
                        o_rdata(4 * k + 3 downto 4 * k) <= value(4 * m + 3 downto 4 * m);

                    end loop;

                end if;

            end loop;
        elsif has_dp and digits > 0 and i_address(3 downto 0) = "0001" then
            -- Palavra 1 do grupo: o ponto do dígito k do grupo no bit k.
            sel := to_integer(unsigned(i_address(7 downto 4)));

            for g in 0 to group_count - 1 loop

                if sel = g then

                    for k in 0 to field_value(group_sizes, g) - 1 loop

                        m := field_value(group_members, field_sum(group_sizes, g) + k);
                        o_rdata(k) <= dp(m);

                    end loop;

                end if;

            end loop;
        end if;

    end process proc_read;

    -- Registrador no domínio de i_clk: o core tem prioridade sobre o hospedeiro.
    proc_value_reg : process (i_clk) is

        -- Grupo endereçado.
        variable sel : natural;
        -- Índice do dígito que ocupa a posição k do grupo.
        variable m   : natural;

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                value    <= (others => '0');
                tog_seen <= tog_sync(0);
            elsif i_write = '1' and digits > 0 and i_address(3 downto 0) = "0000" then
                sel := to_integer(unsigned(i_address(7 downto 4)));

                for g in 0 to group_count - 1 loop

                    if sel = g then

                        for k in 0 to field_value(group_sizes, g) - 1 loop

                            m := field_value(group_members, field_sum(group_sizes, g) + k);
                            value(4 * m + 3 downto 4 * m) <= i_data_in(4 * k + 3 downto 4 * k);

                        end loop;

                    end if;

                end loop;

            elsif tog_sync(0) /= tog_seen then
                tog_seen <= tog_sync(0);
                value    <= host_val;
            end if;
        end if;

    end process proc_value_reg;

    -- Registrador do ponto decimal no domínio de i_clk: só o core o escreve, na palavra 1 do grupo.
    proc_dp_reg : process (i_clk) is

        -- Grupo endereçado.
        variable sel : natural;
        -- Índice do dígito que ocupa a posição k do grupo.
        variable m   : natural;

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                dp <= (others => '0');
            elsif has_dp and i_write = '1' and digits > 0 and i_address(3 downto 0) = "0001" then
                sel := to_integer(unsigned(i_address(7 downto 4)));

                for g in 0 to group_count - 1 loop

                    if sel = g then

                        for k in 0 to field_value(group_sizes, g) - 1 loop

                            m := field_value(group_members, field_sum(group_sizes, g) + k);
                            dp(m) <= i_data_in(k);

                        end loop;

                    end if;

                end loop;
            end if;
        end if;

    end process proc_dp_reg;

    o_dp <= dp;

    o_fail <= fail_flag;

    o_tdo <= sr(0) when ir = "01" else
             fsr(0) when ir = "10" else
             bypass;

    -- Lado do hospedeiro, no domínio de tck.
    proc_tck_side : process (i_tck) is
    begin

        if rising_edge(i_tck) then
            bypass <= i_tdi;
            if i_state_uir = '1' then
                ir <= i_ir_in;
            end if;
            if i_state_cdr = '1' then
                sr  <= '0' & value;
                fsr <= '0' & fail_flag;
            elsif i_state_sdr = '1' then
                sr  <= i_tdi & sr(VALUE_BITS downto 1);
                fsr <= i_tdi & fsr(1);
            elsif i_state_udr = '1' and ir = "01" and sr(VALUE_BITS) = '1' then
                host_val <= sr(VALUE_BITS - 1 downto 0);
                host_tog <= not host_tog;
            elsif i_state_udr = '1' and ir = "10" and fsr(1) = '1' then
                fail_flag <= fsr(0);
            end if;
        end if;

    end process proc_tck_side;

    gen_digits : for n in 0 to digits - 1 generate

        -- O dígito n pertence a algum grupo: mostra o seu valor; senão fica apagado.
        gen_on : if is_member(group_members, member_count, n) generate

            inst_digit : entity work.hex_to_seg7
                port map (
                    i_digit => value(4 * n + 3 downto 4 * n),
                    o_seg   => seg_low(7 * n + 6 downto 7 * n)
                );

        end generate gen_on;

        gen_off : if not is_member(group_members, member_count, n) generate
            seg_low(7 * n + 6 downto 7 * n) <= (others => '1');
        end generate gen_off;

    end generate gen_digits;

    -- A polaridade fica só aqui: o conversor acende em nível baixo e o generic escolhe o nível da placa.
    -- Cada dígito ocupa DIGIT_BITS bits de o_hex: os sete segmentos e, com has_dp, o ponto no bit 7.
    gen_out : for n in 0 to digits - 1 generate

        o_hex(DIGIT_BITS * n + 6 downto DIGIT_BITS * n) <= seg_low(7 * n + 6 downto 7 * n) when active_low else
                                                           not seg_low(7 * n + 6 downto 7 * n);

        gen_dp : if has_dp generate
            o_hex(DIGIT_BITS * n + 7) <= not dp(n) when active_low else dp(n);
        end generate gen_dp;

    end generate gen_out;

end architecture rtl;
