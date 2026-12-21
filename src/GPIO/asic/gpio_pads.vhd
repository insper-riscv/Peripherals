-- =============================================================================
-- Pinos bidirecionais do GPIO no alvo ASIC: células de E/S como caixa-preta
--
-- Mesma entidade do gpio_pads comum. A arquitetura instancia por component o banco de células
-- io_pad_bidir da biblioteca de E/S do fluxo de ASIC, sem arquitetura neste repositório, de modo
-- que a síntese não gera tri-state e mantém o banco na netlist. O modelo de simulação está em sim/.
-- O vetor passa inteiro à célula, porque o GHDL perde a direção de um inout associado bit a bit.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity gpio_pads is
    generic (
        -- Quantidade de pinos.
        pin_count : positive := 32
    );
    port (
        -- Pinos físicos.
        io_pins  : inout std_logic_vector(pin_count - 1 downto 0);
        -- Valor a dirigir em cada pino.
        i_data   : in    std_logic_vector(pin_count - 1 downto 0);
        -- Dirige o pino ('1') ou o solta em alta impedância ('0'), um bit por pino.
        i_enable : in    std_logic_vector(pin_count - 1 downto 0);
        -- Nível presente em cada pino.
        o_data   : out   std_logic_vector(pin_count - 1 downto 0)
    );
end entity gpio_pads;

architecture rtl of gpio_pads is

    -- Banco de células de E/S bidirecionais da biblioteca do ASIC.
    component io_pad_bidir is
        generic (
            -- Quantidade de células.
            width : positive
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
    end component io_pad_bidir;

begin

    assert pin_count >= 1
        report "gpio_pads: pin_count deve ser no mínimo 1"
        severity failure;

    inst_pads : component io_pad_bidir
        generic map (
            width => pin_count
        )
        port map (
            io_pad   => io_pins,
            i_data   => i_data,
            i_enable => i_enable,
            o_data   => o_data
        );

end architecture rtl;
