# Driver I2C

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-i2c-sys` e uma API segura `no_std` em `rust/insper-riscv-i2c`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_i2c_new(instance)` ou `I2c::instance(instance)`; `I2c::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/I2C`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/I2C/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_i2c_enable` | Habilita o controlador I2C. |
| `rv32_i2c_done_interrupt` | Habilita as interrupções de conclusão de comando. |
| `rv32_i2c_error_interrupt` | Habilita as interrupções de NACK, arbitragem e rejeição. |
| `rv32_i2c_abort` | Aborta e libera o barramento; preserva as habilitações de interrupção. |
| `rv32_i2c_busy` | Indica se um comando está em execução. |
| `rv32_i2c_bus_active` | Indica se uma transação continua aberta. |
| `rv32_i2c_done` | Indica se o último comando foi concluído. |
| `rv32_i2c_nack` | Indica se o escravo deixou de confirmar (ACK). |
| `rv32_i2c_arbitration_lost` | Indica se a arbitragem foi perdida. |
| `rv32_i2c_rejected` | Indica se o hardware rejeitou um comando. |
| `rv32_i2c_clear_events` | Limpa somente os flags persistentes de conclusão e de erro (W1C). |
| `rv32_i2c_set_divider` | Configura um divisor de clock I2C já validado. |
| `rv32_i2c_command` | Envia uma ação válida de barramento sem aguardar. |
| `rv32_i2c_start_write` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_write_byte` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_write_stop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_read_ack` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_read_stop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_stop` | Enfileira esta ação de barramento I2C; estado desabilitado, ocupado ou de barramento fechado pode bloqueá-la. |
| `rv32_i2c_received_byte` | Lê o byte do último comando de leitura concluído. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
