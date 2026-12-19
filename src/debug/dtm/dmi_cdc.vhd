-- =============================================================================
-- Travessia da DMI entre o clock de teste (TCK) e o clock do sistema
--
-- Um acesso por vez, com handshake de toggle: o lado de TCK guarda o pedido e
-- inverte o toggle; o lado do sistema vê a inversão sincronizada, apresenta o
-- acesso ao Debug Module por um ciclo, guarda a resposta e inverte o toggle de
-- volta. Os barramentos ficam parados enquanto os toggles atravessam.
--
-- O_busy, no domínio de TCK, fica em '1' do pedido até a resposta chegar.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.dtm_consts.all;

entity dmi_cdc is
    port (
        -- Clock de teste.
        i_tck        : in    std_logic;
        -- Reset de teste, ativo em '0'.
        i_trst_n     : in    std_logic;
        -- Pulso em TCK: começa um acesso.
        i_req        : in    std_logic;
        -- O acesso é uma escrita.
        i_req_write  : in    std_logic;
        -- Endereço do acesso.
        i_req_addr   : in    std_logic_vector(DMI_ABITS - 1 downto 0);
        -- Dado de escrita.
        i_req_wdata  : in    std_logic_vector(DMI_DBITS - 1 downto 0);
        -- Há um acesso em andamento (domínio de TCK).
        o_busy       : out   std_logic;
        -- Dado lido pelo último acesso, parado enquanto o_busy = '0'.
        o_rdata      : out   std_logic_vector(DMI_DBITS - 1 downto 0);
        -- Clock do sistema.
        i_clk        : in    std_logic;
        -- Reset do sistema, ativo em '1'.
        i_rst        : in    std_logic;
        -- Pulso em i_clk: o Debug Module atende o acesso neste ciclo.
        o_dmi_valid  : out   std_logic;
        -- O acesso é uma escrita.
        o_dmi_write  : out   std_logic;
        -- Endereço do acesso.
        o_dmi_addr   : out   std_logic_vector(DMI_ABITS - 1 downto 0);
        -- Dado de escrita.
        o_dmi_wdata  : out   std_logic_vector(DMI_DBITS - 1 downto 0);
        -- Resposta do Debug Module, no mesmo ciclo de o_dmi_valid.
        i_dmi_rdata  : in    std_logic_vector(DMI_DBITS - 1 downto 0)
    );
end entity dmi_cdc;

architecture rtl of dmi_cdc is

    -- Toggle de pedido (domínio de TCK).
    signal req_q       : std_logic                                := '0';
    -- Operação guardada: escrita.
    signal write_q     : std_logic                                := '0';
    -- Operação guardada: endereço.
    signal addr_q      : std_logic_vector(DMI_ABITS - 1 downto 0) := (others => '0');
    -- Operação guardada: dado.
    signal wdata_q     : std_logic_vector(DMI_DBITS - 1 downto 0) := (others => '0');
    -- Toggle de resposta visto pelo lado de TCK.
    signal ack_sync    : std_logic_vector(0 downto 0);
    -- Toggle de pedido visto pelo lado do sistema.
    signal req_sync    : std_logic_vector(0 downto 0);
    -- Toggle de resposta (domínio do sistema).
    signal ack_q       : std_logic                                := '0';
    -- Resposta guardada (domínio do sistema).
    signal rdata_q     : std_logic_vector(DMI_DBITS - 1 downto 0) := (others => '0');
    -- Há um pedido novo no lado do sistema.
    signal valid       : std_logic;
    -- Toggle de pedido como vetor, na entrada do sincronizador.
    signal req_vector  : std_logic_vector(0 downto 0);
    -- Toggle de resposta como vetor, na entrada do sincronizador.
    signal ack_vector  : std_logic_vector(0 downto 0);

begin

    proc_request : process (i_tck, i_trst_n) is
    begin

        if i_trst_n = '0' then
            req_q <= '0';
        elsif rising_edge(i_tck) then
            if i_req = '1' then
                req_q   <= not req_q;
                write_q <= i_req_write;
                addr_q  <= i_req_addr;
                wdata_q <= i_req_wdata;
            end if;
        end if;

    end process proc_request;

    req_vector(0) <= req_q;
    ack_vector(0) <= ack_q;

    inst_req_sync : entity work.synchronizer
        port map (
            i_clk => i_clk,
            i_rst => i_rst,
            i_d   => req_vector,
            o_d   => req_sync
        );

    inst_ack_sync : entity work.synchronizer
        port map (
            i_clk => i_tck,
            i_d   => ack_vector,
            o_d   => ack_sync
        );

    valid <= req_sync(0) xor ack_q;

    proc_response : process (i_clk) is
    begin

        if rising_edge(i_clk) then
            if i_rst = '1' then
                ack_q <= '0';
            elsif valid = '1' then
                ack_q   <= req_sync(0);
                rdata_q <= i_dmi_rdata;
            end if;
        end if;

    end process proc_response;

    o_busy      <= req_q xor ack_sync(0);
    o_rdata     <= rdata_q;
    o_dmi_valid <= valid and (not i_rst);
    o_dmi_write <= write_q;
    o_dmi_addr  <= addr_q;
    o_dmi_wdata <= wdata_q;

end architecture rtl;
