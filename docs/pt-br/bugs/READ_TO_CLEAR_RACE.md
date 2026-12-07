# GPIO e TIMER: um status que se limpa na leitura sumia enquanto era lido

## 1. Sintoma

Dois registradores são documentados como read-to-clear, o status de interrupção
do GPIO (endereço 8) e o status de overflow do TIMER (endereço 5). A leitura
devolvia 0 mesmo quando o evento tinha ocorrido, e a linha de interrupção caía
assim que a leitura começava. O software nunca via o bit pendente que deveria
reconhecer.

## 2. Causa

Os decodificadores levantam um strobe de clear enquanto a leitura está em curso.

```vhdl
-- GPIO_OPERATION_DECODER
wr_en(IRQ_CLR_I) <= read when address = ADDR_IRQ_STAT else '0';
-- TIMER_OPERATION_DECODER
wr_en(WR_OVF_CLR_I) <= read when address = ADDR_OVF_STATUS else '0';
```

O flip-flop do status usava `FlipFlop`, cujo clear é **assíncrono**.

```vhdl
process(clock, clear)
begin
  if clear = '1' then
    destination <= '0';
  elsif rising_edge(clock) then ...
```

Com `read` ativo, o clear agia de imediato, então `data_out`, um multiplexador
combinacional sobre o registrador, mostrava 0 durante todo o ciclo da leitura. Um
mestre de barramento amostra `data_out` na borda de clock ao fim desse ciclo e
sempre via o valor já limpo.

## 3. Correção

Os flip-flops de status usam `clearable_register`, cujo clear é **síncrono**, de
modo que a leitura devolve o status durante o ciclo e a borda de clock que a
encerra o limpa.

```vhdl
-- src/GPIO/soc/gpio_cell.vhd
U_IRQ_STATUS : entity work.clearable_register
-- src/TIMER/soc/timer.vhd
U_IRQ_STATUS_REG : entity work.clearable_register
```

O `clearable_register` fica em Common-Components. Há duas consequências, ambas
aceitáveis. O `clear` global desses dois flip-flops também passa a ser síncrono
(um reset precisa de uma borda de clock, e os testbenches o seguram por três), e
um evento que chega exatamente na borda em que uma leitura limpa o status se
perde (o clear vence o set).

## 4. Testes

- `GPIO.gpio.test_rising_edge_interrupt_is_read_and_cleared_by_reading_the_status`
  e `test_falling_edge_interrupt` verificam que a leitura devolve o pino pendente,
  que a linha de interrupção fica baixa depois e que uma segunda leitura devolve 0.
- `GPIO.gpio.test_masked_pin_raises_nothing` verifica que a leitura do status
  devolve só o pino não mascarado.
- `TIMER.timer.test_overflow_is_a_sticky_status_cleared_by_reading_it` e
  `test_interrupt_needs_the_mask_and_is_cleared_by_reading_the_status` verificam
  que a leitura devolve 1, o limpa e derruba a interrupção.

Reverter apenas esta correção faz os três primeiros testes e o teste de status
persistente do TIMER falharem.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
