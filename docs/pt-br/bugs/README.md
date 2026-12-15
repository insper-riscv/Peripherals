# Bugs encontrados nos periféricos

🌐 [Português](README.md) · [English](../../en/bugs/README.md)

O GPIO e o TIMER vieram de `insper-riscv/RV32` (`src/GPIO`, `src/timer`).
Até a mudança para este repositório eles só tinham sido compilados pelo Quartus.
Não existia testbench e nenhum top de SoC funcional os instanciava (o único top
que o fazia, o `L2IP` obsoleto, não compila com o core atual). Simular os dois
com o GHDL pela primeira vez e escrever os primeiros testes de entidade revelou
os bugs abaixo. Cada documento traz o sintoma, a causa no código, a correção e
os testes que a detectam.

## 1. Bugs

| Documento | Onde | Efeito |
| :--- | :--- | :--- |
| [GPIO_READ_MAP_SHIFTED.md](GPIO_READ_MAP_SHIFTED.md) | `src/GPIO/soc/gpio_group.vhd` | a leitura do status, da máscara, da máscara de subida ou da máscara de descida da interrupção devolvia o registrador seguinte |
| [READ_TO_CLEAR_RACE.md](READ_TO_CLEAR_RACE.md) | `src/GPIO/soc/gpio_cell.vhd`, `src/timer/soc/timer.vhd` | um status que se limpa na leitura sumia enquanto era lido |
| [TIMER_OVERFLOW_READBACK_LEVEL.md](TIMER_OVERFLOW_READBACK_LEVEL.md) | `src/timer/soc/timer.vhd` | o registrador de overflow devolvia o nível instantâneo, não o status travado |
| [JTAG_UART_RESPOSTA_PERDIDA.md](JTAG_UART_RESPOSTA_PERDIDA.md) | UART sobre JTAG | bytes perdidos ou repetidos, e um comando de antes do reset executado depois dele |

As correções do GPIO e do TIMER estão em um único commit (`a206414`, "Fix the read-to-clear
statuses and the GPIO read map; add the entity tests"), exceto a mudança de
compatibilidade com o GHDL, o que facilita revisá-las ou revertê-las. Nenhum
código deste projeto usava os registradores afetados. O único software que tocou
um GPIO (`L2IP/sw/src/gpio.c`) escrevia os registradores de direção, de set e de
clear e lia os pinos, nenhum dos afetados.

## 2. Não é um bug, mas apareceu no mesmo dia (GHDL e atuais do port map)

Os fontes usavam expressões de sinais como atuais do port map, por exemplo
`enable => wr_signals(1) OR (wr_signals(2) AND data_in)` ou
`source_1 => (0 => data_in)`. O Quartus aceita isso, mas o GHDL (modos VHDL-93 e
2008) exige ali um nome ou uma expressão globalmente estática e para com
`actual expression must be globally static`. `GPIO_CELL`, `TIMER` e
`CLOCK_PRESCALER` agora calculam essas expressões em sinais intermediários e
mapeiam os sinais, e a lógica não mudou (commit `56f524b`).

## 3. Como as correções foram verificadas

Com as correções, os testes passam. Reverter uma correção por vez faz falhar
exatamente estes.

| Correção revertida | Testes que falham |
| :--- | :--- |
| Mapa de leitura do GPIO | em `GPIO.gpio`, `test_registers_read_back_what_was_written`, `test_rising_edge_interrupt_is_cleared_by_reading_the_status`, `test_falling_edge_interrupt`, `test_an_edge_that_is_not_enabled_raises_nothing` |
| Corrida do read-to-clear | em `GPIO.gpio`, `test_rising_edge_interrupt_is_cleared_by_reading_the_status`, `test_falling_edge_interrupt`, `test_masked_pin_raises_nothing`; em `TIMER.timer`, `test_overflow_is_a_sticky_status_cleared_by_reading_it` |
| Leitura do overflow do TIMER | em `TIMER.timer`, `test_overflow_is_a_sticky_status_cleared_by_reading_it` |

Os dois testes de interrupção do GPIO falham por qualquer um dos dois primeiros
bugs, porque o status é inalcançável no endereço errado e já sumiu no certo.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
