# Driver IR

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-ir-sys` e uma API segura `no_std` em `rust/insper-riscv-ir`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32IrNew(instance)` ou `Ir::instance(instance)`; `Ir::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/IR`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/IR/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32IrEnable` | Habilita a recepção sem descartar os quadros pendentes. |
| `Rv32IrFrameInterrupt` | Habilita as interrupções de quadro disponível. |
| `Rv32IrErrorInterrupt` | Habilita as interrupções de quadro malformado e de overflow. |
| `Rv32IrExtendedAddresses` | Aceita endereços NEC estendidos de 16 bits. |
| `Rv32IrRawInterrupt` | Habilita as interrupções de medição de temporização bruta. |
| `Rv32IrFlush` | Descarta os quadros enfileirados sem alterar as habilitações. |
| `Rv32IrReady` | Indica se há um quadro NEC completo na fila. |
| `Rv32IrClearEvents` | Limpa somente os flags de erro de quadro, de overflow e de nova medição bruta escolhidos pela máscara `events` (W1C). |
| `Rv32IrTryRead` | Retira um quadro NEC empacotado; devolve falso se a FIFO está vazia. |
| `Rv32IrRawMarkCycles` | Duração da marca infravermelha mais recente. |
| `Rv32IrRawSpaceCycles` | Duração do espaço infravermelho mais recente. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
