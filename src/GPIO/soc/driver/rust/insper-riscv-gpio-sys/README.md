# insper-riscv-gpio-sys

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão geral

Bindings `no_std` brutos para a API vizinha `driver/c/rv32_gpio.h`. O crate `insper-riscv-gpio` pode construir sua abstração em Rust sobre este crate. Não são fornecidos aqui wrapper GPIO seguro, alocação, política de propriedade nem tratador de interrupção.

## 2. Requisitos

- Rust 1.85+ (edição 2024). O Rust 1.85.1 corresponde à toolchain do SDK.
- Clang 18+ no host e sua biblioteca compartilhada libclang. Se a descoberta da biblioteca falhar, defina `LIBCLANG_PATH` com o diretório que contém `libclang.so`, `.dylib` ou `.dll`.
- Para builds bare-metal, o componente de target do Rust correspondente.

O crate é testado no host Linux nativo, em `riscv32i-unknown-none-elf` e em `riscv32im-unknown-none-elf`. Outros targets de cross-compilação são rejeitados explicitamente. Não são necessários recursos nightly do Cargo, dependência de runtime `libc` nem a ferramenta doxygen. As dependências de build (incluindo libclang) executam no host, não na FPGA.

## 3. Geração e teste

Execute estes comandos a partir do workspace `driver/rust`.

```sh
cargo test -p insper-riscv-gpio-sys

rustup target add --toolchain 1.85.1 riscv32i-unknown-none-elf
rustup target add --toolchain 1.85.1 riscv32im-unknown-none-elf

cargo +1.85.1 build -p insper-riscv-gpio-sys --target riscv32i-unknown-none-elf
cargo +1.85.1 build -p insper-riscv-gpio-sys --target riscv32im-unknown-none-elf
```

Instale antes a `1.85.1`, se necessário, com `rustup toolchain install 1.85.1 --profile minimal`. Este crate não altera a toolchain padrão nem o target do workspace. Use `-j 2` para limitar os builds paralelos. Os testes nativos usam a RAM como MMIO simulado; eles testam as funções C realmente vinculadas, mas não simulam a propagação nos pinos, os efeitos de SET/CLEAR/TOGGLE nem a leitura com limpeza de IRQ. Binários nativos não devem executar contra endereços reais da FPGA.

## 4. Processo de build

O `build.rs` executa automaticamente em `cargo build`, `test`, `check` e `doc`.

1. O Bindgen lê `wrapper.h`, que inclui a API C original.
2. O Clang a analisa para o target do Cargo selecionado. Os bindings bare-metal usam RV32 ILP32, não os ponteiros de 64 bits do host. O compilador C também recebe um `-march=rv32i` ou `-march=rv32im` explícito, porque os padrões genéricos do compilador bare-metal não devem introduzir as extensões A/C não suportadas.
3. As declarações Rust vão para `OUT_DIR/bindings.rs` do Cargo. O `src/lib.rs` as inclui e reexporta usando `core`, sem `std`.
4. O `cc` compila o original `../../c/rv32_gpio.c` para esse mesmo target e vincula automaticamente o `librv32_gpio.a` resultante.

Mudanças no código C, no cabeçalho e nos cabeçalhos incluídos disparam a regeneração. Bindings e arquivos gerados pertencem a `target/`, não ao Git. Inspecione a API exportada com `cargo doc -p insper-riscv-gpio-sys --no-deps`.

O Clang é o compilador C padrão, e `CLANG_PATH` pode selecionar outro executável. Os overrides padrão do cc-rs `CC_<target>`, `CC_<target_with_underscores>`, `TARGET_CC`/`HOST_CC` e `CC` continuam disponíveis. Um compilador substituto deve suportar C23, usar a mesma ABI de target e manter a ABI padrão de enum. O Bindgen ainda exige a libclang do host. Caminhos de include e sysroots do host não devem ser forçados nos builds bare-metal por `BINDGEN_EXTRA_CLANG_ARGS` ou `CFLAGS`.

## 5. Uso a partir do seu wrapper

Adicione esta dependência a `insper-riscv-gpio/Cargo.toml`.

```toml
[dependencies]
insper-riscv-gpio-sys = { path = "../insper-riscv-gpio-sys" }
```

Depois importe a camada bruta.

```rust
use insper_riscv_gpio_sys as sys;
```

Os nomes exportados seguem o C, por exemplo `sys::rv32_gpio_t`, `sys::rv32_gpio_new`, `sys::rv32_gpio_pin_write`, `sys::RV32_GPIO_OUTPUT_PIN` e `sys::RV32_GPIO_IRQ_BOTH_EDGES`. Os `size_t` e `uintptr_t` do C mapeiam para tipos Rust do tamanho de ponteiro, e o argumento de pino usa `usize`. Os typedefs de enum do C continuam tipos inteiros e seus valores são constantes, de modo que os bindings não inventam uma invariante de validade de enum Rust.

## 6. Segurança

Chamar estas funções exige `unsafe`. O wrapper decide como validar a base MMIO e a contagem de pinos, garantir o tempo de vida de dispositivos e buffers e serializar o acesso compartilhado. A configuração de direção e de IRQ do GPIO usa leitura-modificação-escrita, enquanto set, clear e toggle de pino usam registradores de hardware. Ler o status de IRQ limpa os eventos da instância inteira. Nem o `-sys` nem seus construtores mapeiam memória ou instalam interrupções da CPU. Os endereços da plataforma não são fixos neste crate.

## 7. Integração com o SDK

Este crate é dono da compilação e da vinculação do driver GPIO em C, portanto esse código C não deve ser adicionado também às fontes do SDK da aplicação final. Para um projeto Rust que usa este crate, habilite `generate_drivers = true`. O SDK então gera os cabeçalhos sem adicionar o código C aos objetos de runtime e passa o diretório GPIO gerado por `RV32_GPIO_CONFIG_DIR`. Sem essa configuração, `rv32_gpio_platform_new` retorna com segurança um handle inválido. Em builds diretos do Cargo, exporte você mesmo o diretório gerado absoluto. O build acompanha mudanças em `rv32_gpio_platform.h` e em seu pai `rv32_platform.h`.

`publish = false` está definido porque o build usa fontes C vizinhas deste checkout.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../../../LICENSE).
