-- =============================================================================
-- Pinos bidirecionais do GPIO
--
-- Único ponto do GPIO que dirige os fios: o pino k recebe i_data(k) com i_enable(k) em '1' e fica em
-- alta impedância com '0'; o_data é o nível que cada pino tem. Isolar os pinos numa entidade deixa o
-- alvo ASIC trocá-la pelas células de E/S da biblioteca (src/GPIO/asic/) sem tocar na lógica do GPIO.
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

begin

    assert pin_count >= 1
        report "gpio_pads: pin_count deve ser no mínimo 1"
        severity failure;

    o_data <= io_pins;

    gen_pins : for k in 0 to pin_count - 1 generate

        io_pins(k) <= i_data(k) when i_enable(k) = '1' else 'Z';

    end generate gen_pins;

end architecture rtl;
