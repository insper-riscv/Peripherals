# Registro de Mudanças

🌐 [Português](CHANGELOG.md) · [English](CHANGELOG.en.md)

Este documento lista as mudanças de cada versão do `Peripherals`, da mais recente para a mais antiga. A versão vigente está em `pyproject.toml` e no `CITATION.cff`, e cada versão publicada recebe uma tag `vX.Y.Z` no commit que a fecha.

## 1. 0.21.0 (2026-12-21)

| Área | Mudança |
| :--- | :--- |
| Drivers | Driver da UART preserva a configuração de linha e limpa os quatro erros; `build.rs` e `rv32_mmio.h` compartilhados |
| RTL | Status de GPIO e timer em W1C sem perda de evento |
| Regras da organização | Rótulos `gen_`, linhas longas, `ClearEvents` com máscara e asserts de generics |
| Verificação | `cargo --locked`, `cargo deny`, análise dos shells de fabricante e testes aleatórios com semente registrada |
| Governança | `SECURITY.md`, `CODEOWNERS` e `CHANGELOG.md` |

## 2. 0.20.0 (2026-12-19)

| Área | Mudança |
| :--- | :--- |
| Depuração | Debug Module, DTM e JTAG |
| Trace | Destino em RAM, funil, PIB e ponte ATB |
| Common-Components | `src/common` na versão 0.10 |

## 3. 0.19.0 (2026-12-15)

| Área | Mudança |
| :--- | :--- |
| Nomenclatura | Generics, pinos de backend e pasta `timer` padronizados |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
