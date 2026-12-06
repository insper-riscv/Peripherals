# Driver AUDIO

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-audio-sys` e uma API segura `no_std` em `rust/insper-riscv-audio`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_audio_new(instance)` ou `Audio::instance(instance)`; `Audio::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/AUDIO`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/AUDIO/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_audio_playback` | Habilita a reprodução; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_recording` | Habilita a gravação; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_transmit_interrupt` | Habilita a interrupção de transmissão; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_receive_interrupt` | Habilita a interrupção de recepção; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_error_interrupt` | Habilita a interrupção de erro; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_clocks` | Habilita os clocks de áudio; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_tone` | Habilita o gerador de tom; a configuração do codec e a política de clock permanecem explícitas. |
| `rv32_audio_tx_ready` | Indica se a fila de reprodução pode aceitar uma amostra. |
| `rv32_audio_rx_ready` | Indica se a fila de gravação contém uma amostra. |
| `rv32_audio_try_write` | Enfileira uma amostra com sinal; esquerda e direita se alternam. |
| `rv32_audio_try_read` | Retira uma amostra com extensão de sinal da fila de gravação. |
| `rv32_audio_clear_errors` | Limpa apenas o underflow de reprodução, o overflow de gravação e a escrita descartada. |
| `rv32_audio_playback_depth` | Lê a capacidade de reprodução informada pelo hardware. |
| `rv32_audio_recording_depth` | Lê a capacidade de gravação informada pelo hardware. |
| `rv32_audio_set_xck_step` | Configura o acumulador do clock mestre com os clocks desabilitados. |
| `rv32_audio_set_xck_modulus` | Configura o acumulador do clock mestre com os clocks desabilitados. |
| `rv32_audio_set_bit_divider` | Configura o divisor de bit com a reprodução e os clocks parados. |
| `rv32_audio_set_slot_bits` | Configura a largura do slot com a reprodução e os clocks parados. |
| `rv32_audio_set_tone_half_period` | Configura o meio período do tom com a reprodução e os clocks parados. |
| `rv32_audio_set_tone_amplitude` | Configura a amplitude do tom com a reprodução e os clocks parados. |
| `rv32_audio_set_sample_width` | Seleciona uma largura de amostra tipada; mudanças no estado do hardware devem ser serializadas. |

A configuração de codec, sensor e transmissor externos continua específica da placa e do dispositivo. Nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
