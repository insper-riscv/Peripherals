# Driver VIDEO

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-video-sys` e uma API segura `no_std` em `rust/insper-riscv-video`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_video_new(instance)` ou `Video::instance(instance)`; `Video::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/VIDEO`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/VIDEO/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_video_enable` | Habilita a exibição do framebuffer; a temporização do modo vem do perfil de hardware. |
| `rv32_video_vertical_sync` | Nível atual, sincronizado, do sinal de sincronismo vertical. |
| `rv32_video_vertical_blank` | Intervalo atual, sincronizado, de apagamento vertical. |
| `rv32_video_frame_count` | O contador de quadros incrementa no início do apagamento vertical. |
| `rv32_video_width` | Largura imutável do framebuffer. |
| `rv32_video_height` | Altura imutável do framebuffer. |
| `rv32_video_pixel_bits` | Bits de armazenamento do framebuffer por pixel. |
| `rv32_video_channel_bits` | Bits armazenados por canal de cor. |
| `rv32_video_indexed` | Indica se este hardware oferece paleta indexada. |
| `rv32_video_word_count` | Capacidade do quadro, conferida contra a geometria imutável e contra a janela da plataforma. |
| `rv32_video_write_word` | Escreve uma palavra numerada do framebuffer; nunca relê a memória do framebuffer, que é somente de escrita. |
| `rv32_video_palette_write` | Escreve uma entrada da paleta com componentes RGB de oito bits escalados para a largura de canal do hardware. |
| `rv32_video_framebuffer_word` | Valida uma posição do framebuffer uma única vez e toma emprestado o seu display. |
| `rv32_video_palette` | Obtém as operações de paleta somente para um display indexado validado. |

## 7. Escopo

A configuração de codec, sensor e transmissor externos continua específica de cada placa e dispositivo. Nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
