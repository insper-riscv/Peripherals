# Estrutura, interface e testes

🌐 [Português](../../pt-br/repository/structure.md) · [English](../../en/repository/structure.md)

## 1. Pastas dos periféricos

### 1.1. Bases

| Pasta | Conteúdo |
| :--- | :--- |
| `src/common/` | Submódulo Common-Components, editado só na origem. |

### 1.2. Tempo, interrupções, entrada e saída

| Pasta | Conteúdo |
| :--- | :--- |
| `src/timer/soc/` | Contador com `TOP`, prescaler, comparador de ciclo de trabalho, status de estouro e interrupção. |
| `src/CLINT/soc/` | `mtime` de 64 bits com vai-um registrado, `mtimecmp`, `msip` e as duas saídas de interrupção. |
| `src/PLIC/soc/` | Gateways de nível, árbitro por prioridade com desempate por id, registradores do `riscv-plic-1.0.0` e saída `MEIP`. |
| `src/GPIO/soc/` | Grupos adaptativos com direção, saída (carga, set, clear, toggle), pinos sincronizados e interrupções por pino. |
| `src/GPIO/asic/` | Pinos do GPIO no alvo ASIC, sobre o banco de células de E/S como caixa-preta, com modelo em `sim/`. |
| `src/display/` | Registrador do valor, conversor de hexadecimal para segmentos (`soc/`) e casca do Virtual JTAG (`cyclone-v/`). |
| `src/LCD/soc/` | Registradores e fila de escrita (`lcd_regs`), barramento paralelo (`lcd_phy`), inicialização opcional (`lcd_init`) e topo `lcd`. |
| `src/IR/soc/` | Filtro e medidor de pulsos, decodificador NEC, fila de quadros e registradores (`ir_receiver`). |
| `src/PS2/host/` | Um canal físico (`ps2_host`): sincronizador, filtro de glitch, quadros de 11 bits com paridade e envio de comandos. |
| `src/PS2/keyboard/` | Fila de scancodes, status com estouro e erro, envio de comandos e interrupção de nível. |
| `src/PS2/mouse/` | Decodificador de protocolo, acumuladores saturados, registradores (`ps2_mouse`) e topo `ps2_mouse_top` com o `ps2_host`. |

### 1.3. Comunicação e armazenamento

| Pasta | Conteúdo |
| :--- | :--- |
| `src/UART/serial/` | Filas de RX e TX, registradores e interrupção, com a camada física `uart2bus` do OpenCores trazida para o repositório. |
| `src/UART/jtag/` | Bytes entre o núcleo e o computador pelo Virtual JTAG (`jtag_uart`); a casca da placa fica em `cyclone-v/`. |
| `src/UART/console/` | Escolhe por generic entre `jtag` e `pins` e aplica a polaridade dos pinos (`console`). |
| `src/SPI/master/` | Mestre (`spi_master`) e topo com filas, linhas de seleção de chip e interrupção (`spi`). |
| `src/I2C/soc/` | Máquina de linha (`i2c_core`) e registradores com interrupção (`i2c_master`), pinos como saída-baixa e entrada. |
| `src/ETH/mac/`, `src/ETH/mdio/` | MAC em MII (`eth`): transmissor, receptor, FIFO assíncrona, memória de quadros, CRC-32 e mestre MDIO. |
| `src/ETH/rgmii/` | O mesmo MAC em RGMII (`eth_rgmii`, `eth_rgmii_mac`), com registradores DDR em `altera/` e `sim/`. |
| `src/WIFI/nina/` | Registradores de controle (reset, boot, ACK) e topo com o mestre SPI e a UART do repositório (`wifi`). |
| `src/USB/soc/` | Mestre do barramento paralelo com temporização configurável, registradores, topo `usb_bridge` e driver C23 em `driver/c/`. |
| `src/SD/spi/` | Mestre SPI fixo em modo 0 e 8 bits (`sd_spi_phy`) e topo com filas, seleção de chip e interrupção (`sd_spi`). |
| `src/SD/native/` | Clock (`sd_clock_gen`), comando (`sd_cmd`), dados (`sd_data`), CRC7, CRC16, buffer de bloco e topo `sd_native`. |
| `src/flash-controller/soc/` | Comandos de apagar, gravar e proteger levados ao chip de FLASH do repositório Memory. |

### 1.4. Vídeo, áudio, sensores e conversores

| Pasta | Conteúdo |
| :--- | :--- |
| `src/video/soc/` | Temporização por generics, framebuffer de duas portas, pixel indexado ou direto, backend VGA e registradores (`video`). |
| `src/HDMI/soc/` | Saída para o ADV7513 (`hdmi_tx`) e o invólucro `hdmi_tmds_tx`, sobre a temporização e a memória do vídeo. |
| `src/HDMI/adv7513/` | Escritor I2C e sequenciador de inicialização do chip por tabela. |
| `src/HDMI/tmds/` | Codificador, serializador, registrador DDR (`altera/` na placa, `sim/` na simulação) e topo `tmds_tx`. |
| `src/TV/soc/` | Receptor BT.656, captura de um quadro com decimação, conversão para RGB565 ou luminância e registradores (`tv`). |
| `src/MIPI/soc/`, `src/MIPI/ddr/` | Lane do D-PHY, pacotes com ECC e CRC-16, captura de um recorte, registradores (`mipi`) e DDR de entrada. |
| `src/audio/soc/` | Clock mestre fracionário, clocks de bit e de canal, serializador, desserializador, tom de teste e filas (`audio`). |
| `src/ADC/soc/` | Sequenciador de varredura sobre a interface Avalon-ST (`max10_adc_sequencer`) e registradores por canal (`max10_adc`). |
| `src/ADC/max10/` | Só para a placa: IP `altera_modular_adc`, PLL de 10 MHz, topo `max10_adc_shell` e script em `ip/`. |
| `src/ADC/sweep/`, `adc128s022/`, `ltc2308/` | Varredura comum (`adc_sweep`) e os controladores dos conversores de oito canais. |
| `src/ADXL345/` | Controladores do acelerômetro por SPI (`adxl345`) e por I2C (`adxl345_i2c`). |

## 2. Testes, provas e documentos

| Pasta | Conteúdo |
| :--- | :--- |
| `tests/python/` | Testes cocotb por entidade, o catálogo `tests.json` e o programa que os conduz. |
| `tests/vhdl/` | Bancadas VHDL que expõem pinos e linhas ao cocotb (tabela abaixo). |
| `tests/c/` | Testes dos drivers em C no computador, modelo da ponte USB e conferências de C e Rust do CI. |
| `tests/quartus/` | Script que gera o IP do ADC e sintetiza o `max10_adc_shell` no Quartus Prime Lite. |
| `formal/` | Propriedades em SystemVerilog, o `run.py` com os pacotes `flow/` e `suite/` e o agregador dos engines. |
| `docs/pt-br/`, `docs/en/` | Um documento por periférico, além dos contratos, das provas formais e dos defeitos. |

| Bancada em `tests/vhdl/` | O que expõe |
| :--- | :--- |
| `gpio_tb` | Permite ao cocotb dirigir os pinos `inout` do GPIO. |
| `gpio_input_low_tb` | GPIO de entrada com pinos ativos em nível baixo. |
| `gpio_cell_tb`, `gpio_expansion_sequence_tb` | Célula do GPIO e sequência de expansão. |
| `seg_display_tb`, `seg_display_zero_tb` | Display de sete segmentos. |
| `ps2_host_tb` | Dois canais `ps2_host`. |
| `ps2_keyboard_tb` | Teclado com as linhas acessíveis ao cocotb. |
| `ps2_mouse_top_tb` | Mouse ligado ao `ps2_host`. |
| `ps2_cable_tb` | Teclado e mouse ativos ao mesmo tempo. |
| `i2c_master_tb` | Mestre I2C. |
| `adxl345_i2c_tb` | Barramento I2C e pinos de interrupção acessíveis ao cocotb. |
| `max10_adc_tb`, `max10_adc_core_model` | ADC do MAX 10 e o modelo comportamental do seu núcleo. |
| `console_equiv` | Miter que a prova formal usa para comparar o console com o bloco escolhido. |

## 3. Interface de barramento

Os periféricos seguem o [contrato de barramento do Core](https://github.com/insper-riscv/Core/blob/main/docs/pt-br/contracts/02-barramento-e-memoria.md). O mapa de registradores de cada um está no seu documento e no código da entidade.

| Porta | Função |
| :--- | :--- |
| `i_clk`, `i_rst` | Clock e reset. |
| `i_data_in`, `o_data_out` | Dados de escrita e de leitura. |
| `i_address` | Deslocamento em palavras dentro do periférico. |
| `i_write` | Pulso de escrita. |
| `i_read` | Pulso de leitura, só nos periféricos que precisam dele. |
| `o_irq` | Interrupção, só nos periféricos que interrompem. |

| Exceção | Portas |
| :--- | :--- |
| `clint` | `o_irq_timer`, `o_irq_software` |
| `plic` | `o_meip` no lugar de `o_irq` |
| `seg_display` | Leitura em `o_rdata` |
| `console`, `jtag_uart` | `i_addr`, `i_wdata`, `i_we`, `i_re`, `o_rdata` |

O GPIO, o `timer` e o mouse PS/2 têm ainda uma entidade `*_operation_decoder`, que converte endereço e pulsos em habilitações.

## 4. Comandos

A imagem `ghcr.io/insper-riscv/ci-vhdl:latest`, do repositório [Infra](https://github.com/insper-riscv/Infra), traz GHDL, Yosys, SymbiYosys, os solvers Yices e Bitwuzla, `uv`, Python 3.14 e cocotb.

```bash
uv sync --locked
make check    # sintaxe VHDL de todos os fontes, em ordem de dependência, e dos shells de placa (megafunções da Intel substituídas por declarações mínimas)
make test     # testes cocotb por entidade (make test TEST=GPIO para um alvo)
make paths    # caminhos do paths.yaml e árvore do repositório
make formal   # provas formais, com o engine de FORMAL_ENGINE (padrão bitwuzla)
```

Veja também as [provas formais](../formal/formal.md) e os [drivers](../../../DRIVERS.md).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
