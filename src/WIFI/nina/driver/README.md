# Driver WIFI

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-wifi-sys` e uma API segura `no_std` em `rust/insper-riscv-wifi`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32WifiNew(instance)` ou `Wifi::instance(instance)`; `Wifi::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/WIFI`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/WIFI/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32WifiRun` | Libera ou mantém o reset do módulo; a inicialização do firmware é assíncrona. |
| `Rv32WifiBootloaderMode` | Leva o GPIO0 a nível baixo para o bootloader de firmware externo. |
| `Rv32WifiRiseInterrupt` | Habilita as interrupções de borda de subida do ACK. |
| `Rv32WifiFallInterrupt` | Habilita as interrupções de borda de descida do ACK. |
| `Rv32WifiAcknowledge` | Lê a linha ACK do módulo, sincronizada. |
| `Rv32WifiResetting` | Indica se um pulso de reset temporizado do módulo está ativo. |
| `Rv32WifiClearEvents` | Limpa as flags de borda de subida e de descida do ACK com escritas W1C. |
| `Rv32WifiResetPulse` | Solicita o pulso de reset temporizado pelo hardware; nenhum atraso de software é inventado. |
| `Rv32WifiSpiBusy` | Indica se o transporte SPI ainda tem trabalho pendente. |
| `Rv32WifiSpiTryRead` | Retira um byte do transporte SPI. |
| `Rv32WifiSpiTryWrite` | Enfileira um byte do transporte SPI. |
| `Rv32WifiSpiSetDivider` | Define o divisor de meio clock do SPI. |
| `Rv32WifiSpiSelect` | Altera o chip select somente com o transporte SPI ocioso. |
| `Rv32WifiUartTryRead` | Retira um byte do transporte UART. |
| `Rv32WifiUartTryWrite` | Enfileira um byte do transporte UART. |
| `Rv32WifiSpiClearEvents` | Limpa os eventos persistentes do transporte SPI (W1C). |
| `Rv32WifiUartClearErrors` | Limpa as flags de estouro de recepção e de descarte de transmissão da UART (W1C). |

## 7. Escopo

Este driver expõe a interface de transporte e de controle do NINA, e não uma pilha de protocolo de comandos AT, WiFiNINA ou TCP/IP.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
