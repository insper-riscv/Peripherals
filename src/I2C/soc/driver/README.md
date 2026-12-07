# Driver I2C

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-i2c-sys` e uma API segura `no_std` em `rust/insper-riscv-i2c`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32I2cNew(instance)` ou `I2c::instance(instance)`; `I2c::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/I2C`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/I2C/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32I2cEnable` | Habilita o controlador I2C. |
| `Rv32I2cDoneInterrupt` | Habilita as interrupções de conclusão de comando. |
| `Rv32I2cErrorInterrupt` | Habilita as interrupções de NACK, arbitragem e rejeição. |
| `Rv32I2cAbort` | Aborta e libera o barramento; preserva as habilitações de interrupção. |
| `Rv32I2cBusy` | Indica se um comando está em execução. |
| `Rv32I2cBusActive` | Indica se uma transação continua aberta. |
| `Rv32I2cDone` | Indica se o último comando foi concluído. |
| `Rv32I2cNack` | Indica se o escravo deixou de confirmar (ACK). |
| `Rv32I2cArbitrationLost` | Indica se a arbitragem foi perdida. |
| `Rv32I2cRejected` | Indica se o hardware rejeitou um comando. |
| `Rv32I2cClearEvents` | Limpa somente os flags persistentes de conclusão e de erro (W1C). |
| `Rv32I2cSetDivider` | Configura um divisor de clock I2C já validado. |
| `Rv32I2cCommand` | Envia uma ação válida de barramento sem aguardar. |
| `Rv32I2cStartWrite` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cWriteByte` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cWriteStop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cReadAck` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cReadStop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cStop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `Rv32I2cReceivedByte` | Lê o byte do último comando de leitura concluído. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
