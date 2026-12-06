# Invariantes dos drivers Rust e migração

🌐 [Português](RUST-DRIVER-INVARIANTS.md) · [English](RUST-DRIVER-INVARIANTS.en.md)

## 1. Visão geral

Os wrappers seguros validam a disponibilidade da plataforma nos construtores e mantêm privados os handles C brutos. A validação da ABI C permanece intacta para quem usa C e as crates `-sys`. As operações seguras em Rust não reportam mais falha só porque o periférico ou o índice, já validado, poderia em teoria ser inválido em C.

## 2. GPIO

`GPIO::get(index)` valida o índice imutável uma única vez. `Pin::set_direction` e `Pin::configure_interrupt` agora devolvem `()`. `read`, `is_high` e `is_low` devolvem `bool`. Remova os `?`, `unwrap` ou `expect` antigos dessas chamadas. Os argumentos enum excluem as constantes inválidas de direção e de modo de interrupção. `OperationFailed` foi removido.

`write`, `set_high`, `set_low` e `toggle` continuam devolvendo `Result<(), GPIOError>` com `NotOutput`. Essa é uma condição real do estado do hardware, porque a API permite vários handles para um mesmo pino e outro handle pode reconfigurar a direção. Um typestate de saída ou uma direção em cache seria incorreto como promessa sobre esse estado de hardware no modelo atual de aliasing. O wrapper confere a direção atual no hardware e nunca a guarda em cache. O acesso a partir de interrupções, de C ou de bindings brutos ainda deve ser serializado com as operações de configuração em Rust; `NotOutput` não é um lock.

## 3. TIMER

`set_divider` aceita `core::num::NonZeroU32` e devolve `()`. Converta a entrada numérica externa para `NonZeroU32` uma única vez, na sua fronteira. Um valor zero não chega à operação. Os erros do TIMER agora descrevem apenas hardware indisponível.

## 4. DISPLAY

Use `display.digit(index)?` (ou `Digit::new`) para obter um handle validado que empresta o display de origem. Use `HexDigit::new(value)?` para validar uma única vez o intervalo de 0 a 15. `digit.write(value)` devolve `()` e `digit.read()` devolve `HexDigit`, e `.value()` expõe o seu número. Eles substituem `write_digit(index, raw_value)` e `read_digit(index)`.

## 5. PLIC

Use `plic.source(id)?` (ou `Source::new`) para associar uma fonte validada ao seu controlador. `source.enable(bool)` e `source.pending()` não falham. `source.set_priority(new_value)` e `plic.set_threshold(new_value)` ainda validam o número recém-fornecido contra o máximo que depende da plataforma e reportam `InvalidPriority`; eles não revalidam um handle em Rust.

`plic.claim()` devolve um token de claim opcional e não clonável. Atenda a interrupção e então chame `claim.complete()`, que consome esse token. A interface segura não aceita mais números de fonte arbitrários para a conclusão. Um claim empresta o controlador de forma exclusiva, o que impede outro claim por esse handle até ele ser concluído ou liberado. Descartar um claim não conclui o hardware, então quem chama deve atendê-lo e concluí-lo de forma explícita. Os handles não dão posse global contra acesso independente por C ou bindings brutos, nem contra handles de controlador construídos separadamente, por isso esses acessos devem ser serializados.

## 6. FLASH

`flash.buffer_word(index)?` (ou `BufferWord::new`) valida uma única vez uma posição do buffer de página. O seu `.write(value)` devolve apenas `Busy` se o hardware estiver ocupado. A mesma posição pode ser tentada de novo quando o ocupado termina. `submit` também mantém `Busy`, porque a construção não consegue prever o andamento de uma operação assíncrona de flash. Posições inválidas têm o seu próprio erro de construtor, `InvalidWord`. Os exemplos de flash continuam somente leitura no hardware conectado.

## 7. CLINT e UART

As operações desses dois já tinham a semântica adequada de não falha e de prontidão. Os erros genéricos `Rejected`, que não eram usados, foram removidos. Os `false`, `None` e escritas parciais da UART continuam representando a disponibilidade real da fila, não handles inválidos.

## 8. Versões e testes

Todas as sete crates seguras passam para a 0.2.0 por causa das mudanças incompatíveis na API; as versões da ABI C e das crates sys permanecem as mesmas. Os exemplos gerados pelo SDK e o projeto Rust autônomo de periféricos usam as novas interfaces. Os testes de documentação incluem exemplos rejeitados pelo compilador para forjar um valor hexadecimal, para manter um display além do seu tempo de vida, para fornecer um divisor zero bruto e para concluir a mesma interrupção duas vezes.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
