# Driver ADXL345

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-adxl345-sys` e uma API segura `no_std` em `rust/insper-riscv-adxl345`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_adxl345_new(instance)` ou `Adxl345::instance(instance)`; `Adxl345::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não realiza MMIO nem reset. Os cabeçalhos de espaço reservado não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera tabelas de endereços e variantes em `vendor/ADXL345`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no local, porque a regeneração recusa sobrescrever edições manuais.

## 4. Validação e concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; a prontidão da FIFO, dispositivos ocupados e a espera limitada continuam falíveis. A configuração deve ser serializada com outros handles e tratadores de interrupção, pois esses wrappers não oferecem trava global do sistema nem despachante de interrupções.

## 5. Exemplos

Os modelos `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/ADXL345/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e capacidade que não consome dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_adxl345_x` | Lê a amostra bruta com sinal do eixo X; a escala depende da faixa e da resolução. |
| `rv32_adxl345_y` | Lê a amostra bruta com sinal do eixo Y; a escala depende da faixa e da resolução. |
| `rv32_adxl345_z` | Lê a amostra bruta com sinal do eixo Z; a escala depende da faixa e da resolução. |
| `rv32_adxl345_busy` | Indica se uma transação está ativa ou pendente. |
| `rv32_adxl345_sample_ready` | Indica se chegou uma nova amostra desde o último reconhecimento. |
| `rv32_adxl345_valid_sample` | Indica se alguma amostra chegou desde o reset. |
| `rv32_adxl345_configured` | Indica se a configuração do dispositivo foi concluída. |
| `rv32_adxl345_clear_events` | Limpa os flags SAMPLE e NACK/arbitragem do I2C sem leitura-modificação-escrita. |
| `rv32_adxl345_enable` | Habilita a configuração automática do dispositivo e a amostragem. |
| `rv32_adxl345_enable_interrupt` | Habilita as interrupções de amostra disponível. |
| `rv32_adxl345_full_resolution` | Seleciona a operação em resolução plena na próxima configuração. |
| `rv32_adxl345_interrupt_triggered` | Usa a linha externa de dado pronto em vez da amostragem periódica. |
| `rv32_adxl345_device_id` | Lê o identificador retornado pelo chip. |
| `rv32_adxl345_set_divider` | Define o divisor do clock serial; o hardware I2C limita valores abaixo de dois. |
| `rv32_adxl345_set_range` | Aplica um valor validado de faixa do acelerômetro. |
| `rv32_adxl345_set_rate` | Aplica um valor validado de taxa do acelerômetro. |
| `rv32_adxl345_set_period` | Aplica um valor validado de período do acelerômetro. |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
