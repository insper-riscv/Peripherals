# Driver ADC

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-adc-sys` e uma API segura `no_std` em `rust/insper-riscv-adc`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32AdcNew(instance)` ou `Adc::instance(instance)`; `Adc::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/ADC`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/ADC/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32AdcChannelCount` | Número de canais deste backend de conversor. |
| `Rv32AdcBusy` | Indica se uma varredura de conversão está ativa. |
| `Rv32AdcDone` | Indica se uma varredura terminou desde o último reconhecimento. |
| `Rv32AdcContinuous` | Habilita ou interrompe as varreduras contínuas; uma conversão ativa termina normalmente. |
| `Rv32AdcEnableInterrupt` | Habilita a interrupção de fim de varredura específica do backend. |
| `Rv32AdcStart` | Inicia uma varredura sem esperar; hardware ocupado pode bloquear a requisição. |
| `Rv32AdcClearEvents` | Reconhece apenas os flags W1C de conclusão e erro definidos pelo backend. |
| `Rv32AdcReadChannel` | Lê um canal numerado; uma leitura no MAX10 consome os flags VALID e OVERRUN. |
| `Rv32AdcSetMask` | Seleciona os canais de varredura do MAX10 em repouso; conversores externos sempre varrem os oito. |
| `Rv32AdcSetPeriod` | Define o período da varredura contínua do MAX10 em repouso. |
| `Rv32AdcSetSerialDivider` | Define o divisor serial do ADC externo em repouso; indisponível no MAX10. |

## 7. Operações em Rust

| Método | Descrição |
| :--- | :--- |
| `Adc::channel` | Valida um canal lógico uma vez e empresta o conversor de origem. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
