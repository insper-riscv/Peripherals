-- =============================================================================
-- Serializador do PIB
--
-- Leva o fluxo de trace aos pinos nos modos de trPibMode: serial SWT (Manchester ou UART) no pino 0, ou paralelo com
-- TRC_CLK e 1, 2, 4, 8 ou 16 pinos, o byte e o bit menos significativos primeiro. O tempo base divide o clock por
-- i_divider + 1. No paralelo, o dado muda a cada tempo base e TRC_CLK muda junto (duas bordas amostram); com
-- i_clk_center, o dado muda a cada dois tempos base e TRC_CLK muda no meio do bit. No Manchester cada bit leva dois
-- tempos base, com um bit de início antes e um de parada depois de cada pacote; na UART cada byte vai com um bit de
-- início e um de parada.
--
-- Sem pacote, os pinos ficam em ociosidade: nível baixo na E-Trace e alto na N-Trace no paralelo, baixo no Manchester e
-- alto na UART. No paralelo da E-Trace, um null.alignment antecede o pacote que vem depois de ociosidade, para a sonda
-- achar o limite dos bytes. Com i_calibrate, o padrão de calibração do modo se repete e o fluxo não é consumido. Com
-- 16 pinos, um pacote de tamanho ímpar é completado com um byte de ociosidade.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.utils_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_pib_serializer is
    generic (
        -- Pinos de dados, de 1 a 16.
        data_pins : positive range 1 to 16 := 4;
        -- Protocolo do fluxo.
        trace_format : dbg_trace_format_t := DBG_TRACE_FORMAT
    );
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset síncrono, ativo em '1': pinos em zero e sem pacote.
        i_rst : in    std_logic;
        -- Modo dos pinos.
        i_mode : in    tr_pib_mode_st;
        -- TRC_CLK no centro do bit.
        i_clk_center : in    std_logic;
        -- Envia o padrão de calibração.
        i_calibrate : in    std_logic;
        -- Divisor do tempo base menos um.
        i_divider : in    std_logic_vector(15 downto 0);

        -- Fluxo de pacotes inteiros.
        i_trace : in    trace_stream_t;
        -- A transferência foi consumida.
        o_trace_ready : out   std_logic;
        -- Um pacote está pela metade nos pinos.
        o_busy : out   std_logic;

        -- TRC_CLK, parado em zero nos modos seriais.
        o_trc_clk : out   std_logic;
        -- TRC_DATA.
        o_trc_data : out   std_logic_vector(data_pins - 1 downto 0)
    );
end entity trace_pib_serializer;

architecture rtl of trace_pib_serializer is

    -- Bytes de um padrão de calibração, o primeiro no índice zero.
    type pattern_t is array (0 to 7) of trace_byte_st;

    -- Padrão dos modos seriais e de 1 e 8 pinos.
    constant CAL_PLAIN : pattern_t := (x"AA", x"55", x"00", x"FF", x"AA", x"55", x"00", x"FF");
    -- Padrão de 2 pinos.
    constant CAL_TWO : pattern_t := (x"66", x"66", x"CC", x"33", x"66", x"66", x"CC", x"33");
    -- Padrão de 4 pinos.
    constant CAL_FOUR : pattern_t := (x"5A", x"5A", x"F0", x"0F", x"5A", x"5A", x"F0", x"0F");
    -- Padrão de 16 pinos.
    constant CAL_SIXTEEN : pattern_t := (x"AA", x"AA", x"55", x"55", x"00", x"00", x"FF", x"FF");

    -- O byte de índice index da transferência.

    function byte_of (data : trace_data_st; index : natural) return trace_byte_st is

        -- Byte escolhido.
        variable value : trace_byte_st := data(7 downto 0);

    begin

        for i in 1 to TRACE_STREAM_BYTES - 1 loop

            if i = index then
                value := data(8 * i + 7 downto 8 * i);
            end if;

        end loop;

        return value;

    end function byte_of;

    -- Contagem do tempo base.
    signal divide : unsigned(15 downto 0) := (others => '0');
    -- Fim de um tempo base.
    signal tick : std_logic;
    -- Metade do bit com i_clk_center.
    signal half : std_logic := '0';
    -- Os pinos já mostraram um período de ociosidade desde que o modo saiu de desligado.
    signal settled : std_logic := '0';
    -- Os pinos recebem um novo valor neste ciclo.
    signal slot : std_logic;
    -- Há um novo conjunto de símbolos a montar neste ciclo.
    signal load : std_logic;
    -- Modo paralelo.
    signal parallel : std_logic;
    -- Modo serial Manchester.
    signal manchester : std_logic;
    -- Modo serial UART.
    signal uart_mode : std_logic;
    -- Bits por amostra.
    signal width : positive range 1 to 16;
    -- Nível dos pinos em ociosidade.
    signal idle_level : std_logic;
    -- Símbolos ainda por sair, o próximo nos bits baixos.
    signal shift : std_logic_vector(19 downto 0) := (others => '0');
    -- Amostras ainda por sair depois da atual.
    signal beats_left : natural range 0 to 19 := 0;
    -- Próximo byte da transferência da frente.
    signal byte_index : natural range 0 to 3 := 0;
    -- Um pacote começou e não terminou.
    signal packet_open : std_logic := '0';
    -- Houve ociosidade desde o último pacote.
    signal gap : std_logic := '1';
    -- Próximo byte do padrão de calibração.
    signal cal_index : natural range 0 to 7 := 0;
    -- Valor dos pinos.
    signal data_q : std_logic_vector(15 downto 0) := (others => '0');
    -- Valor de TRC_CLK.
    signal clk_q : std_logic := '0';

    -- Símbolos montados neste ciclo.
    signal unit_value : std_logic_vector(19 downto 0);
    -- Amostras dos símbolos montados; zero é ociosidade.
    signal unit_beats : natural range 0 to 20;
    -- A transferência da frente acabou.
    signal unit_pop : std_logic;
    -- byte_index depois desta montagem.
    signal unit_index : natural range 0 to 3;
    -- packet_open depois desta montagem.
    signal unit_open : std_logic;
    -- gap depois desta montagem.
    signal unit_gap : std_logic;
    -- cal_index depois desta montagem.
    signal unit_cal : natural range 0 to 7;

begin

    manchester <= to_sl(i_mode = TR_PIB_MODE_SWT_MANCHESTER);
    uart_mode  <= to_sl(i_mode = TR_PIB_MODE_SWT_UART);
    parallel   <= to_sl(i_mode(3) = '1');

    width <= 2 when i_mode = TR_PIB_MODE_PARALLEL_2 else
             4 when i_mode = TR_PIB_MODE_PARALLEL_4 else
             8 when i_mode = TR_PIB_MODE_PARALLEL_8 else
             16 when i_mode = TR_PIB_MODE_PARALLEL_16 else
             1;

    idle_level <= uart_mode or (parallel and to_sl(trace_format = NTRACE));

    tick <= '1' when divide >= unsigned(i_divider) else '0';
    slot <= tick and (not half) when i_mode /= TR_PIB_MODE_OFF else '0';
    load <= slot and settled when beats_left = 0 else '0';

    o_trace_ready <= load and unit_pop;
    o_busy        <= '1' when beats_left /= 0 or packet_open = '1' else '0';
    o_trc_clk     <= clk_q;
    o_trc_data    <= data_q(data_pins - 1 downto 0);

    -- Escolhe o que sai a seguir: calibração, alinhamento, bytes do pacote ou ociosidade.
    proc_unit : process (i_trace, i_calibrate, i_mode, parallel, manchester, uart_mode, width, byte_index,
                         packet_open, gap, cal_index) is

        -- Padrão de calibração do modo.
        variable pattern : pattern_t;
        -- Bytes do padrão.
        variable length : positive range 4 to 8;
        -- Os dois bytes da amostra, o primeiro nos bits baixos.
        variable pair : std_logic_vector(15 downto 0);
        -- Bytes que a amostra consome: 2 só com 16 pinos.
        variable step : positive range 1 to 2;
        -- Bytes da transferência.
        variable size : positive range 1 to 4;
        -- A amostra é a primeira de um pacote.
        variable first : boolean;
        -- A amostra é a última de um pacote.
        variable final : boolean;
        -- Símbolos em montagem.
        variable value : std_logic_vector(19 downto 0);
        -- Posição do próximo símbolo Manchester.
        variable at : natural range 0 to 20;
        -- Há bytes a enviar.
        variable send : boolean;

    begin

        unit_value <= (others => '0');
        unit_beats <= 0;
        unit_pop   <= '0';
        unit_index <= byte_index;
        unit_open  <= packet_open;
        unit_gap   <= gap;
        unit_cal   <= cal_index;

        step := 1;
        if width = 16 then
            step := 2;
        end if;

        pattern := CAL_PLAIN;
        length  := 4;
        if i_mode = TR_PIB_MODE_PARALLEL_2 then
            pattern := CAL_TWO;
        elsif i_mode = TR_PIB_MODE_PARALLEL_4 then
            pattern := CAL_FOUR;
        elsif i_mode = TR_PIB_MODE_PARALLEL_16 then
            pattern := CAL_SIXTEEN;
            length  := 8;
        end if;

        pair  := (others => '0');
        first := false;
        final := false;
        send  := false;

        if i_calibrate = '1' then
            send             := true;
            pair(7 downto 0) := pattern(cal_index);
            if step = 2 then
                pair(15 downto 8) := pattern((cal_index + 1) mod 8);
            end if;
            first := cal_index = 0;
            final := cal_index + step >= length;
            if final then
                unit_cal <= 0;
            else
                unit_cal <= cal_index + step;
            end if;
        elsif i_trace.valid = '1' and packet_open = '0' and gap = '1' and parallel = '1' and
              trace_format = ETRACE then
            unit_gap <= '0';
            if step = 2 then
                unit_value(15 downto 0) <= TRACE_ENCAP_NULL_ALIGN & TRACE_ENCAP_NULL_IDLE;
                unit_beats              <= 1;
            else
                unit_value(7 downto 0) <= TRACE_ENCAP_NULL_ALIGN;
                unit_beats             <= 8 / width;
            end if;
        elsif i_trace.valid = '1' then
            send             := true;
            size             := to_integer(unsigned(i_trace.bytes)) + 1;
            pair(7 downto 0) := byte_of(i_trace.data, byte_index);
            if step = 2 then
                pair(15 downto 8) := trace_idle_byte(trace_format);
                if byte_index + 1 < size then
                    pair(15 downto 8) := byte_of(i_trace.data, byte_index + 1);
                end if;
            end if;
            first := packet_open = '0';
            if byte_index + step >= size then
                unit_pop   <= '1';
                unit_index <= 0;
                final      := i_trace.last = '1';
            else
                unit_index <= byte_index + step;
            end if;
            unit_open <= to_sl(not final);
            -- Um byte de enchimento é ociosidade: o pacote seguinte precisa do alinhamento.
            unit_gap  <= to_sl(step = 2 and byte_index + 1 >= size);
        else
            unit_gap <= '1';
        end if;

        if send then
            value := (others => '0');
            if uart_mode = '1' then
                value(9 downto 0) := '1' & pair(7 downto 0) & '0';
                unit_beats        <= 10;
            elsif manchester = '1' then
                at := 0;
                if first then
                    value(1 downto 0) := "01";
                    at                := 2;
                end if;
                for i in 0 to 7 loop

                    value(at)     := pair(i);
                    value(at + 1) := not pair(i);
                    at            := at + 2;

                end loop;

                if final then
                    at := at + 2;
                end if;
                unit_beats <= at;
            else
                value(15 downto 0) := pair;
                if step = 2 then
                    unit_beats <= 1;
                else
                    unit_beats <= 8 / width;
                end if;
            end if;
            unit_value <= value;
        end if;

    end process proc_unit;

    proc_state : process (i_clk) is

        -- Valor novo dos pinos.
        variable pins : std_logic_vector(15 downto 0);
        -- Símbolos a partir da amostra que sai agora.
        variable symbols : std_logic_vector(19 downto 0);
        -- Há símbolos a sair.
        variable busy : boolean;

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                divide      <= (others => '0');
                half        <= '0';
                shift       <= (others => '0');
                beats_left  <= 0;
                byte_index  <= 0;
                packet_open <= '0';
                gap         <= '1';
                cal_index   <= 0;
                data_q      <= (others => '0');
                clk_q       <= '0';
                settled     <= '0';
            else
                if tick = '1' then
                    divide <= (others => '0');
                    if i_clk_center = '1' and parallel = '1' then
                        half <= not half;
                    else
                        half <= '0';
                    end if;
                    -- TRC_CLK muda junto com o dado, ou no meio do bit.
                    if parallel = '0' then
                        clk_q <= '0';
                    elsif i_clk_center = '0' or half = '1' then
                        clk_q <= not clk_q;
                    end if;
                else
                    divide <= divide + 1;
                end if;

                if i_calibrate = '0' then
                    cal_index <= 0;
                end if;

                if i_mode = TR_PIB_MODE_OFF then
                    data_q  <= (others => '0');
                    settled <= '0';
                elsif slot = '1' then
                    settled <= '1';
                    busy    := beats_left /= 0;
                    symbols := shift;
                    if load = '1' then
                        symbols     := unit_value;
                        busy        := unit_beats /= 0;
                        byte_index  <= unit_index;
                        packet_open <= unit_open;
                        gap         <= unit_gap;
                        if i_calibrate = '1' then
                            cal_index <= unit_cal;
                        end if;
                        if unit_beats /= 0 then
                            beats_left <= unit_beats - 1;
                        end if;
                    elsif beats_left /= 0 then
                        beats_left <= beats_left - 1;
                    end if;

                    pins := (others => idle_level);
                    if busy then
                        for i in 0 to 15 loop

                            if i < width then
                                pins(i) := symbols(i);
                            end if;

                        end loop;

                    end if;
                    data_q <= pins;
                    shift  <= std_logic_vector(shift_right(unsigned(symbols), width));
                end if;
            end if;
        end if;

    end process proc_state;

end architecture rtl;
