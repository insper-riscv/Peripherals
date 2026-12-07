# Driver SD

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-sd-sys` e uma API segura `no_std` em `rust/insper-riscv-sd`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_sd_new(instance)` ou `Sd::instance(instance)`; `Sd::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/SD`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/SD/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_sd_command_busy` | Lê o estado atual do motor de comando e dados. |
| `rv32_sd_data_busy` | Lê o estado atual do motor de comando e dados. |
| `rv32_sd_command_done` | Lê o estado atual do motor de comando e dados. |
| `rv32_sd_data_done` | Lê o estado atual do motor de comando e dados. |
| `rv32_sd_card_busy` | Lê o estado atual do motor de comando e dados. |
| `rv32_sd_errors` | Lê as flags persistentes de erro de comando e de dados. |
| `rv32_sd_clear_events` | Limpa somente as flags CMD_DONE e DATA_DONE (W1C). |
| `rv32_sd_clear_errors` | Limpa somente as flags de erro de comando e de dados definidas (W1C). |
| `rv32_sd_clock_enable` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `rv32_sd_wide_bus` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `rv32_sd_command_interrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `rv32_sd_data_interrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `rv32_sd_error_interrupt` | Configura esta opção do controlador SD; a negociação com o cartão é separada. |
| `rv32_sd_abort` | Aborta o motor de comando e dados e libera as linhas. |
| `rv32_sd_set_divider` | Define o divisor do clock SD para a etapa de negociação atual. |
| `rv32_sd_set_timeout` | Define um limite de espera do hardware, validado, em clocks SD. |
| `rv32_sd_command` | Envia um comando tipado; nenhuma suposição de sistema de arquivos ou de protocolo de cartão fica oculta. |
| `rv32_sd_response0` | Lê esta palavra da última resposta. |
| `rv32_sd_response1` | Lê esta palavra da última resposta. |
| `rv32_sd_response2` | Lê esta palavra da última resposta. |
| `rv32_sd_response3` | Lê esta palavra da última resposta. |
| `rv32_sd_read_buffer` | Acessa uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso. |
| `rv32_sd_write_buffer` | Acessa uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso. |

## 7. Escopo

Este é um driver de controlador, e não uma sequência de inicialização de cartão SD nem um sistema de arquivos.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
