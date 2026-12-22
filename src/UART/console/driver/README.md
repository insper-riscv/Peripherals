# Drivers de console

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

Os drivers ficam em duas pastas. A pasta `c/` traz o driver C23 e o descritor `driver.yaml` que o SDK lê, e a pasta `rust/` traz as crates `insper-riscv-uart` (API segura) e `insper-riscv-uart-sys` (binding da implementação em C). O uso em Rust está no [README do driver Rust](rust/README.md).

## 2. Configuração da serial

`Rv32UartIrqConfigure`, `Rv32UartLineConfigure` e `Rv32UartFlowConfigure` (em Rust, `configure_interrupts`, `configure_line` e `configure_flow`) leem o `CONTROL`, trocam só os próprios campos e escrevem de volta, então uma chamada nunca apaga a configuração das outras. A linha cobre paridade, bits de parada e a interrupção por erro de quadro ou de paridade, e o fluxo cobre `FLOW_ENABLE` e o limiar de RTS. `Rv32UartClearErrors` limpa os quatro erros retidos, e `Status` traz `frame_error` e `parity_error` ao lado de `receive_overrun` e `transmit_dropped`. No backend JTAG a linha e o fluxo não têm efeito.

## 3. Veja também

O periférico, com os registradores e o comportamento, está em [docs/pt-br/UART/console.md](../../../../docs/pt-br/UART/console.md). A seleção dos drivers pela plataforma está em [DRIVERS.md](../../../../DRIVERS.md).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
