# Índice da documentação

🌐 [Português](../pt-br/README.md) · [English](../en/README.md)

## 1. Repositório

| Documento | Assunto |
| :--- | :--- |
| [structure.md](repository/structure.md) | Pastas, portas do barramento e testes. |
| [DRIVERS.md](../../DRIVERS.md) | Drivers em C e Rust. |
| [RUST-DRIVER-INVARIANTS.md](../../RUST-DRIVER-INVARIANTS.md) | Invariantes dos drivers em Rust. |
| [usb_driver.md](USB/usb_driver.md) | Driver em C da ponte USB e do chip CY7C67200. |
| [ps2_host.md](PS2/ps2_host.md) | Camada física PS/2, usada por teclado e mouse. |
| [sd_cartao.md](SD/sd_cartao.md) | Cartão SD no SoC, cru ou com sistema de arquivos. |
| [formal.md](formal/formal.md) | O que as provas formais garantem e como rodam. |
| [README.md](bugs/README.md) | Defeitos encontrados nos periféricos e suas correções. |
| [GPIO_READ_MAP_SHIFTED.md](bugs/GPIO_READ_MAP_SHIFTED.md) | Defeito do mapa de leitura do GPIO. |
| [READ_TO_CLEAR_RACE.md](bugs/READ_TO_CLEAR_RACE.md) | Defeito do status que se limpa na leitura. |
| [TIMER_OVERFLOW_READBACK_LEVEL.md](bugs/TIMER_OVERFLOW_READBACK_LEVEL.md) | Defeito da leitura do estouro do timer. |
| [JTAG_UART_RESPOSTA_PERDIDA.md](bugs/JTAG_UART_RESPOSTA_PERDIDA.md) | Defeito de bytes perdidos na UART sobre JTAG. |
| [01-es-de-placa.md](contracts/01-es-de-placa.md) | Contrato K8 de entrada e saída da placa. |
| [02-console.md](contracts/02-console.md) | Contrato K9 do console. |
| [02-barramento-e-memoria.md](https://github.com/insper-riscv/Core/blob/main/docs/pt-br/contracts/02-barramento-e-memoria.md) | Protocolo de barramento, no repositório Core. |

## 2. Periféricos

### 2.1. Tempo e interrupções

| Documento | Assunto |
| :--- | :--- |
| [timer.md](timer/timer.md) | Temporizador com prescaler, interrupção de estouro e saída PWM. |
| [trace.md](trace/trace.md) | Destino em RAM, funil, pinos e ponte ATB do trace do processador. |
| [clint.md](CLINT/clint.md) | Temporizador de máquina do RISC-V e interrupção de software. |
| [plic.md](PLIC/plic.md) | Controlador que prioriza as interrupções externas e as entrega ao núcleo. |
| [debug.md](debug/debug.md) | Debug Module e JTAG, que ligam o depurador ao hart. |

### 2.2. Entrada e saída

| Documento | Assunto |
| :--- | :--- |
| [gpio.md](GPIO/gpio.md) | Pinos configuráveis em grupos, com interrupção por borda ou nível. |
| [gpio_input.md](GPIO/gpio_input.md) | GPIO só de entrada, para pinos que não podem ser saída. |
| [seg_display.md](display/seg_display.md) | Display de sete segmentos, escrito pelo núcleo ou pelo computador via JTAG. |
| [lcd.md](LCD/lcd.md) | LCD de 16x2 caracteres (HD44780). |
| [ir_receiver.md](IR/ir_receiver.md) | Receptor de controle remoto infravermelho no protocolo NEC. |
| [ps2_keyboard.md](PS2/ps2_keyboard.md) | Teclado PS/2 com fila de códigos de tecla. |
| [ps2_mouse.md](PS2/ps2_mouse.md) | Mouse PS/2 com deslocamento acumulado e botões. |

### 2.3. Comunicação

| Documento | Assunto |
| :--- | :--- |
| [serial_uart.md](UART/serial_uart.md) | Porta serial com filas, paridade e controle de fluxo opcionais. |
| [jtag_uart.md](UART/jtag_uart.md) | Troca de bytes com o computador pelo cabo de programação (JTAG). |
| [console.md](UART/console.md) | Terminal de texto único, sobre JTAG ou sobre os pinos seriais. |
| [spi.md](SPI/spi.md) | Mestre SPI genérico, com várias linhas de seleção de chip. |
| [i2c_master.md](I2C/i2c_master.md) | Mestre I2C de uso geral. |
| [eth.md](ETH/eth.md) | Ethernet de 10 e 100 Mbit/s pela interface MII. |
| [eth_rgmii.md](ETH/eth_rgmii.md) | Ethernet de 10, 100 e 1000 Mbit/s pela interface RGMII. |
| [wifi.md](WIFI/wifi.md) | Ponte para o módulo Wi-Fi NINA. |
| [usb_bridge.md](USB/usb_bridge.md) | Ponte paralela para o chip USB da placa. |

### 2.4. Armazenamento

| Documento | Assunto |
| :--- | :--- |
| [sd_spi.md](SD/sd_spi.md) | Cartão SD no modo SPI. |
| [sd_native.md](SD/sd_native.md) | Cartão SD no modo nativo, com uma ou quatro linhas de dados. |
| [flash_controller.md](flash-controller/flash_controller.md) | Comandos para apagar, gravar e proteger o chip de FLASH. |

### 2.5. Vídeo

| Documento | Assunto |
| :--- | :--- |
| [video.md](video/video.md) | Saída VGA com framebuffer. |
| [hdmi_tx.md](HDMI/hdmi_tx.md) | Saída HDMI pelo chip transmissor ADV7513. |
| [tmds_tx.md](HDMI/tmds_tx.md) | Gerador dos sinais TMDS de um conector HDMI ligado à FPGA. |
| [hdmi_tmds_tx.md](HDMI/hdmi_tmds_tx.md) | Saída HDMI programável sobre o `tmds_tx`, sem chip transmissor. |
| [tv.md](TV/tv.md) | Captura de vídeo analógico pelo decodificador ADV7180. |
| [mipi.md](MIPI/mipi.md) | Receptor de câmera MIPI CSI-2. |

### 2.6. Áudio

| Documento | Assunto |
| :--- | :--- |
| [audio.md](audio/audio.md) | Entrada e saída de áudio I2S para o codec WM8731. |
| [hdmi_audio.md](HDMI/hdmi_audio.md) | Reprodução de áudio pelo HDMI do chip ADV7513. |

### 2.7. Sensores e conversores A/D

| Documento | Assunto |
| :--- | :--- |
| [max10_adc.md](ADC/max10_adc.md) | Conversor A/D interno da FPGA MAX 10. |
| [adc128s022.md](ADC/adc128s022.md) | Conversor A/D ADC128S022 de oito canais. |
| [ltc2308.md](ADC/ltc2308.md) | Conversor A/D LTC2308 de oito canais. |
| [adxl345.md](ADXL345/adxl345.md) | Acelerômetro ADXL345 ligado por SPI. |
| [adxl345_i2c.md](ADXL345/adxl345_i2c.md) | Acelerômetro ADXL345 ligado por I2C. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../LICENSE).
