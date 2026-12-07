// SPDX-License-Identifier: Apache-2.0
// Driver C23 do SD por SPI.
#ifndef RV32_SD_SPI_H
#define RV32_SD_SPI_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância. Construa com Rv32SdSpiNew; os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32SdSpi;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32SdSpi Rv32SdSpiNew(size_t instance);
// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32SdSpiValid(Rv32SdSpi device);
// Número de instâncias de SD por SPI da plataforma.
size_t Rv32SdSpiInstanceCount(void);

// Indica se ainda há transferências enfileiradas ou em andamento.
bool Rv32SdSpiBusy(Rv32SdSpi device);

// Indica se a fila de transmissão aceita mais uma palavra.
bool Rv32SdSpiTxReady(Rv32SdSpi device);

// Indica se a fila de recepção tem dados.
bool Rv32SdSpiRxReady(Rv32SdSpi device);

// Ocupação da fila de recepção.
uint8_t Rv32SdSpiReceiveLevel(Rv32SdSpi device);

// Ocupação da fila de transmissão.
uint8_t Rv32SdSpiTransmitLevel(Rv32SdSpi device);

// Retira uma palavra recebida e a grava em `value`; devolve falso se não há
// dado.
bool Rv32SdSpiTryRead(Rv32SdSpi device, uint8_t* value);

// Enfileira uma palavra sem esperar; devolve falso se a fila de transmissão
// está cheia.
bool Rv32SdSpiTryWrite(Rv32SdSpi device, uint8_t value);

// Limpa apenas DONE, RX_OVERRUN e TX_DROPPED (W1C).
void Rv32SdSpiClearEvents(Rv32SdSpi device);

// Define o divisor de meio período do clock SPI no hardware.
void Rv32SdSpiSetDivider(Rv32SdSpi device, uint16_t value);

// Habilita ou desabilita a interrupção de recepção. O roteamento até a CPU é
// separado.
void Rv32SdSpiReceiveInterrupt(Rv32SdSpi device, bool enabled);

// Habilita ou desabilita a interrupção de fila de transmissão vazia. O
// roteamento até a CPU é separado.
void Rv32SdSpiEmptyInterrupt(Rv32SdSpi device, bool enabled);

// Habilita ou desabilita a interrupção de fim de transferência. O roteamento
// até a CPU é separado.
void Rv32SdSpiDoneInterrupt(Rv32SdSpi device, bool enabled);

// Habilita ou desabilita a interrupção de erro. O roteamento até a CPU é
// separado.
void Rv32SdSpiErrorInterrupt(Rv32SdSpi device, bool enabled);

// Ativa ou solta a linha de seleção do cartão SD. Espere o ocioso antes de
// mudá-la; devolve falso se está ocupado.
bool Rv32SdSpiSelect(Rv32SdSpi device, bool enabled);

#endif
