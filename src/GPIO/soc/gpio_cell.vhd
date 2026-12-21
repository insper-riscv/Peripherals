-- =============================================================================
-- Célula de E/S de uso geral de um bit
--
-- Liga o processador a um pino bidirecional, com controle de direção, operações
-- de saída (carregar, ligar, limpar e inverter) e configuração de interrupção
-- (máscaras, detecção de borda e nível). O status de interrupção é W1C: escrever 1
-- o limpa, a leitura não o altera, e um evento no ciclo da limpeza vence a limpeza.
-- Oferece ao processador um multiplexador de leitura do estado interno.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

library work;

entity gpio_cell is
    generic (
        -- Direção do pino: 0 livre (registrador DIR), 1 fixa em entrada, 2 fixa em saída.
        -- Num pino fixo, DIR lê o valor fixo e ignora a escrita.
        dir_mode   : natural range 0 to 2 := 0;
        -- Polaridade do pino: '1' faz o pino valer o oposto do que o programa vê (ativo em nível baixo).
        active_low : boolean := false
    );
    port (
        -- Clock do módulo.
        i_clk : in    std_logic;
        -- Reset, ativo em '1'.
        i_rst : in    std_logic;

        -- Dado de 1 bit vindo do processador.
        i_data_in  : in    std_logic;
        -- Estado interno lido pelo processador, um bit por registrador.
        o_data_out : out   std_logic_vector(7 downto 0);

        -- Habilitações de escrita dos registradores, na ordem do mapa de bits do decodificador.
        i_wr_signals : in    std_logic_vector(7 downto 0);
        -- Operação de saída: 00 carrega, 01 liga, 10 limpa, 11 inverte.
        i_wr_op      : in    std_logic_vector(1 downto 0);

        -- Valor que o pino físico tem agora, vindo do bloco que liga o tristate.
        i_pin     : in    std_logic;
        -- Valor que a célula dirige ao pino, com a polaridade aplicada.
        o_pin_drv : out   std_logic;
        -- A célula dirige o pino ('1') ou o solta em alta impedância ('0').
        o_pin_en  : out   std_logic
    );
end entity gpio_cell;

architecture rtl of gpio_cell is

    -- Registrador de direção (0 = entrada, 1 = saída).
    signal   dir_reg          : std_logic;
    -- Registrador de direção escrito pelo programa (vale só no modo livre).
    signal   dir_written      : std_logic;
    -- Registrador de saída, o valor enviado ao pino.
    signal   out_reg          : std_logic;
    -- Entrada do pino sincronizada com o clock.
    signal   pin_input        : std_logic;
    -- Resultado do multiplexador das operações de escrita.
    signal   mux_write        : std_logic;
    -- Máscara global de interrupção da célula.
    signal   irq_mask         : std_logic;
    -- Máscara de interrupção por borda de subida.
    signal   irq_rise_mask    : std_logic;
    -- Máscara de interrupção por borda de descida.
    signal   irq_fall_mask    : std_logic;
    -- Modo de nível: a máscara de subida vale nível alto e a de descida, nível baixo.
    signal   irq_level_mode   : std_logic;
    -- Uma condição de nível habilitada vale neste ciclo.
    signal   level_logic      : std_logic;
    -- Uma borda habilitada foi detectada neste ciclo (modo de borda).
    signal   edge_logic       : std_logic;
    -- Registrador de status de interrupção.
    signal   irq_status       : std_logic;
    -- Valor anterior do pino, para detectar bordas.
    signal   prev_pin_input   : std_logic;
    -- Uma borda habilitada foi detectada neste ciclo.
    signal   interrupt_logic  : std_logic;
    -- Resultado do multiplexador de escrita em formato de vetor de 1 bit.
    signal   mux_write_vector : std_logic_vector(0 downto 0);
    -- Dado de carga em formato de vetor de 1 bit.
    signal   load_vector      : std_logic_vector(0 downto 0);
    -- Valor invertido da saída em formato de vetor de 1 bit.
    signal   toggle_vector    : std_logic_vector(0 downto 0);
    -- Habilita a escrita do registrador de saída.
    signal   out_enable       : std_logic;
    -- Limpa o status de interrupção (reset).
    signal   irq_clear        : std_logic;
    -- Pedido de limpeza do status: escrita de 1 no registrador de status (W1C).
    signal   irq_clear_write  : std_logic;
    -- Liga o status de interrupção (borda detectada com a máscara ligada).
    signal   irq_set          : std_logic;
    -- Próximo valor do status: o evento tem prioridade sobre a limpeza.
    signal   irq_next_vector  : std_logic_vector(0 downto 0);
    -- Valor lógico do pino, com a polaridade do generic já aplicada (o que o programa vê).
    signal   pin_logic        : std_logic;
    -- Valor lógico que a célula dirige ao pino, antes da polaridade.
    signal   drive_logic      : std_logic;
    -- Operando que liga o bit, em formato de vetor de 1 bit.
    constant SET_VECTOR       : std_logic_vector(0 downto 0) := "1";
    -- Operando que limpa o bit, em formato de vetor de 1 bit.
    constant CLEAR_VECTOR     : std_logic_vector(0 downto 0) := "0";
    -- Saída de 1 bit do registrador de status, em formato de vetor.
    signal   irq_status_q     : std_logic_vector(0 downto 0);

begin

    assert dir_mode <= 2
        report "gpio_cell: dir_mode vale " & integer'image(dir_mode) & " e deve estar entre 0 e 2"
        severity failure;

    -- A polaridade fica só aqui: o programa vê e escreve sempre ativo em '1', e o pino inverte os dois sentidos.
    pin_logic   <= not i_pin when active_low else i_pin;
    drive_logic <= not out_reg when active_low else out_reg;

    load_vector   <= (0 => i_data_in);
    toggle_vector <= (0 => not out_reg);
    out_enable    <= i_wr_signals(1) or (i_wr_signals(2) and i_data_in);
    irq_clear     <= i_rst;
    irq_set       <= interrupt_logic and irq_mask;

    irq_clear_write <= i_wr_signals(6) and i_data_in;
    irq_next_vector <= (0 => irq_set or (irq_status and not irq_clear_write));

    -----------------------------------------------------------------------------
    -- Registrador de direção: controla se o pino é entrada ou saída.
    -- 0 = entrada, 1 = saída
    -----------------------------------------------------------------------------
    inst_reg_dir : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => i_wr_signals(0),
            i_d      => i_data_in,
            o_d      => dir_written
        );

    -----------------------------------------------------------------------------
    -- Multiplexador das operações de escrita.
    -- Seletor 00 = carrega, 01 = liga, 10 = limpa, 11 = inverte
    -----------------------------------------------------------------------------
    inst_mux_write : entity work.mux_4x1
        generic map (
            data_width => 1
        )
        port map (
            i_d0  => load_vector,
            i_d1  => SET_VECTOR,
            i_d2  => CLEAR_VECTOR,
            i_d3  => toggle_vector,
            i_sel => i_wr_op,
            o_d   => mux_write_vector
        );

    -- Desempacota o resultado do multiplexador (mux_write é std_logic)
    mux_write <= mux_write_vector(0); -- Converte o vetor de 1 bit em std_logic

    -----------------------------------------------------------------------------
    -- Registrador de saída: guarda o valor enviado ao pino.
    -- Habilitado nas cargas e quando o bit é selecionado (dado de entrada = 1) em ligar, limpar e inverter.
    -----------------------------------------------------------------------------
    inst_reg_out : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => out_enable,
            i_d      => mux_write,
            o_d      => out_reg
        );

    -----------------------------------------------------------------------------
    -- Direção efetiva: o registrador no modo livre, e o valor fixo nos outros modos.
    -- O bloco que contém a célula liga o tristate do pino com o_pin_en e o_pin_drv.
    -----------------------------------------------------------------------------
    dir_reg   <= dir_written when dir_mode = 0 else '0' when dir_mode = 1 else '1';
    o_pin_en  <= dir_reg;
    o_pin_drv <= drive_logic;

    -----------------------------------------------------------------------------
    -- Sincronizador: leva a entrada assíncrona do pino ao domínio do clock.
    -- Evita metaestabilidade na leitura do pino.
    -----------------------------------------------------------------------------
    inst_sync : entity work.synchronizer
        generic map (
            stages => 2, data_width => 1
        )
        port map (
            i_clk  => i_clk,
            i_d(0) => pin_logic,
            o_d(0) => pin_input
        );

    -----------------------------------------------------------------------------
    -- Registrador do valor anterior do pino.
    -- Usado na detecção de bordas da lógica de interrupção.
    -----------------------------------------------------------------------------
    inst_reg_prev : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => '0',
            i_enable => '1',
            i_d      => pin_input,
            o_d      => prev_pin_input
        );

    -----------------------------------------------------------------------------
    -- Registrador de máscara de interrupção: habilita ou desabilita as interrupções desta célula.
    -- Com irq_mask = '1' as interrupções estão habilitadas; com '0', desabilitadas.
    -----------------------------------------------------------------------------
    inst_irq_mask : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => i_wr_signals(3),
            i_d      => i_data_in,
            o_d      => irq_mask
        );

    -----------------------------------------------------------------------------
    -- Registrador de máscara de borda de subida: controla a detecção de interrupção por borda de subida.
    -- Com irq_rise_mask = '1' as interrupções por borda de subida estão habilitadas; com '0', desabilitadas.
    -----------------------------------------------------------------------------
    inst_irq_rise : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => i_wr_signals(4),
            i_d      => i_data_in,
            o_d      => irq_rise_mask
        );

    --------------------------------------------------------------------------
    -- Registrador de máscara de borda de descida: controla a detecção de interrupção por borda de descida.
    -- Com irq_fall_mask = '1' as interrupções por borda de descida estão habilitadas; com '0', desabilitadas.
    --------------------------------------------------------------------------
    inst_irq_fall : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => i_wr_signals(5),
            i_d      => i_data_in,
            o_d      => irq_fall_mask
        );

    -----------------------------------------------------------------------------
    -- Lógica de interrupção: detecta bordas de subida e de descida no pino.
    -- Gera o sinal de interrupção se a máscara correspondente estiver ligada.
    -- Borda de subida: pin_input passa de 0 a 1 (prev_pin_input = 0, pin_input = 1)
    -- Borda de descida: pin_input passa de 1 a 0 (prev_pin_input = 1, pin_input = 0)
    -----------------------------------------------------------------------------
    edge_logic <= (irq_rise_mask and (pin_input and not prev_pin_input)) or
                  (irq_fall_mask and (not pin_input and prev_pin_input)); -- Detecção de borda

    -----------------------------------------------------------------------------
    -- Modo de nível: com irq_level_mode = '1' a máscara de subida habilita a
    -- interrupção enquanto o pino está em nível alto, e a de descida enquanto
    -- está em nível baixo. O status religa a cada ciclo enquanto a condição vale.
    -----------------------------------------------------------------------------
    inst_irq_level : entity work.flip_flop
        port map (
            i_clk    => i_clk,
            i_rst    => i_rst,
            i_enable => i_wr_signals(7),
            i_d      => i_data_in,
            o_d      => irq_level_mode
        );

    level_logic <= (irq_rise_mask and pin_input) or (irq_fall_mask and not pin_input);

    interrupt_logic <= level_logic when irq_level_mode = '1' else edge_logic;

    ----------------------------------------------------------------------------
    -- Registrador de status de interrupção desta célula.
    -- Com irq_status = '1' houve uma interrupção; com '0', nenhuma.
    -- O status é limpo quando o processador escreve '1' no registrador (W1C), e a leitura não o altera.
    -- O status liga quando a lógica de interrupção está em '1' e a máscara está habilitada.
    -- Evento e limpeza no mesmo ciclo: o evento vence e o status continua ligado.
    ----------------------------------------------------------------------------
    inst_irq_status : entity work.clearable_register
        generic map (
            data_width => 1
        )
        port map (
            i_clk    => i_clk,
            i_clear  => irq_clear,
            i_enable => '1',
            i_d      => irq_next_vector,
            o_d      => irq_status_q
        );

    irq_status <= irq_status_q(0);

    o_data_out(0) <= dir_reg;        -- Lê o registrador de direção
    o_data_out(1) <= out_reg;        -- Lê o registrador de saída
    o_data_out(2) <= pin_input;      -- Lê a entrada do pino
    o_data_out(3) <= irq_mask;       -- Lê a máscara de interrupção
    o_data_out(4) <= irq_rise_mask;  -- Lê a máscara de borda de subida
    o_data_out(5) <= irq_fall_mask;  -- Lê a máscara de borda de descida
    o_data_out(6) <= irq_status;     -- Lê o status de interrupção
    o_data_out(7) <= irq_level_mode; -- Lê o modo de nível

end architecture rtl;
