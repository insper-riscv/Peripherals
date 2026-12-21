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
inst_irq_status : entity work.clearable_register
-- src/timer/soc/timer.vhd
inst_irq_status_reg : entity work.clearable_register
```

O `clearable_register` fica em Common-Components. Há duas consequências, ambas
aceitáveis. O `clear` global desses dois flip-flops também passa a ser síncrono
(um reset precisa de uma borda de clock, e os testbenches o seguram por três), e
um evento que chega exatamente na borda em que uma leitura limpa o status se
perde (o clear vence o set).

## 4. Testes

- `GPIO.gpio.test_rising_edge_interrupt_is_cleared_by_reading_the_status`
  e `test_falling_edge_interrupt` verificam que a leitura devolve o pino pendente,
  que a linha de interrupção fica baixa depois e que uma segunda leitura devolve 0.
- `GPIO.gpio.test_masked_pin_raises_nothing` verifica que a leitura do status
  devolve só o pino não mascarado.
- `timer.timer.test_overflow_is_a_sticky_status_cleared_by_reading_it` e
  `test_interrupt_needs_the_mask_and_is_cleared_by_reading` verificam
  que a leitura devolve 1, o limpa e derruba a interrupção.

Reverter apenas esta correção faz os três primeiros testes e o teste de status
persistente do TIMER falharem.

## 5. Limpeza W1C com prioridade de evento

O `clearable_register` dá prioridade ao clear sobre o set, então a correção da
seção 3 ainda perdia o evento que caía na borda da leitura. Os dois status
passaram a ser W1C, como o restante dos periféricos: a escrita de 1 no bit
(`IRQ_STAT` no GPIO e bit 0 de `OVF_STATUS` no TIMER) o limpa, a leitura não tem
efeito colateral, e o próximo valor do registrador é `evento OU (status E NÃO
limpeza)`, de modo que o evento vence a limpeza do mesmo ciclo. Os drivers
`Rv32GpioIrqReadClear` e `Rv32TimerOverflowReadClear` leem o status e escrevem de
volta só o que leram.

Os testes `GPIO.gpio_cell.test_clear_writes_only_with_the_data_bit_set` e
`test_event_in_the_clear_cycle_is_not_lost`, `GPIO.gpio.test_status_is_write_one_to_clear_and_a_read_keeps_it`
e `timer.timer.test_overflow_status_is_write_one_to_clear` falham no RTL anterior.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
