# Política de Segurança

🌐 [Português](SECURITY.md) · [English](SECURITY.en.md)

Este documento define como relatar uma vulnerabilidade no `Peripherals` e o que esperar do tratamento.

## 1. Versões Atendidas

| Versão | Atendida |
| :--- | :--- |
| Última versão publicada (`main`) | Sim |
| Versões anteriores | Não |

## 2. Como Relatar

1. Abra um [relato privado de vulnerabilidade](https://github.com/insper-riscv/Peripherals/security/advisories/new) na aba Security do repositório.
2. Descreva o periférico ou driver afetado, o commit, os passos para reproduzir e o impacto.
3. Não abra issue pública nem pull request com a falha antes da correção.

## 3. Tratamento

| Etapa | Prazo alvo |
| :--- | :--- |
| Confirmação do recebimento | 5 dias úteis |
| Avaliação e resposta inicial | 15 dias úteis |
| Correção ou plano de mitigação | Combinado com quem relatou |

O escopo cobre o RTL em VHDL, os drivers em C e em Rust e os fluxos de verificação do repositório. Falhas em `src/common` são tratadas no repositório `Common-Components`.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
