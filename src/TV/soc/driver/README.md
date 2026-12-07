# Driver TV

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

A implementação em C fica em `c/`. O Rust usa bindgen em `rust/insper-riscv-tv-sys` e uma API segura `no_std` em `rust/insper-riscv-tv`. Execute `cargo doc --no-deps` no workspace para ver exemplos de cada operação pública.

## 2. Construção

Construa com `Rv32TvNew(instance)` ou `Tv::instance(instance)`; `Tv::new()` seleciona a instância zero. O índice seleciona uma instância da plataforma, não um endereço físico. A construção não executa MMIO nem reset. Cabeçalhos placeholder não configurados reportam, de propósito, nenhum hardware disponível.

## 3. Integração com o SDK

O SDK descobre `c/driver.yaml`, associa `kind` (e `device` do PS/2) em `platform.yaml` e gera as tabelas de endereço e variante em `vendor/TV`. Para Rust, adiciona apenas o crate seguro como dependência direta do Cargo; o crate sys compila e linka a mesma implementação em C. Não edite os arquivos gerados no próprio local, pois a regeneração se recusa a sobrescrever edições manuais.

## 4. Validação e Concorrência

As operações em C validam o handle e os argumentos. O Rust valida handles e valores limitados na construção e usa campos privados e handles emprestados para pinos, canais e palavras de buffer. Acessos a registradores sem falha em tempo de execução são infalíveis; prontidão de FIFO, dispositivos ocupados e polling limitado continuam falíveis. Serialize a configuração com os outros handles e com os tratadores de interrupção, pois esses wrappers não oferecem nem um lock de sistema nem um despachante de interrupções.

## 5. Exemplos

Os templates `c/examples/main.c.in` e `main.rs.in` viram projetos independentes em `vendor/TV/example/`, com `rv32.toml`, tarefas do editor e arquivos de Dev Container. Eles apenas inspecionam o estado de status e de capacidades que não consome dados, portanto são exemplos de verificação de compilação e de API, e não testes funcionais de dispositivo externo.

## 6. Operações em C

| Operação | Descrição |
| :--- | :--- |
| `Rv32TvEnable` | Libera o reset do receptor externo e habilita seu domínio de clock. |
| `Rv32TvFrameInterrupt` | Habilita as interrupções de quadro pronto. |
| `Rv32TvErrorInterrupt` | Habilita as interrupções de erro do receptor. |
| `Rv32TvBusy` | Indica se uma captura está em andamento. |
| `Rv32TvReady` | Indica se há um quadro completo disponível. |
| `Rv32TvHasError` | Indica se há um erro de captura pendente. |
| `Rv32TvClearEvents` | Reconhece as flags de quadro pronto e de erro com escritas W1C. |
| `Rv32TvFrameCount` | Número de quadros completos. |
| `Rv32TvWidth` | Largura do quadro (pixels de TV ou bytes MIPI por linha). |
| `Rv32TvHeight` | Altura do quadro em linhas. |
| `Rv32TvStart` | Solicita uma captura; um receptor desabilitado ou ocupado pode bloqueá-la. |
| `Rv32TvWordCount` | Lê a capacidade imutável da memória de quadro em palavras de 32 bits. |
| `Rv32TvReadWords` | Lê uma faixa limitada do quadro com a captura ociosa; nenhum atraso de acomodação é inventado. |
| `Rv32TvSetDecimation` | Define fatores de decimação X/Y diferentes de zero com o dispositivo ocioso. |

## 7. Escopo

A configuração de codec, sensor e transmissor externos continua específica de cada placa e dispositivo. Nenhuma sequência de inicialização não documentada é assumida.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../LICENSE).
