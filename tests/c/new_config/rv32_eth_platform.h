// SPDX-License-Identifier: Apache-2.0
// Configuração de plataforma de teste, com instâncias fictícias para o teste de
// contratos. Número de instâncias declaradas.
#define RV32_ETH_INSTANCE_COUNT 1
// Endereço base de cada instância.
#define RV32_ETH_BASES {(uintptr_t)0x10A00000u}
// Capacidade da fila de transmissão, em palavras, de cada instância.
#define RV32_ETH_TX_WORDS {512}
// Capacidade da fila de recepção, em palavras, de cada instância.
#define RV32_ETH_RX_WORDS {512}
