-- =============================================================================
-- Destino de trace em RAM própria
--
-- Componente RAM Sink da Trace Control Interface 1.0 no modo SRAM. Guarda o fluxo de trace numa RAM circular de
-- buffer_bytes bytes, o primeiro byte nos bits baixos da palavra, e entrega o conteúdo palavra a palavra por trRamData.
-- O mapa é o do trace_control_pkg num bloco de 4 KiB, com i_address em palavras: trRamControl, trRamImpl,
-- trRamStartLow (zero), trRamLimitLow (buffer_bytes - 4), trRamWPLow, trRamRPLow e trRamData.
--
-- Uma palavra é escrita a cada quatro bytes. Ao desligar (trRamEnable em 0), a palavra incompleta é completada com o
-- byte de ociosidade do protocolo. Depois de escrever a última palavra o ponteiro volta ao começo e liga trRamWrap; com
-- trRamStopOnWrap o destino se desliga e o resto é descartado. Na E-Trace o destino insere as sequências de
-- sincronização no intervalo de trRamAsyncFreq, que não aceita zero (o decodificador precisa delas depois da volta).
-- O destino nunca segura o produtor, salvo enquanto insere uma sequência.
--
-- Desligado, o destino consome e descarta o fluxo, sempre em pacotes inteiros.
--
-- trRamData é lido no pulso de i_read, que avança trRamRP; o dado é o da posição que trRamRP apontava. A leitura vale
-- com o trace ligado, mas o conteúdo então pode ser sobrescrito entre duas leituras.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.utils_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_ram_sink is
    generic (
        -- Tamanho da RAM em bytes, uma potência de dois de pelo menos 64.
        buffer_bytes : positive := pick(DBG_TRACE_RAM_KB > 0, DBG_TRACE_RAM_KB, 1) * 1024;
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
        -- Reset síncrono, ativo em '1'.
        i_rst : in    std_logic;

        -- Endereço de palavra dentro do bloco de 4 KiB.
        i_address : in    std_logic_vector(TR_COMPONENT_ADDR_WIDTH - 3 downto 0);
        -- Dado de escrita vindo do processador.
        i_data_in : in    word_st;
        -- Pulso de escrita.
        i_write : in    std_logic;
        -- Pulso de leitura, que avança trRamRP em trRamData.
        i_read : in    std_logic;
        -- Dado de leitura.
        o_data_out : out   word_st;

        -- Fluxo de trace a guardar.
        i_trace : in    trace_stream_t;
        -- A transferência foi aceita.
        o_trace_ready : out   std_logic
    );
end entity trace_ram_sink;

architecture rtl of trace_ram_sink is

    -- Palavras da RAM.
    constant WORDS : positive := buffer_bytes / 4;
    -- Bits do índice de palavra.
    constant INDEX_BITS : positive := log2_exact(WORDS);
    -- Intervalo de sincronização depois de ligar o componente.
    constant ASYNC_RESET : std_logic_vector(2 downto 0) := "00" & to_sl(trace_format = ETRACE);

    -- Índice de registrador de cada deslocamento em bytes do mapa.
    constant REG_CONTROL : natural := TR_RAM_CONTROL / 4;
    -- Índice de trRamImpl.
    constant REG_IMPL : natural := TR_RAM_IMPL / 4;
    -- Índice de trRamLimitLow.
    constant REG_LIMIT : natural := TR_RAM_LIMIT_LOW / 4;
    -- Índice de trRamWPLow.
    constant REG_WP : natural := TR_RAM_WP_LOW / 4;
    -- Índice de trRamRPLow.
    constant REG_RP : natural := TR_RAM_RP_LOW / 4;
    -- Índice de trRamData.
    constant REG_DATA : natural := TR_RAM_DATA / 4;

    -- Memória do trace.
    type ram_t is array (0 to WORDS - 1) of std_logic_vector(31 downto 0);

    -- Palavras gravadas.
    signal ram : ram_t := (others => (others => '0'));
    -- Palavra lida em trRamRP.
    signal ram_q : std_logic_vector(31 downto 0) := (others => '0');
    -- trRamActive.
    signal active : std_logic := '0';
    -- trRamEnable.
    signal enable : std_logic := '0';
    -- trRamStopOnWrap.
    signal stop_on_wrap : std_logic := '0';
    -- trRamAsyncFreq.
    signal async_freq : std_logic_vector(2 downto 0) := ASYNC_RESET;
    -- Próxima palavra a escrever.
    signal wp : unsigned(INDEX_BITS - 1 downto 0) := (others => '0');
    -- trRamWrap.
    signal wrapped : std_logic := '0';
    -- Palavra visível em trRamData.
    signal rp : unsigned(INDEX_BITS - 1 downto 0) := (others => '0');
    -- trRamRP do ciclo seguinte, o endereço de leitura da RAM.
    signal rp_next : unsigned(INDEX_BITS - 1 downto 0);
    -- Bytes ainda sem palavra, o mais antigo nos bits baixos.
    signal pack : std_logic_vector(31 downto 0) := (others => '0');
    -- Quantos bytes há em pack.
    signal pack_count : natural range 0 to 3 := 0;
    -- Escrita na RAM neste ciclo.
    signal ram_we : std_logic;
    -- Palavra escrita na RAM.
    signal ram_wd : std_logic_vector(31 downto 0);
    -- Fluxo depois da porta.
    signal gated : trace_stream_t;
    -- A sincronização aceita a transferência da porta.
    signal gated_ready : std_logic;
    -- Fluxo a gravar, com as sequências de sincronização.
    signal synced : trace_stream_t;
    -- Um pacote está sendo gravado pela metade.
    signal gate_busy : std_logic;
    -- A porta está aberta.
    signal gate_open : std_logic;
    -- Reset do caminho do fluxo.
    signal stream_rst : std_logic;
    -- Índice do registrador endereçado.
    signal reg : natural range 0 to 2 ** (TR_COMPONENT_ADDR_WIDTH - 2) - 1;
    -- Os bytes empacotados depois de somar a transferência corrente.
    signal merged : std_logic_vector(63 downto 0);
    -- Quantos bytes há em merged.
    signal merged_count : natural range 0 to 7;
    -- A palavra incompleta deve ser completada e gravada.
    signal flush : std_logic;
    -- O destino não retém trace.
    signal empty : std_logic;
    -- Valor de leitura de 32 bits.
    signal data_out : std_logic_vector(31 downto 0);

begin

    assert buffer_bytes >= 64 and is_power_of_two(buffer_bytes)
        report "buffer_bytes deve ser uma potência de dois de pelo menos 64"
        severity failure;

    reg        <= to_integer(unsigned(i_address));
    stream_rst <= i_rst or not active;
    gate_open  <= active and enable;

    inst_gate : entity work.trace_gate
        port map (
            i_clk         => i_clk,
            i_rst         => i_rst,
            i_open        => gate_open,
            i_trace       => i_trace,
            o_trace_ready => o_trace_ready,
            o_trace       => gated,
            i_trace_ready => gated_ready,
            o_busy        => gate_busy
        );

    inst_sync : entity work.trace_sync_insert
        generic map (
            trace_format => trace_format,
            time_bytes   => time_bytes,
            source_bytes => source_bytes
        )
        port map (
            i_clk         => i_clk,
            i_rst         => stream_rst,
            i_interval    => async_freq,
            i_trace       => gated,
            o_trace_ready => gated_ready,
            o_trace       => synced,
            i_trace_ready => '1'
        );

    -- Junta os bytes da transferência aos que sobraram.
    proc_merge : process (pack, pack_count, synced) is

        -- Bytes em montagem.
        variable value : std_logic_vector(63 downto 0);
        -- Quantos são.
        variable total : natural range 0 to 7;

    begin

        value := (others => '0');
        for i in 0 to 2 loop

            if i < pack_count then
                value(8 * i + 7 downto 8 * i) := pack(8 * i + 7 downto 8 * i);
            end if;

        end loop;

        total := pack_count;
        if synced.valid = '1' then
            for i in 0 to 3 loop

                if i <= to_integer(unsigned(synced.bytes)) then
                    value(8 * total + 7 downto 8 * total) := synced.data(8 * i + 7 downto 8 * i);
                    total := total + 1;
                end if;

            end loop;

        end if;

        merged       <= value;
        merged_count <= total;

    end process proc_merge;

    flush <= '1' when enable = '0' and gate_busy = '0' and synced.valid = '0' and pack_count > 0 else '0';
    empty <= '1' when pack_count = 0 and gate_busy = '0' and synced.valid = '0' else '0';
    ram_we <= active when merged_count >= 4 or flush = '1' else '0';

    proc_word : process (merged, flush) is

        -- Palavra em montagem.
        variable value : std_logic_vector(31 downto 0);
        -- Byte de ociosidade do protocolo.
        variable idle : trace_byte_st;

    begin

        value := merged(31 downto 0);
        if flush = '1' then
            idle := trace_idle_byte(trace_format);
            for i in 1 to 3 loop

                if i >= pack_count then
                    value(8 * i + 7 downto 8 * i) := idle;
                end if;

            end loop;

        end if;

        ram_wd <= value;

    end process proc_word;

    proc_rp_next : process (rp, reg, i_write, i_read, i_data_in) is
    begin

        rp_next <= rp;
        if i_write = '1' and reg = REG_RP then
            rp_next <= unsigned(i_data_in(INDEX_BITS + 1 downto 2));
        elsif i_read = '1' and reg = REG_DATA then
            rp_next <= rp + 1;
        end if;

    end process proc_rp_next;

    proc_ram : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            if ram_we = '1' then
                ram(to_integer(wp)) <= ram_wd;
            end if;
            ram_q <= ram(to_integer(rp_next));
        end if;

    end process proc_ram;

    proc_state : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            if i_rst = '1' or active = '0' then
                enable       <= '0';
                stop_on_wrap <= '0';
                async_freq   <= ASYNC_RESET;
                wp           <= (others => '0');
                rp           <= (others => '0');
                wrapped      <= '0';
                pack         <= (others => '0');
                pack_count   <= 0;
                -- Só a escrita de trRamActive vale com o componente desligado.
                active <= '0';
                if i_rst = '0' and i_write = '1' and reg = REG_CONTROL then
                    active <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                end if;
            else
                rp <= rp_next;

                if ram_we = '1' then
                    wp <= wp + 1;
                    if wp = WORDS - 1 then
                        wrapped <= '1';
                    end if;
                end if;

                if flush = '1' then
                    pack_count <= 0;
                elsif merged_count >= 4 then
                    pack       <= merged(63 downto 32);
                    pack_count <= merged_count - 4;
                else
                    pack       <= merged(31 downto 0);
                    pack_count <= merged_count;
                end if;

                if i_write = '1' then
                    if reg = REG_CONTROL then
                        active       <= i_data_in(TR_CONTROL_ACTIVE_BIT);
                        enable       <= i_data_in(TR_CONTROL_ENABLE_BIT);
                        stop_on_wrap <= i_data_in(TR_RAM_CONTROL_STOP_ON_WRAP_BIT);
                        if trace_format = ETRACE then
                            async_freq <= i_data_in(TR_RAM_CONTROL_ASYNC_FREQ_MSB downto TR_RAM_CONTROL_ASYNC_FREQ_LSB);
                            if i_data_in(TR_RAM_CONTROL_ASYNC_FREQ_MSB downto
                                         TR_RAM_CONTROL_ASYNC_FREQ_LSB) = "000" then
                                async_freq <= ASYNC_RESET;
                            end if;
                        end if;
                    elsif reg = REG_WP and enable = '0' and empty = '1' then
                        wp      <= unsigned(i_data_in(INDEX_BITS + 1 downto 2));
                        wrapped <= i_data_in(TR_RAM_WP_WRAP_BIT);
                    end if;
                end if;

                if ram_we = '1' and wp = WORDS - 1 and stop_on_wrap = '1' then
                    enable     <= '0';
                    pack_count <= 0;
                end if;
            end if;
        end if;

    end process proc_state;

    proc_read : process (reg, active, enable, stop_on_wrap, async_freq, empty, wp, wrapped, rp, ram_q) is
    begin

        data_out <= (others => '0');
        if reg = REG_CONTROL then
            data_out(TR_CONTROL_ACTIVE_BIT) <= active;
            data_out(TR_CONTROL_ENABLE_BIT) <= enable;
            data_out(TR_CONTROL_EMPTY_BIT)  <= empty;
            data_out(TR_RAM_CONTROL_STOP_ON_WRAP_BIT) <= stop_on_wrap;
            data_out(TR_RAM_CONTROL_ASYNC_FREQ_MSB downto TR_RAM_CONTROL_ASYNC_FREQ_LSB) <= async_freq;
        elsif reg = REG_IMPL then
            data_out <= tr_impl_value(TR_COMP_RAM_SINK);
            data_out(TR_RAM_IMPL_HAS_SRAM_BIT) <= '1';
        elsif reg = REG_LIMIT then
            data_out <= std_logic_vector(to_unsigned(buffer_bytes - 4, 32));
        elsif reg = REG_WP then
            data_out(INDEX_BITS + 1 downto 2) <= std_logic_vector(wp);
            data_out(TR_RAM_WP_WRAP_BIT) <= wrapped;
        elsif reg = REG_RP then
            data_out(INDEX_BITS + 1 downto 2) <= std_logic_vector(rp);
        elsif reg = REG_DATA then
            data_out <= ram_q;
        end if;

    end process proc_read;

    o_data_out <= std_logic_vector(resize(unsigned(data_out), XLEN));

end architecture rtl;
