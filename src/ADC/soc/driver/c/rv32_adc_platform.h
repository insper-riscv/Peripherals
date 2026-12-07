// SPDX-License-Identifier: Apache-2.0
// Valores de reserva seguros. O SDK substitui este arquivo a partir do
// platform.yaml.
#ifndef RV32_ADC_PLATFORM_H
#define RV32_ADC_PLATFORM_H

// Quantidade de instâncias do conversor analógico-digital; zero significa
// ausente.
#define RV32_ADC_INSTANCE_COUNT 0
// Endereços base das instâncias do conversor analógico-digital.
#define RV32_ADC_BASES {0}
// Backend de cada instância, 0 para conversor externo e 1 para MAX10.
#define RV32_ADC_BACKEND {0}
// Quantidade de canais de cada instância.
#define RV32_ADC_CHANNELS {8}

#endif
