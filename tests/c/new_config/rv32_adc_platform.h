// SPDX-License-Identifier: Apache-2.0
// Configuração de plataforma de teste, com instâncias fictícias para o teste de
// contratos. Número de instâncias declaradas.
#define RV32_ADC_INSTANCE_COUNT 2
// Endereço base de cada instância.
#define RV32_ADC_BASES {(uintptr_t)0x10900000u, (uintptr_t)0x11100000u}
// Backend de cada instância.
#define RV32_ADC_BACKEND {0, 1}
// Número de canais de cada instância.
#define RV32_ADC_CHANNELS {8, 18}
