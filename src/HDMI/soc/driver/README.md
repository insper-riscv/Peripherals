# Driver HDMI

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-hdmi-sys` e uma API segura `no_std` em `rust/insper-riscv-hdmi`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_hdmi_new(instance)` ou `Hdmi::instance(instance)`; `Hdmi::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/HDMI`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/HDMI/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_hdmi_enable` | Habilita a exibição do framebuffer; a temporização do modo vem do perfil de hardware. |
| `rv32_hdmi_vertical_sync` | Nível atual, sincronizado, do sinal de sincronismo vertical. |
| `rv32_hdmi_vertical_blank` | Intervalo atual, sincronizado, de apagamento vertical. |
| `rv32_hdmi_frame_count` | Contador de quadros, incrementado no início do apagamento vertical. |
| `rv32_hdmi_width` | Largura imutável do framebuffer. |
| `rv32_hdmi_height` | Altura imutável do framebuffer. |
| `rv32_hdmi_pixel_bits` | Bits de armazenamento por pixel do framebuffer. |
| `rv32_hdmi_channel_bits` | Bits armazenados por canal de cor. |
| `rv32_hdmi_indexed` | Indica se este hardware oferece paleta indexada. |
| `rv32_hdmi_word_count` | Capacidade do quadro, verificada contra a geometria imutável e contra a janela da plataforma. |
| `rv32_hdmi_write_word` | Escreve uma palavra numerada do framebuffer; nunca lê de volta a memória do framebuffer, que é somente de escrita. |
| `rv32_hdmi_palette_write` | Escreve uma entrada da paleta com componentes RGB de oito bits, escalados para a largura de canal do hardware. |
| `rv32_hdmi_framebuffer_word` | Valida uma vez uma posição do framebuffer e empresta o display correspondente. |
| `rv32_hdmi_palette` | Obtém as operações de paleta somente para um display indexado já validado. |
| `rv32_hdmi_mode` | Lê o modo de vídeo do hardware e a polaridade dos sincronismos. |
| `rv32_hdmi_pixel_clock_khz` | Lê o clock de modo declarado; não é um clock medido da FPGA. |
| `rv32_hdmi_transmitter_interrupt` | Interrupção do transmissor externo, ou HPD no caso de TMDS direto. |
| `rv32_hdmi_initializing` | Indica se o sequenciador de inicialização do transmissor está ativo. |
| `rv32_hdmi_initialized` | Indica se a tabela de inicialização foi concluída. |
| `rv32_hdmi_initialization_nack` | Indica se uma escrita da tabela no transmissor não foi confirmada. |
| `rv32_hdmi_has_initialization` | Indica se este hardware inclui um sequenciador de inicialização do transmissor. |
| `rv32_hdmi_frame_interrupt` | Habilita as interrupções de fim de quadro. |
| `rv32_hdmi_transmitter_irq_enable` | Habilita a interrupção externa ou as interrupções de borda de hot-plug. |
| `rv32_hdmi_clear_events` | Limpa somente os eventos de interrupção de quadro e de borda do transmissor. |
| `rv32_hdmi_restart_initialization` | Reinicia a tabela fornecida pela plataforma; TMDS direto não tem transmissor externo a inicializar. |

## 7. Configuração do Dispositivo

A configuração de codec, sensor e transmissor externos continua específica da placa e do dispositivo, e nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
