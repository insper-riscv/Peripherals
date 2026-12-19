-- ============================================================================
-- Testbench do controlador de FLASH com o endereço físico estreito
-- ============================================================================
-- Roda com uma cópia do config_pkg de ADDR_BITS igual a 24 ou a 14: um comando
-- com o endereço acima de ADDR_BITS não chega ao chip e conta como recusado, e um
-- endereço que cabe é entregue inteiro. Termina sozinho.
-- ============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;

entity flash_controller_addr_tb is
end entity flash_controller_addr_tb;

architecture sim of flash_controller_addr_tb is

    -- Endereço de palavra do registrador CMD.
    constant REG_CMD    : std_logic_vector(2 downto 0) := "000";
    -- Endereço de palavra do registrador ADDR.
    constant REG_ADDR   : std_logic_vector(2 downto 0) := "001";
    -- Endereço de palavra do registrador STATUS.
    constant REG_STATUS : std_logic_vector(2 downto 0) := "010";

    -- Clock do teste.
    signal clk       : std_logic                    := '0';
    -- Reset do teste.
    signal rst       : std_logic                    := '1';
    -- Dado escrito pelo processador.
    signal data_in   : word_st                      := (others => '0');
    -- Registrador acessado.
    signal address   : std_logic_vector(2 downto 0) := REG_CMD;
    -- Pulso de escrita.
    signal write     : std_logic                    := '0';
    -- Pulso de leitura.
    signal read      : std_logic                    := '0';
    -- Dado lido pelo processador.
    signal data_out  : word_st;
    -- Comando entregue ao chip.
    signal cmd_valid : std_logic;
    -- Endereço do comando.
    signal cmd_addr  : addr_st;
    -- Fim do teste, que para o clock.
    signal done      : boolean                      := false;

begin

    clk <= not clk after 5 ns when not done;

    inst_flash_controller : entity work.flash_controller
        port map (
            i_clk       => clk,
            i_rst       => rst,
            i_data_in   => data_in,
            i_address   => address,
            i_write     => write,
            i_read      => read,
            o_data_out  => data_out,
            o_irq       => open,
            o_cmd_valid => cmd_valid,
            o_cmd_op    => open,
            o_cmd_addr  => cmd_addr,
            i_busy      => '0',
            i_wel       => '0',
            i_refused   => '0',
            i_buf_idx   => (others => '0'),
            o_buf_data  => open
        );

    proc_stimulus : process is

        -- Escreve value no registrador e avança uma borda.

        procedure store (
            reg   : in std_logic_vector(2 downto 0);
            value : in word_st
        ) is
        begin

            address <= reg;
            data_in <= value;
            write   <= '1';
            wait until rising_edge(clk);
            write   <= '0';
            wait for 1 ns;

        end procedure store;

    begin

        wait until rising_edge(clk);
        rst <= '0';
        store(REG_ADDR, x"01000100");
        address <= REG_CMD;
        data_in <= x"00000002";
        write   <= '1';
        wait for 1 ns;
        assert cmd_valid = '0'
            report "comando acima de ADDR_BITS chegou ao chip"
            severity failure;
        wait until rising_edge(clk);
        write   <= '0';
        address <= REG_STATUS;
        read    <= '1';
        wait for 1 ns;
        assert data_out(2) = '1'
            report "comando acima de ADDR_BITS nao foi marcado como recusado"
            severity failure;
        read <= '0';
        store(REG_ADDR, x"00000100");
        address <= REG_CMD;
        data_in <= x"00000002";
        write   <= '1';
        wait for 1 ns;
        assert cmd_valid = '1' and unsigned(cmd_addr) = 16#100#
            report "comando dentro de ADDR_BITS nao chegou ao chip"
            severity failure;
        write <= '0';
        done  <= true;
        wait;

    end process proc_stimulus;

end architecture sim;
