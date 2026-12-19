-- =============================================================================
-- Sequências de sincronização da E-Trace
--
-- Insere no fluxo, entre dois pacotes, a sequência que o encapsulamento da E-Trace pede para um decodificador achar o
-- começo de um pacote a partir de um ponto qualquer: N pacotes null.idle seguidos de um null.alignment, com
-- N = trace_sync_nulls (31 mais os bytes de tempo e de srcID). Ela entra antes do primeiro pacote depois do reset e a
-- cada 2**(8 + i_interval) bytes. Com i_interval em zero, ou na N-Trace (que marca o fim da mensagem no próprio byte),
-- o fluxo atravessa sem mudança. Enquanto a sequência sai, o produtor fica parado.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.trace_stream_pkg.all;

entity trace_sync_insert is
    generic (
        -- Protocolo do fluxo.
        trace_format : dbg_trace_format_t := DBG_TRACE_FORMAT;
        -- Bytes de carimbo de tempo no envelope de um pacote.
        time_bytes : natural := DBG_TRACE_TIME_BITS / 8;
        -- Bytes inteiros de srcID no envelope de um pacote.
        source_bytes : natural := 0
    );
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset síncrono, ativo em '1'; a próxima sequência volta a sair antes do primeiro pacote.
        i_rst : in    std_logic;
        -- Intervalo entre sequências, 2**(8 + valor) bytes; zero desliga.
        i_interval : in    std_logic_vector(2 downto 0);
        -- Fluxo de entrada.
        i_trace : in    trace_stream_t;
        -- A transferência de entrada foi aceita.
        o_trace_ready : out   std_logic;
        -- Fluxo de saída.
        o_trace : out   trace_stream_t;
        -- A transferência de saída foi aceita.
        i_trace_ready : in    std_logic
    );
end entity trace_sync_insert;

architecture rtl of trace_sync_insert is

    -- Bytes da sequência: os null.idle e o null.alignment.
    constant SYNC_BYTES : positive := trace_sync_nulls(time_bytes, source_bytes) + 1;
    -- Transferências da sequência.
    constant SYNC_BEATS : positive := (SYNC_BYTES + TRACE_STREAM_BYTES - 1) / TRACE_STREAM_BYTES;
    -- Bytes da última transferência da sequência.
    constant LAST_BYTES : positive := SYNC_BYTES - (SYNC_BEATS - 1) * TRACE_STREAM_BYTES;

    -- Dados da última transferência: zeros e o null.alignment no último byte válido.

    function last_word return trace_data_st is

        -- Palavra em montagem.
        variable value : trace_data_st := (others => '0');

    begin

        value(8 * LAST_BYTES - 1 downto 8 * LAST_BYTES - 8) := TRACE_ENCAP_NULL_ALIGN;
        return value;

    end function last_word;

    -- Bytes de pacotes desde a última sequência, saturado.
    signal count : unsigned(15 downto 0) := (others => '1');
    -- Há um pacote pela metade na saída.
    signal in_packet : std_logic := '0';
    -- Transferência da sequência em curso.
    signal beat : natural range 0 to SYNC_BEATS - 1 := 0;
    -- A inserção está ligada.
    signal enabled : std_logic;
    -- A sequência está saindo.
    signal sync_now : std_logic;
    -- A sequência começou e ainda não terminou.
    signal syncing : std_logic := '0';
    -- Já passaram bytes bastantes desde a última sequência.
    signal due : std_logic;
    -- Transferência entregue à saída neste ciclo.
    signal taken : std_logic;

begin

    enabled <= '1' when trace_format = ETRACE and i_interval /= "000" else '0';
    due     <= '1' when shift_right(count, 8 + to_integer(unsigned(i_interval))) /= 0 else '0';

    sync_now <= syncing or (enabled and due and i_trace.valid and (not in_packet));

    o_trace_ready <= i_trace_ready and (not sync_now);
    taken         <= i_trace.valid and i_trace_ready and (not sync_now);

    proc_output : process (i_trace, sync_now, beat) is
    begin

        o_trace <= i_trace;
        if sync_now = '1' then
            o_trace <= (valid => '1', last => '0', bytes => "11", data => (others => '0'));
            if beat = SYNC_BEATS - 1 then
                o_trace.last  <= '1';
                o_trace.bytes <= std_logic_vector(to_unsigned(LAST_BYTES - 1, 2));
                o_trace.data  <= last_word;
            end if;
        end if;

    end process proc_output;

    proc_state : process (i_clk) is

        -- Bytes somados pela transferência, com um bit para o estouro.
        variable total : unsigned(16 downto 0);

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                count     <= (others => '1');
                in_packet <= '0';
                beat      <= 0;
                syncing   <= '0';
            elsif sync_now = '1' then
                syncing <= '1';
                if i_trace_ready = '1' then
                    if beat = SYNC_BEATS - 1 then
                        beat    <= 0;
                        syncing <= '0';
                        count   <= (others => '0');
                    else
                        beat <= beat + 1;
                    end if;
                end if;
            elsif taken = '1' then
                in_packet <= not i_trace.last;
                total     := resize(count, 17) + resize(unsigned(i_trace.bytes), 17) + 1;
                if total(16) = '1' then
                    count <= (others => '1');
                else
                    count <= total(15 downto 0);
                end if;
            end if;
        end if;

    end process proc_state;

end architecture rtl;
