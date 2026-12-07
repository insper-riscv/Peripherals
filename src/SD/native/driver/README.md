# Driver SD

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-sd-sys` e uma API segura `no_std` em `rust/insper-riscv-sd`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32SdNew(instance)` ou `Sd::instance(instance)`; `Sd::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/SD`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/SD/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32SdCommandBusy` | Lê o estado atual do motor de comando e dados. |
| `Rv32SdDataBusy` | Lê o estado atual do motor de comando e dados. |
| `Rv32SdCommandDone` | Lê o estado atual do motor de comando e dados. |
| `Rv32SdDataDone` | Lê o estado atual do motor de comando e dados. |
| `Rv32SdCardBusy` | Lê o estado atual do motor de comando e dados. |
| `Rv32SdErrors` | Lê as flags persistentes de erro de comando e de dados. |
| `Rv32SdClearEvents` | Limpa somente as flags CMD_DONE e DATA_DONE (W1C). |
| `Rv32SdClearErrors` | Limpa somente as flags de erro de comando e de dados definidas (W1C). |
| `Rv32SdClockEnable` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `Rv32SdWideBus` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `Rv32SdCommandInterrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `Rv32SdDataInterrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `Rv32SdErrorInterrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `Rv32SdAbort` | Aborta o motor de comando e dados e libera as linhas. |
| `Rv32SdSetDivider` | Define o divisor do clock SD para a etapa de negociação atual. |
| `Rv32SdSetTimeout` | Define um limite de espera do hardware, validado, em clocks SD. |
| `Rv32SdCommand` | Envia um comando tipado; nenhuma suposição de sistema de arquivos ou de protocolo de cartão fica oculta. |
| `Rv32SdResponse0` | Lê esta palavra da última resposta. |
| `Rv32SdResponse1` | Lê esta palavra da última resposta. |
| `Rv32SdResponse2` | Lê esta palavra da última resposta. |
| `Rv32SdResponse3` | Lê esta palavra da última resposta. |
| `Rv32SdReadBuffer` | Acessa uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso. |
| `Rv32SdWriteBuffer` | Acessa uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso. |

## 7. Escopo

Este é um driver de controlador, e não uma sequência de inicialização de cartão SD nem um sistema de arquivos.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
