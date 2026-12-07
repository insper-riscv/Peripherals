# Driver Rust de TIMER

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

O `insper-riscv-timer` fornece a API `Timer`, `no_std` e sem endereços. O `insper-riscv-timer-sys` compila e faz o binding da implementação em C vizinha. Cada operação pública tem um exemplo de documentação Rust `no_run` que compila.

## 2. Integração com o SDK

Habilite `generate_drivers = true` em `rv32.toml`. A configuração do SDK copia os dois crates para `vendor/TIMER/rust` e adiciona a dependência por caminho automaticamente quando este periférico está habilitado no perfil de CPU e na plataforma selecionados. Larguras de hardware, backend de filas, prioridades e endereços são gerados e nunca são argumentos de construtor da aplicação. Sem configuração, os construtores retornam `Error::Unavailable` com segurança.

## 3. Restrições de Uso

A configuração é somente de primeiro plano, portanto esses handles não são `Send` nem `Sync`; serialize o acesso com os tratadores de interrupção. Os orçamentos de polling são contagens, não tempo decorrido. Comandos de flash podem modificar dados armazenados, portanto os exemplos da documentação apenas compilam.

## 4. Verificação

Execute os testes e compile para os dois alvos RV32 com dois jobs paralelos.

```bash
cargo test --workspace
cargo test --doc --workspace
cargo build -j 2 --target riscv32i-unknown-none-elf
cargo build -j 2 --target riscv32im-unknown-none-elf
```

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../../LICENSE).
