# Driver Rust do GPIO

🌐 [Português](README.md) · [English](README.en.md)

## 1. Visão Geral

`insper-riscv-gpio` é a interface `no_std` sem alocação. Ela preserva a abstração `GPIO` → `Pin` emprestado; `insper-riscv-gpio-sys` gera os bindings brutos e compila a implementação em C. Os dois crates exigem Rust 1.85+.

```rust,no_run
use insper_riscv_gpio::{Direction, GPIO, Instance};

let gpio = GPIO::from_platform(Instance::Switches)?;
let mut pin = gpio.get(0)?;
pin.set_direction(Direction::Output);
pin.set_high()?;
let high = pin.read()?;
pin.toggle()?;
# Ok::<(), insper_riscv_gpio::GPIOError>(())
```

| Construtor | Comportamento |
| :--- | :--- |
| `GPIO::new(4)` | Usa o primeiro GPIO da plataforma e expõe apenas os seus quatro primeiros pinos |
| `GPIO::new_for(Instance::Keys, 4)` | Seleciona a instância das chaves de pressão (keys) |
| `GPIO::from_platform` | Expõe a largura completa gerada |

Os construtores não alocam, não resetam registradores e não alteram direções. Os índices de pino começam sempre em zero e devem ser estritamente menores que `pin_count()`.

## 2. Configuração da Plataforma

Defina `generate_drivers = true` em `[project]` do projeto Rust, em `rv32.toml`. Adicione este crate como dependência de caminho do Cargo, no caminho instalado do SDK. Os comandos normais de build, simulação e execução do SDK geram `vendor/GPIO/rv32_gpio_platform.h` e passam o seu diretório ao script de build do bindgen como `RV32_GPIO_CONFIG_DIR`. Não há endereços físicos na API Rust nem no código da aplicação.

O código-fonte em C inclui `<rv32_gpio_platform.h>`. O cabeçalho da árvore de fontes contém placeholders `BASE`/`PIN_COUNT` com valor zero. O gerador substitui esses valores usando o mapa canônico da plataforma e as sobrescritas de largura e de generics do RTL instanciado. Ele configura a instância padrão e as instâncias nomeadas SWITCHES e KEYS de forma independente. Uma instância ausente ou um build isolado sem configuração faz a construção falhar com segurança. Os cabeçalhos gerados não devem ser editados; selecione outra plataforma ou perfil e regenere. O construtor em C com endereço explícito existe para compatibilidade e testes brutos, e as novas aplicações em C usam `rv32_gpio_platform_new(RV32_GPIO_SWITCHES_INSTANCE)`.

## 3. Cargo Fora do SDK

Execute primeiro o comando `drivers` do SDK e exporte `RV32_GPIO_CONFIG_DIR` como o caminho absoluto de `vendor/GPIO` gerado. O script de build monitora esse cabeçalho e o cabeçalho de plataforma pai, de modo que a mudança de mapeamentos recompila o arquivo C. Builds cruzados precisam de libclang no host e de um compilador C que suporte o alvo. O script usa RV32I/IM, sem A nem C.

## 4. Comportamento de Pinos e Interrupções

`set_high`, `set_low`, `write` e `toggle` exigem a direção de saída. A direção é lida do hardware em vez de ficar em cache no `Pin`, então outro handle não consegue deixar esse estado desatualizado. `read`/`is_high`/`is_low` retornam o valor de entrada sincronizado, que pode atrasar dois ciclos de clock do periférico em relação a uma escrita de saída. Não há espera ocupada arbitrária dentro do driver, então aplicações que precisam de confirmação por loopback podem fazer polling com um timeout limitado.

`configure_interrupt` aceita Disabled, RisingEdge, FallingEdge, BothEdges, HighLevel ou LowLevel. Isso apenas configura a geração de eventos do GPIO, então a fonte correspondente no controlador de interrupções da CPU deve ser habilitada separadamente. `take_interrupts()` lê e limpa **todos** os eventos de GPIO pendentes de uma só vez; inspecione o snapshot retornado com `contains(pin_index)` para cada pino. Eventos de nível persistentes podem reaparecer.

GPIO e Pin não são Send nem Sync, de propósito. Set, clear e toggle usam registradores atômicos do dispositivo, enquanto a direção e a configuração de IRQ usam leitura, modificação e escrita. Serialize os acessos à mesma instância, inclusive nos tratadores de interrupção, e não crie um segundo handle para contornar essa exigência. Este crate não instala nenhum tratador de interrupção nem implementação de seção crítica.

## 5. Verificações

A partir deste workspace:

```sh
cargo +1.85.1 test --workspace --locked -j 2
cargo +1.85.1 build --workspace --release --target riscv32i-unknown-none-elf --locked -j 2
cargo +1.85.1 build --workspace --release --target riscv32im-unknown-none-elf --locked -j 2
```

Os testes nativos usam onze palavras para representar o banco de registradores, **não onze pinos**. Eles verificam a ligação FFI, o pino 31, os limites, o aliasing de direção, as escritas de saída, as leituras de entrada, todos os modos de interrupção e a filtragem do snapshot. A RAM não emula a leitura com limpeza nem o sincronizador, e a integração de RTL do SDK exercita o comportamento do hardware separadamente.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../../../LICENSE).
