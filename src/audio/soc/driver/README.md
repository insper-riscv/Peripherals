# Driver AUDIO

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-audio-sys` e uma API segura `no_std` em `rust/insper-riscv-audio`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32AudioNew(instance)` ou `Audio::instance(instance)`; `Audio::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/AUDIO`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/AUDIO/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32AudioPlayback` | Habilita a reprodução; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioRecording` | Habilita a gravação; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioTransmitInterrupt` | Habilita a interrupção de transmissão; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioReceiveInterrupt` | Habilita a interrupção de recepção; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioErrorInterrupt` | Habilita a interrupção de erro; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioClocks` | Habilita os clocks de áudio; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioTone` | Habilita o gerador de tom; a configuração do codec e a política de clock permanecem explícitas. |
| `Rv32AudioTxReady` | Indica se a fila de reprodução pode aceitar uma amostra. |
| `Rv32AudioRxReady` | Indica se a fila de gravação contém uma amostra. |
| `Rv32AudioTryWrite` | Enfileira uma amostra com sinal; esquerda e direita se alternam. |
| `Rv32AudioTryRead` | Retira uma amostra com extensão de sinal da fila de gravação. |
| `Rv32AudioClearErrors` | Limpa apenas o underflow de reprodução, o overflow de gravação e a escrita descartada. |
| `Rv32AudioPlaybackDepth` | Lê a capacidade de reprodução informada pelo hardware. |
| `Rv32AudioRecordingDepth` | Lê a capacidade de gravação informada pelo hardware. |
| `Rv32AudioSetXckStep` | Configura o acumulador do clock mestre com os clocks desabilitados. |
| `Rv32AudioSetXckModulus` | Configura o acumulador do clock mestre com os clocks desabilitados. |
| `Rv32AudioSetBitDivider` | Configura o divisor de bit com a reprodução e os clocks parados. |
| `Rv32AudioSetSlotBits` | Configura a largura do slot com a reprodução e os clocks parados. |
| `Rv32AudioSetToneHalfPeriod` | Configura o meio período do tom com a reprodução e os clocks parados. |
| `Rv32AudioSetToneAmplitude` | Configura a amplitude do tom com a reprodução e os clocks parados. |
| `Rv32AudioSetSampleWidth` | Seleciona uma largura de amostra tipada; mudanças no estado do hardware devem ser serializadas. |

A configuração de codec, sensor e transmissor externos continua específica da placa e do dispositivo. Nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
