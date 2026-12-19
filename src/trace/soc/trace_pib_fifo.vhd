-- =============================================================================
-- Fila de pacotes do PIB
--
-- Fila de transferências do fluxo de trace que só oferece um pacote quando ele chegou inteiro (ou quando a fila enche),
-- para que o serializador nunca pare no meio de um pacote à espera do produtor: nos pinos, uma pausa seria lida como
-- dado. Um pacote maior que a fila sai em pedaços, e a garantia não vale para ele.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.utils_pkg.all;
use work.trace_stream_pkg.all;

entity trace_pib_fifo is
    generic (
        -- Transferências que a fila guarda, uma potência de dois.
        depth : positive := 16
    );
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset síncrono, ativo em '1'.
        i_rst : in    std_logic;
        -- Fluxo de entrada.
        i_trace : in    trace_stream_t;
        -- A transferência de entrada foi aceita.
        o_trace_ready : out   std_logic;
        -- Fluxo de saída, válido só com um pacote inteiro na fila ou já começado.
        o_trace : out   trace_stream_t;
        -- A transferência de saída foi aceita.
        i_trace_ready : in    std_logic;
        -- A fila está vazia.
        o_empty : out   std_logic
    );
end entity trace_pib_fifo;

architecture rtl of trace_pib_fifo is

    -- Posições da fila.
    type entries_t is array (0 to depth - 1) of trace_stream_t;

    -- Transferências guardadas.
    signal entries : entries_t := (others => TRACE_STREAM_NONE);
    -- Posição da mais antiga.
    signal head : natural range 0 to depth - 1 := 0;
    -- Posição livre.
    signal tail : natural range 0 to depth - 1 := 0;
    -- Transferências na fila.
    signal count : natural range 0 to depth := 0;
    -- Finais de pacote na fila.
    signal packets : natural range 0 to depth := 0;
    -- O pacote da frente já começou a sair.
    signal draining : std_logic := '0';
    -- Entrou uma transferência.
    signal push : std_logic;
    -- Saiu uma transferência.
    signal pop : std_logic;
    -- A transferência da frente pode sair.
    signal offer : std_logic;

begin

    assert is_power_of_two(depth)
        report "depth deve ser uma potência de dois"
        severity failure;

    o_trace_ready <= '1' when count < depth else '0';
    push          <= '1' when i_trace.valid = '1' and count < depth else '0';
    offer         <= '1' when count > 0 and (packets > 0 or count = depth or draining = '1') else '0';
    pop           <= offer and i_trace_ready;
    o_empty       <= '1' when count = 0 else '0';

    proc_output : process (entries, head, offer) is
    begin

        o_trace       <= entries(head);
        o_trace.valid <= offer;

    end process proc_output;

    proc_state : process (i_clk) is

        -- Finais de pacote depois deste ciclo.
        variable ends : integer range -1 to depth + 1;
        -- Transferências depois deste ciclo.
        variable used : integer range -1 to depth + 1;

    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                head     <= 0;
                tail     <= 0;
                count    <= 0;
                packets  <= 0;
                draining <= '0';
            else
                ends := packets;
                used := count;
                if push = '1' then
                    entries(tail) <= i_trace;
                    tail          <= (tail + 1) mod depth;
                    used          := used + 1;
                    if i_trace.last = '1' then
                        ends := ends + 1;
                    end if;
                end if;
                if pop = '1' then
                    head     <= (head + 1) mod depth;
                    used     := used - 1;
                    draining <= not entries(head).last;
                    if entries(head).last = '1' then
                        ends := ends - 1;
                    end if;
                end if;
                packets <= ends;
                count   <= used;
            end if;
        end if;

    end process proc_state;

end architecture rtl;
