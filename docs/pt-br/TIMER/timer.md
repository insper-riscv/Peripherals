# Temporizador e PWM (`timer`)

🌐 [Português](../../pt-br/TIMER/timer.md) · [English](../../en/TIMER/timer.md)

## 1. O que é

O `timer` é um contador de uso geral mapeado em memória. Um prescaler divide o clock, o contador avança até um valor de topo, e a passagem pelo topo grava um status de estouro que pode gerar uma interrupção. Um comparador do contador contra um ciclo de trabalho produz a saída PWM. O CLINT é um periférico à parte, com o seu próprio contador de 64 bits (veja [clint.md](../CLINT/clint.md)).

## 2. Interface

O endereço tem 3 bits de palavra, o que dá oito registradores de 32 bits.

| Item | Sentido | Função |
| :--- | :--- | :--- |
| `data_width` | generic, padrão 32 | Largura do barramento de dados e do contador |
| `i_clk`, `i_rst` | entrada | Clock e reset, ativo em 1 |
| `i_data_in`, `i_address` | entrada | Dado de escrita e endereço de palavra de 3 bits |
| `i_write`, `i_read` | entrada | Pulsos de escrita e de leitura |
| `o_data_out` | saída | Dado de leitura, combinacional no endereço |
| `o_irq` | saída | Pedido de interrupção, nível ativo em 1 |
| `o_pwm` | saída | Saída PWM, em alta impedância (`'Z'`) com o PWM desabilitado |

O registrador do prescaler é instanciado com 32 bits fixos, de modo que o bloco só elabora com `data_width` igual a 32.

## 3. Registradores

Os oito endereços têm registrador. O driver acessa cada palavra em deslocamentos de 4 bytes, e a janela tem 32 bytes.

| Palavra | Byte | Nome | Leitura | Escrita |
| ---: | ---: | :--- | :--- | :--- |
| 0 | `0x00` | `CONFIG` | Bits 3:0 da configuração | Grava os bits 3:0 |
| 1 | `0x04` | `COUNT` | Valor atual do contador | Carrega o contador |
| 2 | `0x08` | `RESET` | Valor atual do contador | Zera o contador (o dado é ignorado) |
| 3 | `0x0C` | `TOP` | Valor de topo | Grava o valor de topo |
| 4 | `0x10` | `DUTY` | Ciclo de trabalho | Grava o ciclo de trabalho |
| 5 | `0x14` | `OVF_STATUS` | Bit 0 com o status de estouro; a leitura o limpa | Ignorada |
| 6 | `0x18` | `PWM` | Bit 0 com o comparador do PWM | Ignorada |
| 7 | `0x1C` | `PRESCALER` | Valor do prescaler | Grava o prescaler |

| Bit de `CONFIG` | Nome | Significado |
| :--- | :--- | :--- |
| 0 | `START` | Liga a contagem |
| 1 | `MODE` | Zero reinicia o contador ao alcançar o topo, um o mantém no topo |
| 2 | `PWM_EN` | Habilita a saída `o_pwm` |
| 3 | `IRQ_MASK` | Habilita o pedido de interrupção por estouro |

| Registrador | Valor de reset |
| :--- | :--- |
| `CONFIG`, `COUNT`, `DUTY`, `PRESCALER`, `OVF_STATUS` | 0 |
| `TOP` | `0xFFFFFFFF` |

Os bits acima de 3 em `CONFIG` e acima de 0 em `OVF_STATUS` e `PWM` leem zero.

## 4. Contagem

O prescaler tem um contador interno que sobe até o valor de `PRESCALER` e volta a zero, e emite um tick de um ciclo a cada $P + 1$ ciclos de clock, onde $P$ é o valor de `PRESCALER`. Com $P = 0$ o tick vale 1 a cada ciclo.

O contador avança um a cada tick enquanto `START` vale 1. As demais regras valem a qualquer momento.

| Condição | Efeito no contador |
| :--- | :--- |
| Escrita em `COUNT` | Carrega o dado, mesmo com a contagem parada |
| Escrita em `RESET` | Zera o contador |
| Reset do sistema | Zera o contador |
| Contador maior ou igual a `TOP` com `MODE` em 0 | Volta a zero no ciclo seguinte |
| Contador maior ou igual a `TOP` com `MODE` em 1 | Fica no valor atual e para de avançar |

Com `MODE` em 0, `TOP` igual a 5 e `PRESCALER` em 0, o contador percorre 0, 1, 2, 3, 4, 5, 0, 1 e assim por diante. O valor de topo permanece um ciclo de clock, qualquer que seja o prescaler.

## 5. Estouro e interrupção

O estouro é a condição "contador maior ou igual a `TOP`". O status de estouro é um registrador de um bit que liga na borda de subida dessa condição e só desliga de duas formas, pela leitura de `OVF_STATUS` ou pelo reset do sistema. A leitura devolve o valor durante o ciclo de leitura, e a borda de clock que a encerra limpa o bit. Um estouro que chega exatamente nessa borda se perde, porque o clear vence o set.

$$
\mathtt{o\_irq} = \mathtt{IRQ\_MASK} \wedge \mathtt{OVF\_STATUS}
$$

A interrupção é um nível. Ela sobe no estouro com `IRQ_MASK` ligado, sobe também quando `IRQ_MASK` é ligado depois de um estouro pendente, e cai quando o software lê `OVF_STATUS`. Com `MODE` em 1 o contador fica no topo, o status não liga de novo depois da leitura e a interrupção não se repete.

## 6. PWM

O comparador vale 1 enquanto o contador está abaixo de `DUTY`.

$$
\mathtt{pwm} = (\mathtt{COUNT} < \mathtt{DUTY})
$$

A leitura de `PWM` devolve esse valor com o PWM habilitado ou não. O pino `o_pwm` é dirigido por ele só com `PWM_EN` em 1, e fica em alta impedância com `PWM_EN` em 0. O PWM se repete a cada volta do contador. Com `DUTY` em 0 a saída fica sempre em 0, e com `DUTY` maior que `TOP` fica sempre em 1.

## 7. Drivers

O driver C23 fica em `src/TIMER/soc/driver/c/`, com o descritor `driver.yaml` (janela de 32 bytes, instância `TIMER`), e o driver Rust em `src/TIMER/soc/driver/rust/` (veja o [README do driver Rust](../../../src/TIMER/soc/driver/rust/README.md)). O construtor `Rv32TimerNew` ou `Rv32TimerPlatformNew` não acessa o hardware.

| Operação em C | Método em Rust | Registrador |
| :--- | :--- | :--- |
| `Rv32TimerStart`, `Rv32TimerStop` | `start`, `stop` | `CONFIG`, bit 0 |
| `Rv32TimerOneShot` | `one_shot` | `CONFIG`, bit 1 |
| `Rv32TimerPwmEnable` | `enable_pwm` | `CONFIG`, bit 2 |
| `Rv32TimerIrqEnable` | `enable_interrupt` | `CONFIG`, bit 3 |
| `Rv32TimerLoad`, `Rv32TimerCount` | `load`, `count` | `COUNT` |
| `Rv32TimerReset` | `reset` | `RESET` |
| `Rv32TimerSetTop` | `set_top` | `TOP` |
| `Rv32TimerSetDuty` | `set_duty` | `DUTY` |
| `Rv32TimerOverflowReadClear` | `take_overflow` | `OVF_STATUS` |
| `Rv32TimerPwmRead` | `pwm_high` | `PWM` |
| `Rv32TimerSetDivider` | `set_divider` | `PRESCALER` |

`Rv32TimerSetDivider` recebe o divisor em ciclos e grava `ciclos - 1` em `PRESCALER`, e rejeita zero. O método `set_divider` recebe um `NonZeroU32`. As funções de configuração leem `CONFIG`, mudam o bit e o escrevem de volta, por isso a configuração deve ser serializada com os tratadores de interrupção.

## 8. Verificação

Os testes de entidade em `tests/python/unittests/TIMER/` cobrem o estado de reset, a escrita e a leitura de cada registrador, o contador parado, a volta a zero e a saturação no topo, a carga e o reset do contador, o prescaler, o PWM e a alta impedância do pino, o estouro que persiste até a leitura e a interrupção com a sua máscara. O decodificador, o prescaler, o detector de estouro e o comparador têm testes próprios.

A prova formal `formal/timer_props.sv` compara o bloco com um modelo dos registradores e do contador, em conjunto com as provas do prescaler, do detector de estouro e do comparador; o detalhe está em [formal.md](../formal/formal.md). Veja também [bugs](../bugs/README.md), com os defeitos do status de estouro encontrados na primeira simulação.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
