# Componentes de trace

🌐 [Português](trace.md) · [English](../../en/trace/trace.md)

## 1. Função no SoC

O trace registra o caminho que o programa executou. O codificador, no Core, produz pacotes da E-Trace ou mensagens da N-Trace; os blocos desta pasta juntam, guardam e entregam esse fluxo. Os registradores seguem a *RISC-V Trace Control Interface* 1.0, e o software e o Debug Module os leem e escrevem como qualquer periférico.

| Entidade | Papel | `trImpl` |
| :--- | :--- | :--- |
| `trace_ram_sink` | Guarda o fluxo numa RAM própria, circular | tipo 9 |
| `trace_funnel` | Junta o fluxo de várias fontes | tipo 8 |
| `trace_pib` | Leva o fluxo aos pinos | tipo A |
| `trace_atb_bridge` | Leva o fluxo ao barramento de trace da Arm | tipo E |

Três blocos internos são repartidos: `trace_gate` liga e desliga o fluxo só entre dois pacotes, `trace_sync_insert` insere as sequências de sincronização da E-Trace, e `trace_pib_fifo` com `trace_pib_serializer` formam o caminho dos pinos.

## 2. Fluxo entre os blocos

O fluxo é o `trace_stream_t` de Common-Components: até 4 bytes por transferência, o primeiro nos bits baixos, com `last` na última de cada pacote e um `ready` no sentido contrário. Um componente desligado consome e descarta pacotes inteiros, sem segurar o produtor.

## 3. Registradores

Cada componente ocupa um bloco de 4 KiB de registradores de 32 bits. As portas são `i_address` (índice da palavra, 10 bits), `i_data_in`, `i_write` e `o_data_out`; o destino em RAM tem também `i_read`, porque a leitura de `trRamData` avança o ponteiro. Com o bit de ativação em 0 só ele pode ser escrito.

### 3.1. Destino em RAM

| Deslocamento | Registrador | Comportamento |
| :--- | :--- | :--- |
| `0x000` | `trRamControl` | ativo (0), habilitado (1), vazio (3), parar na volta (8), intervalo de sincronização (14:12) |
| `0x004` | `trRamImpl` | versão 1.0, só SRAM própria |
| `0x010` | `trRamStartLow` | sempre zero |
| `0x018` | `trRamLimitLow` | tamanho da RAM menos 4 |
| `0x020` | `trRamWPLow` | próxima palavra a escrever; o bit 0 diz que o ponteiro deu a volta |
| `0x028` | `trRamRPLow` | palavra visível em `trRamData` |
| `0x040` | `trRamData` | lê a palavra e avança o ponteiro de leitura |

O tamanho vem de `buffer_bytes`, por padrão `DBG_TRACE_RAM_KB`. Ao desligar o destino, a palavra incompleta é completada com o byte de ociosidade do protocolo. Na E-Trace o intervalo de sincronização é de $2^{8+n}$ bytes, com $n$ de 1 a 7, e não aceita zero: o decodificador precisa das sequências depois que o ponteiro dá a volta.

### 3.2. Funil

`trFunnelControl` (`0x000`) e `trFunnelDisInput` (`0x008`). A escolha é circular e troca de fonte só no fim de um pacote, então os pacotes de fontes diferentes não se misturam. A fonte é identificada pelo `srcID` de cada pacote, escrito pelo codificador.

### 3.3. PIB

| Campo de `trPibControl` | Bits | Significado |
| :--- | :--- | :--- |
| `trPibMode` | 7:4 | 4 SWT Manchester, 5 SWT UART, 8 a 12 relógio e 1, 2, 4, 8 ou 16 pinos |
| `trPibClkCenter` | 8 | borda de `TRC_CLK` no meio do bit, com metade da taxa |
| `trPibCalibrate` | 9 | repete o padrão de calibração sem consumir o fluxo |
| `trPibAsyncFreq` | 14:12 | intervalo das sequências de sincronização |
| `trPibDivider` | 31:16 | tempo base igual ao clock dividido por este valor mais um |

O generic `pib_width` (padrão `DBG_TRACE_PIB_WIDTH`) é o número de pinos de dados da plataforma. Os modos que não cabem nele são recusados. Com `pib_width` zero existe só o pino serial.

Um pacote só começa a sair depois de chegar inteiro à fila, de 16 transferências, para que os pinos nunca parem no meio dele. No paralelo da E-Trace, um `null.alignment` antecede o pacote que vem depois de ociosidade. Com 16 pinos, um pacote de tamanho ímpar é completado com um byte de ociosidade.

### 3.4. Ponte ATB

`trAtbBridgeControl` tem o identificador em 14:8, que recusa os valores reservados. `trAtbBridgeImpl` tem o intervalo de sincronização em 14:12. O `ATCLK` é o clock do módulo.

## 4. Limites

Não há unidade de tempo no funil, destino em memória do sistema (`SMEM`) nem domínio de clock separado para os pinos ou para o ATB: todos usam o clock do módulo.

## 5. Verificação

Os testes são cocotb em `tests/python/unittests/trace`.

| Entrada de `tests.json` | O que cobre |
| :--- | :--- |
| `TraceGate`, `TraceSyncInsert`, `TracePibFifo` | Fronteira de pacote, intervalo das sequências e pacote inteiro na fila |
| `TraceRamSink`, `TraceRamSinkNtrace` | Registradores, conteúdo, volta, parada na volta e enchimento |
| `TraceFunnel` | Duas fontes separadas pela identificação, entrada desligada |
| `TraceAtbBridge` | Identificador, contrapressão, sincronização e `AFREADY` |
| `TracePib`, `TracePibWide`, `TracePibNtrace` | Sonda simulada nos pinos em cada modo, calibração e modos aceitos |
| `TracePibSerializer` | Tempo base, modo desligado e ocupação |

Os componentes não têm prova formal.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
