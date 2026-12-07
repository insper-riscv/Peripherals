# Driver MIPI

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa o bindgen em `rust/insper-riscv-mipi-sys` e uma API segura `no_std` em `rust/insper-riscv-mipi`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `rv32_mipi_new(instance)` ou `Mipi::instance(instance)`; `Mipi::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados informam, de propósito, que não há hardware disponível.

## 3. Integração com a Plataforma

O SDK descobre `c/driver.yaml`, associa `kind` (e o `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e de variante em `vendor/MIPI`. Para Rust, adiciona só o crate seguro como dependência direta do Cargo; o crate sys compila e vincula a mesma implementação em C. Os arquivos gerados não devem ser editados no lugar, porque a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e depois usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com outros handles e com tratadores de interrupção, porque esses wrappers não oferecem um lock global do sistema nem um despachante de interrupções.

## 5. Projetos de Exemplo

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/MIPI/example/`, incluindo `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidade sem consumir dados, portanto são exemplos de compilação e de API, não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `rv32_mipi_enable` | Libera o reset do receptor externo e habilita o seu domínio de clock. |
| `rv32_mipi_frame_interrupt` | Habilita as interrupções de quadro pronto. |
| `rv32_mipi_error_interrupt` | Habilita as interrupções de erro do receptor. |
| `rv32_mipi_busy` | Indica se uma captura está em andamento. |
| `rv32_mipi_ready` | Indica se há um quadro completo disponível. |
| `rv32_mipi_has_error` | Indica se há um erro de captura pendente. |
| `rv32_mipi_clear_events` | Confirma os flags de quadro pronto e de erro com escritas W1C. |
| `rv32_mipi_frame_count` | Número de quadros completos. |
| `rv32_mipi_width` | Largura do quadro (pixels de TV ou bytes MIPI por linha). |
| `rv32_mipi_height` | Altura do quadro em linhas. |
| `rv32_mipi_start` | Solicita uma captura; estado desabilitado ou ocupado do receptor pode bloqueá-la. |
| `rv32_mipi_word_count` | Lê a capacidade imutável da memória de quadro, em palavras de 32 bits. |
| `rv32_mipi_read_words` | Lê uma faixa limitada do quadro com a captura ociosa; sem atraso de acomodação inventado. |
| `rv32_mipi_configure` | Escolhe um tipo de dado de pacote longo validado e um passo de linha diferente de zero, com a captura ociosa. |
| `rv32_mipi_clear_error_counts` | Limpa os contadores saturantes de ECC, CRC e descarte com uma escrita de zero. |

## 7. Configuração do Dispositivo

A configuração de codec, sensor e transmissor externos continua específica da placa e do dispositivo, e nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
