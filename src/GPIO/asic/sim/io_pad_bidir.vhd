-- =============================================================================
-- Modelo de simulação do banco de células io_pad_bidir
--
-- Define o comportamento que as células de E/S do fluxo de ASIC precisam ter: o terminal k recebe
-- i_data(k) com i_enable(k) em '1', fica solto com '0', e o_data é o nível dos terminais. Só para
-- simulação.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity io_pad_bidir is
    generic (
        -- Quantidade de células.
        width : positive := 32
    );
    port (
        -- Terminais ligados ao encapsulamento.
        io_pad   : inout std_logic_vector(width - 1 downto 0);
        -- Valor que o núcleo dirige em cada terminal.
        i_data   : in    std_logic_vector(width - 1 downto 0);
        -- Habilita o driver de saída de cada terminal ('1').
        i_enable : in    std_logic_vector(width - 1 downto 0);
        -- Valor recebido de cada terminal.
        o_data   : out   std_logic_vector(width - 1 downto 0)
    );
end entity io_pad_bidir;

architecture model of io_pad_bidir is

begin

    o_data <= io_pad;

    gen_pads : for k in 0 to width - 1 generate

        io_pad(k) <= i_data(k) when i_enable(k) = '1' else 'Z';

    end generate gen_pads;

end architecture model;
