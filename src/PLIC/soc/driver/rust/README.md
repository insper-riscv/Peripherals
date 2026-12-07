# Driver Rust do PLIC

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

`insper-riscv-plic` oferece a API `Plic` `no_std`, sem endereços. `insper-riscv-plic-sys` compila e vincula a implementação irmã em C. Cada operação pública tem um exemplo de documentação Rust `no_run` que compila.

## 2. Configuração

Habilite `generate_drivers = true` em rv32.toml. A preparação do SDK copia os dois crates para vendor/PLIC/rust e adiciona a dependência de caminho automaticamente quando este periférico está habilitado no perfil de CPU e na plataforma selecionados. Larguras de hardware, backend de fila, prioridades e endereços são gerados e nunca são argumentos de construtor da aplicação. Sem configuração, os construtores retornam Error::Unavailable com segurança.

## 3. Concorrência e Segurança

A configuração ocorre somente em primeiro plano, então estes handles não são Send nem Sync e o acesso deve ser serializado com os tratadores de interrupção. Os orçamentos de polling são contagens, não tempo decorrido. Comandos de flash podem modificar dados armazenados, e os exemplos da documentação só compilam, sem executar.

## 4. Verificações

| Verificação | Comando |
| :--- | :--- |
| Testes unitários | `cargo test --workspace` |
| Testes de documentação | `cargo test --doc --workspace` |
| Build RV32I | `cargo build --workspace --release --target riscv32i-unknown-none-elf -j 2` |
| Build RV32IM | `cargo build --workspace --release --target riscv32im-unknown-none-elf -j 2` |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../../LICENSE).
