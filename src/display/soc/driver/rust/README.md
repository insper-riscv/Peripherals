# Driver Rust DISPLAY

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

O `insper-riscv-display` oferece a API `Display`, `no_std` e sem endereços. O `insper-riscv-display-sys` compila e faz o binding da implementação em C vizinha. Cada operação pública tem um exemplo de documentação Rust `no_run` que compila.

## 2. Integração com o SDK

Habilite `generate_drivers = true` em `rv32.toml`. A configuração do SDK copia os dois crates para `vendor/DISPLAY/rust` e adiciona a dependência por caminho automaticamente quando este periférico está habilitado no perfil de CPU e na plataforma selecionados. Larguras de hardware, backend de fila, prioridades e endereços são gerados, nunca argumentos de construtor da aplicação. Sem configuração, os construtores retornam `Error::Unavailable` com segurança.

## 3. Restrições

A configuração ocorre apenas em primeiro plano, portanto os handles não são `Send` nem `Sync` e o acesso deve ser serializado com os tratadores de interrupção. Os orçamentos de polling são contagens, não tempo decorrido. Comandos de flash podem modificar dados armazenados, portanto os exemplos da documentação apenas compilam.

## 4. Verificação

Execute `cargo test --workspace` e `cargo test --doc --workspace`, e compile para `riscv32i-unknown-none-elf` e `riscv32im-unknown-none-elf` com `-j 2`.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../../LICENSE).
