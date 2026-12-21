# Driver SPI

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-spi-sys` e uma API segura `no_std` em `rust/insper-riscv-spi`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32SpiNew(instance)` ou `Spi::instance(instance)`; `Spi::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/SPI`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/SPI/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32SpiBusy` | Indica se ainda há transferências enfileiradas ou ativas. |
| `Rv32SpiTxReady` | Indica se a fila de transmissão aceita outra palavra. |
| `Rv32SpiRxReady` | Indica se a fila de recepção contém dados. |
| `Rv32SpiReceiveLevel` | Ocupação da fila de recepção. |
| `Rv32SpiTransmitLevel` | Ocupação da fila de transmissão. |
| `Rv32SpiTryRead` | Retira uma palavra recebida ou retorna sem dados. |
| `Rv32SpiTryWrite` | Enfileira uma palavra sem esperar. |
| `Rv32SpiTryListen` | Gera o clock de uma palavra liberando o MOSI. |
| `Rv32SpiClearEvents` | Limpa somente os eventos DONE, RX_OVERRUN e TX_DROPPED escolhidos pela máscara `events` (W1C). |
| `Rv32SpiSetDivider` | Define o divisor de meio clock do hardware. |
| `Rv32SpiReceiveInterrupt` | Habilita esta fonte de interrupção; o roteamento de interrupções da CPU é separado. |
| `Rv32SpiEmptyInterrupt` | Habilita esta fonte de interrupção; o roteamento de interrupções da CPU é separado. |
| `Rv32SpiDoneInterrupt` | Habilita esta fonte de interrupção; o roteamento de interrupções da CPU é separado. |
| `Rv32SpiErrorInterrupt` | Habilita esta fonte de interrupção; o roteamento de interrupções da CPU é separado. |
| `Rv32SpiConfigure` | Configura modo e largura com o dispositivo ocioso; preserva o chip select e as máscaras de IRQ. |
| `Rv32SpiSelect` | Seleciona uma linha de chip-select numerada com o dispositivo ocioso. |

## 7. Escopo

Este é um driver de controlador apenas para o transporte do mestre SPI.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
