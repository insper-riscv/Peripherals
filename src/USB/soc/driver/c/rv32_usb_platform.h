// SPDX-License-Identifier: Apache-2.0
// Valores seguros de reserva; o SDK gera este cabeçalho a partir do mapa.
#ifndef RV32_USB_PLATFORM_H
#define RV32_USB_PLATFORM_H

// Endereço base da ponte USB padrão; zero significa ausente.
#define RV32_USB_DEFAULT_BASE 0
// Limite de leituras do STATUS por espera (nao e tempo).
#define RV32_USB_DEFAULT_POLL_BUDGET 0

// Número de instâncias da ponte USB.
#define RV32_USB_INSTANCE_COUNT 0
// Endereço base de cada instância.
#define RV32_USB_BASES {0}
// Orçamento de leituras do STATUS de cada instância.
#define RV32_USB_POLL_BUDGET {0}

#endif
