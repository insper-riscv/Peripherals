-- =============================================================================
-- TAP JTAG (IEEE 1149.1) do Debug Transport Module
--
-- Máquina de 16 estados movida por TMS na borda de subida de TCK e registrador
-- de instrução de 5 bits. Entrega ao registrador de dados os sinais de
-- captura, deslocamento e atualização, e registra o TDO na borda de descida.
--
-- Reset: i_trst_n é assíncrono; sem ele, cinco bordas com TMS em '1' levam a
-- Test-Logic-Reset. Nos dois casos a instrução volta a IDCODE.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.dtm_consts.all;

entity jtag_tap is
    port (
        -- Clock de teste.
        i_tck      : in    std_logic;
        -- Seleção de modo de teste.
        i_tms      : in    std_logic;
        -- Dado serial de entrada.
        i_tdi      : in    std_logic;
        -- Reset de teste, ativo em '0'.
        i_trst_n   : in    std_logic;
        -- Bit que sai do registrador de dados selecionado.
        i_dr_tdo   : in    std_logic;
        -- Dado serial de saída, muda na borda de descida de TCK.
        o_tdo      : out   std_logic;
        -- Instrução carregada.
        o_ir       : out   std_logic_vector(IR_BITS - 1 downto 0);
        -- O TAP está em Capture-DR.
        o_capture  : out   std_logic;
        -- O TAP está em Shift-DR.
        o_shift    : out   std_logic;
        -- O TAP está em Update-DR.
        o_update   : out   std_logic
    );
end entity jtag_tap;

architecture rtl of jtag_tap is

    -- Estados do TAP, com os nomes da norma.
    type tap_state_t is (
        ST_TEST_LOGIC_RESET, ST_RUN_TEST_IDLE, ST_SELECT_DR, ST_CAPTURE_DR, ST_SHIFT_DR, ST_EXIT1_DR, ST_PAUSE_DR,
        ST_EXIT2_DR, ST_UPDATE_DR, ST_SELECT_IR, ST_CAPTURE_IR, ST_SHIFT_IR, ST_EXIT1_IR, ST_PAUSE_IR, ST_EXIT2_IR,
        ST_UPDATE_IR
    );

    -- Valor carregado no registrador de deslocamento da instrução em Capture-IR (os dois bits baixos em "01").
    constant IR_CAPTURE : std_logic_vector(IR_BITS - 1 downto 0) := "00001";

    -- Estado atual do TAP.
    signal state_q    : tap_state_t                          := ST_TEST_LOGIC_RESET;
    -- Próximo estado.
    signal state_d    : tap_state_t;
    -- Registrador de deslocamento da instrução.
    signal ir_shift_q : std_logic_vector(IR_BITS - 1 downto 0) := IR_CAPTURE;
    -- Instrução em vigor.
    signal ir_q       : std_logic_vector(IR_BITS - 1 downto 0) := IR_IDCODE;
    -- TDO registrado na borda de descida.
    signal tdo_q      : std_logic                            := '0';

begin

    proc_next : process (state_q, i_tms) is
    begin

        case state_q is

            when ST_TEST_LOGIC_RESET =>

                state_d <= ST_TEST_LOGIC_RESET when i_tms = '1' else ST_RUN_TEST_IDLE;

            when ST_RUN_TEST_IDLE =>

                state_d <= ST_SELECT_DR when i_tms = '1' else ST_RUN_TEST_IDLE;

            when ST_SELECT_DR =>

                state_d <= ST_SELECT_IR when i_tms = '1' else ST_CAPTURE_DR;

            when ST_CAPTURE_DR =>

                state_d <= ST_EXIT1_DR when i_tms = '1' else ST_SHIFT_DR;

            when ST_SHIFT_DR =>

                state_d <= ST_EXIT1_DR when i_tms = '1' else ST_SHIFT_DR;

            when ST_EXIT1_DR =>

                state_d <= ST_UPDATE_DR when i_tms = '1' else ST_PAUSE_DR;

            when ST_PAUSE_DR =>

                state_d <= ST_EXIT2_DR when i_tms = '1' else ST_PAUSE_DR;

            when ST_EXIT2_DR =>

                state_d <= ST_UPDATE_DR when i_tms = '1' else ST_SHIFT_DR;

            when ST_UPDATE_DR =>

                state_d <= ST_SELECT_DR when i_tms = '1' else ST_RUN_TEST_IDLE;

            when ST_SELECT_IR =>

                state_d <= ST_TEST_LOGIC_RESET when i_tms = '1' else ST_CAPTURE_IR;

            when ST_CAPTURE_IR =>

                state_d <= ST_EXIT1_IR when i_tms = '1' else ST_SHIFT_IR;

            when ST_SHIFT_IR =>

                state_d <= ST_EXIT1_IR when i_tms = '1' else ST_SHIFT_IR;

            when ST_EXIT1_IR =>

                state_d <= ST_UPDATE_IR when i_tms = '1' else ST_PAUSE_IR;

            when ST_PAUSE_IR =>

                state_d <= ST_EXIT2_IR when i_tms = '1' else ST_PAUSE_IR;

            when ST_EXIT2_IR =>

                state_d <= ST_UPDATE_IR when i_tms = '1' else ST_SHIFT_IR;

            when ST_UPDATE_IR =>

                state_d <= ST_SELECT_DR when i_tms = '1' else ST_RUN_TEST_IDLE;

        end case;

    end process proc_next;

    proc_tap : process (i_tck, i_trst_n) is
    begin

        if i_trst_n = '0' then
            state_q    <= ST_TEST_LOGIC_RESET;
            ir_shift_q <= IR_CAPTURE;
            ir_q       <= IR_IDCODE;
        elsif rising_edge(i_tck) then
            state_q <= state_d;

            case state_q is

                when ST_TEST_LOGIC_RESET =>

                    ir_q <= IR_IDCODE;

                when ST_CAPTURE_IR =>

                    ir_shift_q <= IR_CAPTURE;

                when ST_SHIFT_IR =>

                    ir_shift_q <= i_tdi & ir_shift_q(IR_BITS - 1 downto 1);

                when ST_UPDATE_IR =>

                    ir_q <= ir_shift_q;

                when others =>

                    null;

            end case;

        end if;

    end process proc_tap;

    proc_tdo : process (i_tck, i_trst_n) is
    begin

        if i_trst_n = '0' then
            tdo_q <= '0';
        elsif falling_edge(i_tck) then
            if state_q = ST_SHIFT_IR then
                tdo_q <= ir_shift_q(0);
            else
                tdo_q <= i_dr_tdo;
            end if;
        end if;

    end process proc_tdo;

    o_tdo     <= tdo_q;
    o_ir      <= ir_q;
    o_capture <= '1' when state_q = ST_CAPTURE_DR else '0';
    o_shift   <= '1' when state_q = ST_SHIFT_DR else '0';
    o_update  <= '1' when state_q = ST_UPDATE_DR else '0';

end architecture rtl;
