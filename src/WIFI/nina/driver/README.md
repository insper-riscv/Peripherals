# Driver WIFI

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-wifi-sys` e uma API segura `no_std` em `rust/insper-riscv-wifi`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_wifi_new(instance)` ou `Wifi::instance(instance)`; `Wifi::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/WIFI`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/WIFI/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_wifi_run` | Libera ou mantém o reset do módulo; a inicialização do firmware é assíncrona. |
| `rv32_wifi_bootloader_mode` | Leva o GPIO0 a nível baixo para o bootloader de firmware externo. |
| `rv32_wifi_rise_interrupt` | Habilita as interrupções de borda de subida do ACK. |
| `rv32_wifi_fall_interrupt` | Habilita as interrupções de borda de descida do ACK. |
| `rv32_wifi_acknowledge` | Lê a linha ACK do módulo, sincronizada. |
| `rv32_wifi_resetting` | Indica se um pulso de reset temporizado do módulo está ativo. |
| `rv32_wifi_clear_events` | Limpa as flags de borda de subida e de descida do ACK com escritas W1C. |
| `rv32_wifi_reset_pulse` | Solicita o pulso de reset temporizado pelo hardware; nenhum atraso de software é inventado. |
| `rv32_wifi_spi_busy` | Indica se o transporte SPI ainda tem trabalho pendente. |
| `rv32_wifi_spi_try_read` | Retira um byte do transporte SPI. |
| `rv32_wifi_spi_try_write` | Enfileira um byte do transporte SPI. |
| `rv32_wifi_spi_set_divider` | Define o divisor de meio clock do SPI. |
| `rv32_wifi_spi_select` | Altera o chip select somente com o transporte SPI ocioso. |
| `rv32_wifi_uart_try_read` | Retira um byte do transporte UART. |
| `rv32_wifi_uart_try_write` | Enfileira um byte do transporte UART. |
| `rv32_wifi_spi_clear_events` | Limpa os eventos persistentes do transporte SPI (W1C). |
| `rv32_wifi_uart_clear_errors` | Limpa as flags de estouro de recepção e de descarte de transmissão da UART (W1C). |

## 7. Escopo

Este driver expõe a interface de transporte e de controle do NINA, e não uma pilha de protocolo de comandos AT, WiFiNINA ou TCP/IP.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
