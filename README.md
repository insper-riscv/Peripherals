# Peripherals

🌐 [Português](README.md) · [English](README.en.md)

Periféricos em VHDL do SoC RISC-V RV32: os blocos mapeados em memória com que o núcleo conversa pelo barramento.
O núcleo, as memórias e os topos ficam em outros repositórios da organização [insper-riscv](https://github.com/insper-riscv).

## 1. Periféricos

Cada nome leva ao documento do periférico. Os que têm driver em C e Rust estão em [DRIVERS.md](DRIVERS.md).

### 1.1. Tempo e interrupções

| Periférico | O que faz |
| :--- | :--- |
| [`timer`](docs/pt-br/timer/timer.md) | Temporizador com prescaler, interrupção de estouro e saída PWM. |
| [`trace`](docs/pt-br/trace/trace.md) | Destino em RAM, funil, pinos e ponte ATB do trace do processador. |
| [`clint`](docs/pt-br/CLINT/clint.md) | Temporizador de máquina do RISC-V e interrupção de software. |
| [`plic`](docs/pt-br/PLIC/plic.md) | Controlador que prioriza as interrupções externas e as entrega ao núcleo. |
| [`jtag_debug`](docs/pt-br/debug/debug.md) | Debug Module e JTAG, que ligam o depurador ao hart. |

### 1.2. Entrada e saída

| Periférico | O que faz |
| :--- | :--- |
| [`gpio`](docs/pt-br/GPIO/gpio.md) | Pinos configuráveis em grupos, com interrupção por borda ou nível. |
| [`gpio_input`](docs/pt-br/GPIO/gpio_input.md) | GPIO só de entrada, para pinos que não podem ser saída. |
| [`seg_display`](docs/pt-br/display/seg_display.md) | Display de sete segmentos, escrito pelo núcleo ou pelo computador via JTAG. |
| [`lcd`](docs/pt-br/LCD/lcd.md) | LCD de 16x2 caracteres (HD44780). |
| [`ir_receiver`](docs/pt-br/IR/ir_receiver.md) | Receptor de controle remoto infravermelho no protocolo NEC. |
| [`ps2_keyboard`](docs/pt-br/PS2/ps2_keyboard.md) | Teclado PS/2 com fila de códigos de tecla. |
| [`ps2_mouse`](docs/pt-br/PS2/ps2_mouse.md) | Mouse PS/2 com deslocamento acumulado e botões. |

### 1.3. Comunicação

| Periférico | O que faz |
| :--- | :--- |
| [`uart`](docs/pt-br/UART/serial_uart.md) | Porta serial com filas, paridade e controle de fluxo opcionais. |
| [`jtag_uart`](docs/pt-br/UART/jtag_uart.md) | Troca de bytes com o computador pelo cabo de programação (JTAG). |
| [`console`](docs/pt-br/UART/console.md) | Terminal de texto único, sobre JTAG ou sobre os pinos seriais. |
| [`spi`](docs/pt-br/SPI/spi.md) | Mestre SPI genérico, com várias linhas de seleção de chip. |
| [`i2c_master`](docs/pt-br/I2C/i2c_master.md) | Mestre I2C de uso geral. |
| [`eth`](docs/pt-br/ETH/eth.md) | Ethernet de 10 e 100 Mbit/s pela interface MII. |
| [`eth_rgmii`](docs/pt-br/ETH/eth_rgmii.md) | Ethernet de 10, 100 e 1000 Mbit/s pela interface RGMII. |
| [`wifi`](docs/pt-br/WIFI/wifi.md) | Ponte para o módulo Wi-Fi NINA. |
| [`usb_bridge`](docs/pt-br/USB/usb_bridge.md) | Ponte paralela para o chip USB da placa. |

### 1.4. Armazenamento

| Periférico | O que faz |
| :--- | :--- |
| [`sd_spi`](docs/pt-br/SD/sd_spi.md) | Cartão SD no modo SPI. |
| [`sd_native`](docs/pt-br/SD/sd_native.md) | Cartão SD no modo nativo, com uma ou quatro linhas de dados. |
| [`flash_controller`](docs/pt-br/flash-controller/flash_controller.md) | Comandos para apagar, gravar e proteger o chip de FLASH. |

### 1.5. Vídeo

| Periférico | O que faz |
| :--- | :--- |
| [`video`](docs/pt-br/video/video.md) | Saída VGA com framebuffer. |
| [`hdmi_tx`](docs/pt-br/HDMI/hdmi_tx.md) | Saída HDMI pelo chip transmissor ADV7513. |
| [`tmds_tx`](docs/pt-br/HDMI/tmds_tx.md) | Gerador dos sinais TMDS de um conector HDMI ligado à FPGA. |
| [`hdmi_tmds_tx`](docs/pt-br/HDMI/hdmi_tmds_tx.md) | Saída HDMI programável sobre o `tmds_tx`, sem chip transmissor. |
| [`tv`](docs/pt-br/TV/tv.md) | Captura de vídeo analógico pelo decodificador ADV7180. |
| [`mipi`](docs/pt-br/MIPI/mipi.md) | Receptor de câmera MIPI CSI-2. |

### 1.6. Áudio

| Periférico | O que faz |
| :--- | :--- |
| [`audio`](docs/pt-br/audio/audio.md) | Entrada e saída de áudio I2S para o codec WM8731. |
| [`hdmi_audio`](docs/pt-br/HDMI/hdmi_audio.md) | Reprodução de áudio pelo HDMI do chip ADV7513. |

### 1.7. Sensores e conversores A/D

| Periférico | O que faz |
| :--- | :--- |
| [`max10_adc`](docs/pt-br/ADC/max10_adc.md) | Conversor A/D interno da FPGA MAX 10. |
| [`adc128s022`](docs/pt-br/ADC/adc128s022.md) | Conversor A/D ADC128S022 de oito canais. |
| [`ltc2308`](docs/pt-br/ADC/ltc2308.md) | Conversor A/D LTC2308 de oito canais. |
| [`adxl345`](docs/pt-br/ADXL345/adxl345.md) | Acelerômetro ADXL345 ligado por SPI. |
| [`adxl345_i2c`](docs/pt-br/ADXL345/adxl345_i2c.md) | Acelerômetro ADXL345 ligado por I2C. |

## 2. Como usar e testar

Para usar num projeto, adicione o repositório como submódulo e instancie a entidade, com o `Common-Components` junto.
Para testar, a imagem do CI já traz as ferramentas. Os comandos conferem a sintaxe, testam o GPIO e a árvore de arquivos.

```bash
git clone --recurse-submodules https://github.com/insper-riscv/Peripherals.git
cd Peripherals
docker run --rm -v "$PWD:/workspace" -w /workspace ghcr.io/insper-riscv/ci-vhdl:latest \
  bash -c "git config --global --add safe.directory /workspace &&
           uv sync --locked && make check && make test TEST=GPIO && make paths"
```

`make test` sem `TEST` roda todos os testes, e `make formal` roda as provas formais, que levam mais de uma hora.

## 3. Por onde começar

| Quero | Leia |
| :--- | :--- |
| Achar um documento | [Índice da documentação](docs/pt-br/README.md) |
| Programar um periférico em C ou Rust | [Drivers](DRIVERS.md) |
| Entender as pastas e as portas | [Estrutura e interface](docs/pt-br/repository/structure.md) |
| Ver o que as provas formais garantem | [Verificação formal](docs/pt-br/formal/formal.md) |
| Contribuir | [CONTRIBUTING.md](CONTRIBUTING.md) |

## 4. Licença

Os autores estão em [AUTHORS.md](AUTHORS.md) e os dados para citação em [CITATION.cff](CITATION.cff).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
