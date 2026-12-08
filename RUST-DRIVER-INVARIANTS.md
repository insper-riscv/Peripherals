# Invariantes dos drivers Rust

🌐 [Português](RUST-DRIVER-INVARIANTS.md) · [English](RUST-DRIVER-INVARIANTS.en.md)

## 1. Visão geral

Os wrappers seguros em Rust validam a disponibilidade da plataforma nos construtores e mantêm privados os handles C brutos. A validação da ABI C vale para quem usa C e as crates `-sys`. Uma operação segura em Rust só reporta falha quando a condição depende do estado do hardware ou de um valor recém-fornecido, nunca porque um periférico ou um índice já validado poderia ser inválido em C.

| Garantia | Efeito |
| :--- | :--- |
| Construtor | Devolve `Unavailable` quando o periférico não existe na plataforma ou no perfil, e nunca acessa o hardware |
| Handle emprestado | Um índice, dígito, fonte ou posição de buffer é validado uma vez na criação e empresta o periférico de origem |
| Argumento enum ou tipo restrito | Exclui valores inválidos, de modo que a operação não tem como falhar por eles |
| Estado do hardware | Ocupado, fila cheia e direção de pino aparecem no resultado e nunca são guardados em cache |

Quem chama serializa a configuração com os tratadores de interrupção e com os outros handles do mesmo periférico, porque os handles não dão posse global contra acesso independente por C ou por bindings brutos.

## 2. GPIO

`GPIO::get(index)` valida o índice imutável uma única vez e devolve um `Pin`. `Pin::set_direction` e `Pin::configure_interrupt` devolvem `()`, e `read`, `is_high` e `is_low` devolvem `bool`. Os argumentos `Direction` e `InterruptMode` excluem as constantes inválidas.

`write`, `set_high`, `set_low` e `toggle` devolvem `Result<(), GPIOError>` com `NotOutput`. A API permite vários handles para um mesmo pino, e outro handle pode reconfigurar a direção, então o wrapper confere a direção no hardware a cada chamada e nunca a guarda em cache. `NotOutput` não é um lock. O acesso a partir de interrupções, de C ou de bindings brutos deve ser serializado com as operações de configuração em Rust.

## 3. TIMER

`Timer::set_divider` aceita `core::num::NonZeroU32` e devolve `()`. Converta a entrada numérica externa para `NonZeroU32` uma única vez, na fronteira, e um valor zero não chega à operação. As demais operações (`start`, `stop`, `one_shot`, `enable_interrupt`, `enable_pwm`, `set_top`, `set_duty`, `load`, `reset`, `count`, `take_overflow` e `pwm_high`) não falham. Os erros do TIMER descrevem apenas hardware indisponível.

## 4. DISPLAY

`Display::digit(index)?` (ou `Digit::new`) devolve um handle validado que empresta o display de origem. `HexDigit::new(value)?` valida uma única vez o intervalo de 0 a 15. `Digit::write(value)` recebe um `HexDigit` e devolve `()`, e `Digit::read()` devolve `HexDigit`, cujo número sai de `.value()`. A escrita e a leitura passam sempre pelo `Digit`, sem índice nem valor crus.

## 5. PLIC

`Plic::source(id)?` (ou `Source::new`) associa uma fonte validada ao seu controlador. `Source::enable(bool)` e `Source::pending()` não falham. `Source::set_priority(valor)` e `Plic::set_threshold(valor)` validam o valor recém-fornecido contra o máximo que depende da plataforma e reportam `InvalidPriority`; eles não revalidam o handle.

`Plic::claim()` devolve um `Option` com um token de claim não clonável. Atenda a interrupção e então chame `Claim::complete()`, que consome o token, de modo que a interface segura não aceita números de fonte arbitrários para a conclusão. Um claim empresta o controlador de forma exclusiva, o que impede outro claim por esse handle até ele ser concluído ou liberado. Descartar um claim não conclui o hardware, então quem chama deve atendê-lo e concluí-lo de forma explícita.

## 6. FLASH

`Flash::buffer_word(index)?` (ou `BufferWord::new`) valida uma única vez uma posição do buffer de página, e uma posição inválida dá `InvalidWord`. `BufferWord::write(value)` devolve apenas `Busy` quando o hardware está ocupado, e a mesma posição pode ser tentada de novo quando o ocupado termina. `Flash::submit` também reporta `Busy`, porque a construção não consegue prever o andamento de uma operação assíncrona de flash. Os exemplos de flash são somente leitura no hardware conectado.

## 7. CLINT e UART

As operações do CLINT (`time`, `set_deadline`, `set_software_interrupt` e `software_interrupt_pending`) não falham depois de o construtor ter validado a plataforma. Na UART, `try_write` devolve `false`, `try_read` devolve `None` e `write` devolve uma contagem parcial quando a fila não permite a operação. Esses valores representam a disponibilidade real da fila e não um handle inválido. A espera de `write` é limitada por `poll_budget`, que é uma contagem de tentativas e não um tempo.

## 8. Testes

Os testes de documentação incluem exemplos que o compilador deve rejeitar, para forjar um valor hexadecimal, manter um display além do seu tempo de vida, fornecer um divisor zero bruto e concluir a mesma interrupção duas vezes. Os exemplos gerados pelo SDK e o projeto Rust autônomo de periféricos usam essas interfaces.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
