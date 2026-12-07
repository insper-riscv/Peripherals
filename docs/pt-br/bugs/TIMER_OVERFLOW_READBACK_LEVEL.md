# TIMER: o registrador de overflow devolvia o nível instantâneo

## 1. Sintoma

A leitura do registrador de overflow do TIMER (endereço 5, "status de overflow,
limpa ao ler") devolvia a comparação instantânea `counter >= TOP`, não o status
que o evento de overflow tinha travado. No modo wrap essa comparação é verdadeira
por um único ciclo (o contador é zerado na borda seguinte), então o software que
consultava o registrador quase nunca via 1, embora o status de interrupção
tivesse sido ativado.

## 2. Causa

O status travado existe e comanda a linha de interrupção.

```vhdl
U_IRQ_STATUS_REG : entity WORK.FlipFlop     -- set by overflow_pulse, cleared by the read
   ...  destination => overflow_status
```

Mas a leitura de volta concatenava o nível bruto.

```vhdl
overflow_readback <= (31 downto 1 => '0') & overflow;  -- "Concatenate the overflow status"
```

Aqui `overflow` é a saída de `COUNTER_OVERFLOW` (`counter >= TOP`). O comentário,
o nome que o decodificador dá ao registrador (`ADDR_OVF_STATUS`, "Read-to-clear
overflow status") e a ligação de limpeza na leitura descrevem todos o status
travado.

## 3. Correção

Em `src/TIMER/soc/timer.vhd`.

```vhdl
overflow_readback <= (31 downto 1 => '0') & overflow_status;
```

Junto com a correção de [READ_TO_CLEAR_RACE.md](READ_TO_CLEAR_RACE.md), uma
leitura devolve o overflow pendente e o limpa.

## 4. Testes

- `TIMER.timer.test_overflow_is_a_sticky_status_cleared_by_reading_it` verifica
  que, no modo saturate, o contador chega a `TOP` e permanece; vários ciclos
  depois o registrador ainda lê 1, e uma segunda leitura devolve 0 (o evento de
  overflow aconteceu uma vez).

Reverter apenas esta correção faz esse teste falhar.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
