// SPDX-License-Identifier: Apache-2.0
// Valores de reserva seguros. O SDK substitui este arquivo a partir do
// platform.yaml.
#ifndef RV32_SPI_PLATFORM_H
#define RV32_SPI_PLATFORM_H

// Quantidade de instâncias do periférico na plataforma; zero indica periférico
// ausente.
#define RV32_SPI_INSTANCE_COUNT 0
// Endereços base das instâncias, na ordem do índice de instância.
#define RV32_SPI_BASES {0}
// Quantidade de linhas de seleção de escravo de cada instância.
#define RV32_SPI_SELECT_COUNT {1}
// Largura máxima da palavra, em bits, de cada instância.
#define RV32_SPI_WORD_BITS {32}

#endif
