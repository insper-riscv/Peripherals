# Drivers de controlador de FLASH

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

Os drivers ficam em duas pastas. A pasta `c/` traz o driver C23 e o descritor `driver.yaml` que o SDK lê, e a pasta `rust/` traz as crates `insper-riscv-flash` (API segura) e `insper-riscv-flash-sys` (binding da implementação em C). O uso em Rust está no [README do driver Rust](rust/README.md).

## 2. Veja também

O periférico, com os registradores e o comportamento, está em [docs/pt-br/flash-controller/flash_controller.md](../../../../docs/pt-br/flash-controller/flash_controller.md). A seleção dos drivers pela plataforma está em [DRIVERS.md](../../../../DRIVERS.md).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
