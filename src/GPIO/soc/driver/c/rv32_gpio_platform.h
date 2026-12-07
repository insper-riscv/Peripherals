// SPDX-License-Identifier: Apache-2.0
// Valores seguros de reserva. O SDK substitui este cabeçalho a partir do
// platform.yaml. Zero significa indisponível; os construtores não acessam o
// MMIO.
#ifndef RV32_GPIO_PLATFORM_H
#define RV32_GPIO_PLATFORM_H

// Endereço base e número de pinos da instância padrão.
#define RV32_GPIO_DEFAULT_BASE 0
#define RV32_GPIO_DEFAULT_PIN_COUNT 0
// Endereço base e número de pinos da instância das chaves.
#define RV32_GPIO_SWITCHES_BASE 0
#define RV32_GPIO_SWITCHES_PIN_COUNT 0
// Endereço base e número de pinos da instância dos botões.
#define RV32_GPIO_KEYS_BASE 0
#define RV32_GPIO_KEYS_PIN_COUNT 0

// Número de grupos lógicos do bloco GPIO adaptativo.
#define RV32_GPIO_GROUP_COUNT 0
// Endereço base de cada grupo lógico.
#define RV32_GPIO_GROUP_BASES {0}
// Largura em pinos de cada grupo lógico.
#define RV32_GPIO_GROUP_WIDTHS {0}

#endif
