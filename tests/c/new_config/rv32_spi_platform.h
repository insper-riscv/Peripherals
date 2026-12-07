// SPDX-License-Identifier: Apache-2.0
// Configuração de plataforma de teste, com instâncias fictícias para o teste de
// contratos. Número de instâncias declaradas.
#define RV32_SPI_INSTANCE_COUNT 1
// Endereço base de cada instância.
#define RV32_SPI_BASES {(uintptr_t)0x10000000u}
// Número de linhas de seleção de cada instância.
#define RV32_SPI_SELECT_COUNT {2}
// Largura da palavra, em bits, de cada instância.
#define RV32_SPI_WORD_BITS {32}
