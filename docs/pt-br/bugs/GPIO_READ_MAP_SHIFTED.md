# GPIO: o mapa de leitura estava deslocado em um registrador

## 1. Sintoma

A leitura dos registradores de interrupção do GPIO devolvia o registrador errado.

| Endereço lido | Deveria devolver | Devolvia |
| :--- | :--- | :--- |
| 5 (`IRQ_MASK`) | máscara de interrupção | máscara de subida |
| 6 (`RISE_MASK`) | máscara de subida | máscara de descida |
| 7 (`FALL_MASK`) | máscara de descida | status da interrupção |
| 8 (`IRQ_STAT`) | status da interrupção | máscara de interrupção |

Assim, o status não podia ser lido no seu próprio endereço. O software que lia o
endereço 8 para saber se havia interrupção pendente recebia a máscara que
acabara de configurar. A direção (0), a saída (1 a 4) e os pinos (9) não eram
afetados.

## 2. Causa

`GPIO_OPERATION_DECODER` decide qual registrador uma leitura seleciona (`rd_sel`).

```vhdl
"000" when ADDR_DIR,
"001" when ADDR_OUT_LOAD / ADDR_OUT_SET / ADDR_OUT_CLR / ADDR_OUT_TGL,
"010" when ADDR_PINS,
"011" when ADDR_IRQ_STAT,
"100" when ADDR_IRQ_MASK,
"101" when ADDR_RISE_MASK,
"110" when ADDR_FALL_MASK,
```

O `GPIO` entrega esses valores de seletor a uma `mux_tree`, cuja entrada `N - 1`
é escolhida por `rd_sel = N - 1`. As fontes estavam ligadas nesta ordem.

```vhdl
source_4 => irq_mask,        -- selected by 011, but 011 is IRQ_STAT
source_5 => irq_rise_mask,   -- selected by 100, but 100 is IRQ_MASK
source_6 => irq_fall_mask,   -- selected by 101, but 101 is RISE_MASK
source_7 => irq_status,      -- selected by 110, but 110 is FALL_MASK
```

O decodificador lista o status antes das máscaras, e o mux listava as máscaras
antes do status. A tabela do decodificador, os seus comentários e a ordem dos
registradores na documentação concordam entre si, então o lado errado era a
ligação do mux.

## 3. Correção

Em `src/GPIO/soc/gpio.vhd`, as fontes do mux seguem o decodificador.

```vhdl
source_4 => irq_status,
source_5 => irq_mask,
source_6 => irq_rise_mask,
source_7 => irq_fall_mask,
```

## 4. Testes

- `GPIO.gpio.test_registers_read_back_what_was_written` escreve valores distintos
  na direção, na saída e nas três máscaras, e lê cada um no seu próprio endereço.
- `GPIO.gpio.test_rising_edge_interrupt_is_read_and_cleared_by_reading_the_status`,
  `test_falling_edge_interrupt` e `test_an_edge_that_is_not_enabled_raises_nothing`
  leem o pino pendente no endereço 8.
- `GPIO.gpio_operation_decoder.test_read_select` fixa o lado do decodificador do
  contrato (endereço para `rd_sel`), então uma mudança em qualquer um dos lados
  quebra um teste.

Reverter apenas esta correção faz os quatro testes de GPIO acima falharem.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
