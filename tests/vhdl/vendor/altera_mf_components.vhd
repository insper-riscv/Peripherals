-- ============================================================================
-- Declarações mínimas das megafunções da Intel usadas pelos shells de placa
-- ============================================================================
-- Substitui, só na análise sintática do GHDL (make check-shells), o pacote
-- altera_mf_components da Intel, que a imagem de toolchain não traz. Declara
-- apenas os componentes e os genéricos que o repositório instancia
-- (altddio_in, altddio_out e sld_virtual_jtag). Não há corpo nem entidade:
-- os shells são analisados, não elaborados nem simulados.
-- ============================================================================

library ieee;
use ieee.std_logic_1164.all;

package altera_mf_components is

    -- Registrador DDR de entrada: captura nas duas bordas do clock.
    component altddio_in is
        generic (
            -- Largura em bits do dado.
            width                  : positive := 1;
            -- Inverte o clock de entrada ("ON" ou "OFF").
            invert_input_clocks    : string   := "OFF";
            -- Família do dispositivo de destino.
            intended_device_family : string   := "UNUSED";
            -- Dica de síntese.
            lpm_hint               : string   := "UNUSED";
            -- Tipo da megafunção.
            lpm_type               : string   := "altddio_in"
        );
        port (
            -- Dado do pino.
            datain    : in    std_logic_vector(width - 1 downto 0);
            -- Clock de captura.
            inclock   : in    std_logic;
            -- Dado da metade alta do clock.
            dataout_h : out   std_logic_vector(width - 1 downto 0);
            -- Dado da metade baixa do clock.
            dataout_l : out   std_logic_vector(width - 1 downto 0)
        );
    end component altddio_in;

    -- Registrador DDR de saída: lança dados nas duas bordas do clock.
    component altddio_out is
        generic (
            -- Largura em bits do dado.
            width                  : positive := 1;
            -- Estende o desligamento da saída ("ON" ou "OFF").
            extend_oe_disable      : string   := "OFF";
            -- Família do dispositivo de destino.
            intended_device_family : string   := "UNUSED";
            -- Inverte a saída ("ON" ou "OFF").
            invert_output          : string   := "OFF";
            -- Dica de síntese.
            lpm_hint               : string   := "UNUSED";
            -- Tipo da megafunção.
            lpm_type               : string   := "altddio_out";
            -- Registro do habilitador de saída.
            oe_reg                 : string   := "UNREGISTERED";
            -- Nível da saída depois da configuração ("ON" ou "OFF").
            power_up_high          : string   := "OFF"
        );
        port (
            -- Dado da metade alta do clock.
            datain_h : in    std_logic_vector(width - 1 downto 0);
            -- Dado da metade baixa do clock.
            datain_l : in    std_logic_vector(width - 1 downto 0);
            -- Clock de saída.
            outclock : in    std_logic;
            -- Dado do pino.
            dataout  : out   std_logic_vector(width - 1 downto 0)
        );
    end component altddio_out;

    -- Instância do Virtual JTAG da Intel.
    component sld_virtual_jtag is
        generic (
            -- Tipo da megafunção.
            lpm_type                : string   := "sld_virtual_jtag";
            -- Dica com o índice da instância.
            lpm_hint                : string   := "UNUSED";
            -- Índice automático ("YES" ou "NO").
            sld_auto_instance_index : string   := "NO";
            -- Índice da instância.
            sld_instance_index      : natural  := 0;
            -- Largura do registrador de instrução.
            sld_ir_width            : positive := 1;
            -- Número de varreduras da simulação.
            sld_sim_n_scan          : natural  := 0;
            -- Comprimento total da simulação.
            sld_sim_total_length    : natural  := 0;
            -- Ação da simulação.
            sld_sim_action          : string   := ""
        );
        port (
            -- Dado de saída do usuário para o JTAG.
            tdo                : in    std_logic;
            -- Registrador de instrução de saída.
            ir_out             : in    std_logic_vector(sld_ir_width - 1 downto 0);
            -- Clock do JTAG.
            tck                : out   std_logic;
            -- Dado de entrada do JTAG.
            tdi                : out   std_logic;
            -- Registrador de instrução de entrada.
            ir_in              : out   std_logic_vector(sld_ir_width - 1 downto 0);
            -- Estado Capture-DR virtual.
            virtual_state_cdr  : out   std_logic;
            -- Estado Shift-DR virtual.
            virtual_state_sdr  : out   std_logic;
            -- Estado Exit1-DR virtual.
            virtual_state_e1dr : out   std_logic;
            -- Estado Pause-DR virtual.
            virtual_state_pdr  : out   std_logic;
            -- Estado Exit2-DR virtual.
            virtual_state_e2dr : out   std_logic;
            -- Estado Update-DR virtual.
            virtual_state_udr  : out   std_logic;
            -- Estado Capture-IR virtual.
            virtual_state_cir  : out   std_logic;
            -- Estado Update-IR virtual.
            virtual_state_uir  : out   std_logic
        );
    end component sld_virtual_jtag;

end package altera_mf_components;
