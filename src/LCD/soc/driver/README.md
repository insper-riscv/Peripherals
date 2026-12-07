# Driver LCD

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-lcd-sys` e uma API segura `no_std` em `rust/insper-riscv-lcd`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32LcdNew(instance)` ou `Lcd::instance(instance)`; `Lcd::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/LCD`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/LCD/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32LcdBusy` | Indica se a inicialização ou uma operação de LCD enfileirada está ativa. |
| `Rv32LcdInitializing` | Indica se a inicialização do hardware está ativa. |
| `Rv32LcdQueueLevel` | Comandos e bytes de dados enfileirados. |
| `Rv32LcdEmptyInterrupt` | Habilita as interrupções de fila vazia. |
| `Rv32LcdBusyPolling` | Usa a linha busy do LCD quando este backend a oferece. |
| `Rv32LcdPower` | Controla a saída de alimentação do LCD. |
| `Rv32LcdBacklight` | Controla a saída de backlight do LCD. |
| `Rv32LcdClearErrors` | Limpa somente os flags de escrita descartada e de timeout (W1C). |
| `Rv32LcdTryCommand` | Enfileira um comando do controlador sem aguardar. |
| `Rv32LcdTryWrite` | Enfileira um caractere sem aguardar. |
| `Rv32LcdClear` | Enfileira a limpeza do display; o hardware fornece o atraso de execução necessário. |
| `Rv32LcdCursor` | Enfileira uma posição validada para o display de 16 por 2. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
