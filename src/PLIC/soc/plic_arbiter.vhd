-- =============================================================================
-- Árbitro do PLIC
--
-- Escolhe, entre as fontes pendentes e habilitadas, a de maior prioridade
-- diferente de zero, que é a fonte que o claim devolve. Em empate de prioridade
-- vence o menor identificador. Sem candidata, o identificador é zero. O limiar
-- não muda a escolha: a saída o_irq vale '1' quando alguma fonte pendente e
-- habilitada tem prioridade estritamente acima dele. o_irq é uma comparação por
-- fonte, fora da cadeia que escolhe a vencedora. É combinacional.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity plic_arbiter is
    generic (
        -- Número de fontes (identificadores de 1 a n_sources).
        n_sources     : positive := 8;
        -- Largura da prioridade em bits.
        priority_bits : positive := 3;
        -- Largura do identificador em bits.
        id_width      : positive := 4
    );
    port (
        -- Pendentes, o bit n é a fonte n.
        i_pending    : in    std_logic_vector(n_sources downto 1);
        -- Habilitadas no contexto, o bit n é a fonte n.
        i_enable     : in    std_logic_vector(n_sources downto 1);
        -- Prioridades concatenadas, a fonte n ocupa os bits n*priority_bits-1 a (n-1)*priority_bits.
        i_priorities : in    std_logic_vector(n_sources * priority_bits - 1 downto 0);
        -- Limiar do contexto.
        i_threshold  : in    std_logic_vector(priority_bits - 1 downto 0);
        -- Identificador da fonte vencedora, ou zero sem candidata.
        o_id         : out   std_logic_vector(id_width - 1 downto 0);
        -- Há fonte pendente e habilitada acima do limiar ('1' = pede a interrupção).
        o_irq        : out   std_logic
    );
end entity plic_arbiter;

architecture rtl of plic_arbiter is

begin

    proc_arbiter : process (i_pending, i_enable, i_priorities, i_threshold) is

        -- Melhor fonte até o momento.
        variable best_id  : natural range 0 to n_sources;
        -- Prioridade que a próxima candidata precisa superar.
        variable best_pri : unsigned(priority_bits - 1 downto 0);
        -- Prioridade da fonte em exame.
        variable pri      : unsigned(priority_bits - 1 downto 0);
        -- Alguma fonte em exame até o momento passa do limiar.
        variable above    : std_logic;

    begin

        best_id  := 0;
        best_pri := (others => '0');
        above    := '0';

        for n in 1 to n_sources loop

            pri := unsigned(i_priorities(n * priority_bits - 1 downto (n - 1) * priority_bits));

            -- Fora de pendente e habilitada, a fonte concorre com a prioridade 0, que nunca vence.
            if i_pending(n) /= '1' or i_enable(n) /= '1' then
                pri := (others => '0');
            end if;

            if pri > best_pri then
                best_id  := n;
                best_pri := pri;
            end if;

            if pri > unsigned(i_threshold) then
                above := '1';
            end if;

        end loop;

        o_id  <= std_logic_vector(to_unsigned(best_id, id_width));
        o_irq <= above;

    end process proc_arbiter;

end architecture rtl;
