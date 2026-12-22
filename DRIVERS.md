# Drivers C e Rust selecionados pela plataforma

🌐 [Português](DRIVERS.md) · [English](DRIVERS.en.md)

## 1. Visão geral

O repositório traz 25 drivers em C, cada um com o seu par seguro em Rust e a sua
crate `-sys`. A tabela da seção 2 lista 18 deles, e os outros sete (GPIO, TIMER,
UART, CLINT, PLIC, DISPLAY e FLASH) têm as suas próprias APIs de construtor. O
GPIO oferece
seleção lógica de grupo para placas como a MKR Vidor, em que `GPIO::group(2)?.get(0)?`
seleciona o pino zero do grupo dois; os números físicos dos pinos e os passos de
registrador de cada grupo vêm do mapa.

## 2. Drivers

| Driver | Em `src/` | Tipos canônicos |
| :--- | :--- | :--- |
| SPI | `SPI/master/driver` | spi |
| SD_SPI | `SD/spi/driver` | sd_spi |
| I2C | `I2C/soc/driver` | i2c |
| IR | `IR/soc/driver` | ir |
| LCD | `LCD/soc/driver` | lcd |
| KEYBOARD | `PS2/keyboard/driver` | ps2 |
| MOUSE | `PS2/mouse/driver` | ps2 |
| AUDIO | `audio/soc/driver` | audio, hdmi_audio |
| ADXL345 | `ADXL345/driver` | adxl345 |
| ADC | `ADC/soc/driver` | adc |
| ETH | `ETH/mac/driver` | eth |
| TV | `TV/soc/driver` | tv |
| MIPI | `MIPI/soc/driver` | mipi |
| SD | `SD/native/driver` | sd_native |
| VIDEO | `video/soc/driver` | video |
| HDMI | `HDMI/soc/driver` | hdmi, hdmi_tmds |
| WIFI | `WIFI/nina/driver` | wifi |
| USB | `USB/soc/driver` | usb |

## 3. Seleção pela plataforma

O README de cada driver descreve as capacidades e aponta para os modelos em C e
para a documentação das funções Rust. O SDK 0.10.0 lê o `driver.yaml`, gera as
tabelas da plataforma e inclui apenas os drivers mapeados. As aplicações Rust
dependem da crate segura, que liga a implementação em C por meio de bindings
gerados. O código da aplicação não passa nenhum endereço base. Os endereços
reservados valem zero e ficam indisponíveis até serem configurados; os
construtores nunca acessam o hardware.

## 4. Handles seguros em Rust

Os handles seguros em Rust têm estado privado e índices lógicos validados. As
operações que não podem falhar depois da validação devolvem valores diretamente.
Filas ocupadas, polling limitado, recursos não suportados pelo backend e erros de
hardware continuam explícitos. Quem chama deve serializar a configuração com os
tratadores de interrupção e com os outros handles.

## 5. Uso em C e exemplos

Cada handle é criado por uma função `Rv32XxxNew` (por exemplo `Rv32GpioNew` e `Rv32TimerNew`), sem alocação
dinâmica. As APIs recebem números de pino, dígito ou fonte, e os endereços e as máscaras ficam na implementação.
O padrão de uso está descrito no [driver do GPIO](docs/pt-br/GPIO/gpio.md), seção 10.

Cada descritor C também fornece um modelo de exemplo. O SDK gera um projeto C independente em
`vendor/<DRIVER>/example`, que herda a plataforma e o profile da aplicação. Os exemplos usam construtores, índices
numéricos e esperas limitadas, e o exemplo da FLASH apenas lê o status. Copie o projeto gerado antes de editar os
arquivos gerenciados.

## 6. Escopo

Estes são drivers de controlador, não pilhas de rede, de sistema de arquivos ou
de protocolo de dispositivo. O USB envolve a ponte HPI da FPGA sem depender das
constantes de BIOS existentes, que não foram verificadas. O Ethernet expõe MAC,
MDIO e buffers de quadros, o Wi-Fi expõe os transportes do NINA e o SD expõe o
controlador. A inicialização de PHY, cartão, codec e sensor e os protocolos de
nível mais alto são específicos de cada aplicação. Os exemplos de fumaça gerados
apenas inspecionam o status sem consumi-lo e não provam a operação com o
dispositivo conectado.

## 7. Reproduzir a validação

Use a imagem de desenvolvimento do CI fixada pelo projeto, com no máximo 8 GiB e
sem swap. `make driver-test new-driver-test usb-driver-test` executa a compilação
estrita em C, as regressões dos drivers existentes e os modelos de barramento que
consideram efeitos colaterais (W1C, leituras que consomem, buffers só de escrita,
limites, empacotamento de bytes e caminhos de ocupado).
`bash tests/c/check-rust-drivers.sh` confere a formatação, os testes nativos, a
documentação compile-fail/no-run, o Clippy e as compilações RV32I/RV32IM.
O canal `stable` declarado em `rust-toolchain.toml` (com Clippy, rustfmt e os alvos
RV32I e RV32IM) roda todas as conferências, e o MSRV declarado nas crates é o
Rust 1.85. As crates `*-sys` convertem os nomes do C para o estilo do Rust no
`build.rs`, que apenas chama o roteiro único `src/driver-common/build_driver.rs`. O
`rv32_mmio.h` de cada driver é cópia do canônico `src/driver-common/rv32_mmio.h`, e
`tests/c/check-shared-mmio.sh` (`--fix` regrava) recusa qualquer divergência, e `uv run --no-project python tests/c/generate_rust_sys_name_map.py <target>`
atualiza o mapa de nomes na documentação de cada uma. O SDK tem testes adicionais de geração, de posse e de compilação de
projeto completo.

As regressões de RTL usam o catálogo existente de `tests/python/runner.py`. Os
modelos de barramento dos drivers e os testes de RTL dos periféricos são camadas
separadas, e nenhuma cobre o dispositivo físico nem a simulação ponta a ponta de
SoC e dispositivo em placa.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
