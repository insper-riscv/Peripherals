// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_SPI_H
#define RV32_SPI_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do mestre SPI, com a quantidade de linhas de seleção
// e a largura máxima da palavra; construa com Rv32SpiNew, os campos são estado
// interno do driver.
typedef struct {
    uintptr_t base;
    uint32_t select_count;
    uint32_t word_bits;
} Rv32Spi;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Spi Rv32SpiNew(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores no espaço de endereços, de 1 a 64 linhas de seleção e
// palavra de 1 a 32 bits.
bool Rv32SpiValid(Rv32Spi device);
// Devolve a quantidade de instâncias SPI da plataforma.
size_t Rv32SpiInstanceCount(void);

// Diz se ainda há transferências enfileiradas ou ativas.
bool Rv32SpiBusy(Rv32Spi device);

// Diz se a fila de transmissão aceita outra palavra.
bool Rv32SpiTxReady(Rv32Spi device);

// Diz se a fila de recepção contém dados.
bool Rv32SpiRxReady(Rv32Spi device);

// Lê a ocupação da fila de recepção.
uint8_t Rv32SpiReceiveLevel(Rv32Spi device);

// Lê a ocupação da fila de transmissão.
uint8_t Rv32SpiTransmitLevel(Rv32Spi device);

// Retira uma palavra recebida e a grava em `value`. Devolve falso se não houver
// dado ou `value` for nulo.
bool Rv32SpiTryRead(Rv32Spi device, uint32_t* value);

// Enfileira uma palavra para transmitir sem esperar. Devolve falso se a fila
// estiver cheia ou o handle for inválido.
bool Rv32SpiTryWrite(Rv32Spi device, uint32_t value);

// Gera o clock de uma palavra liberando a linha MOSI, para só receber. Devolve
// falso se a fila estiver cheia ou o handle for inválido.
bool Rv32SpiTryListen(Rv32Spi device, uint32_t value);

// Eventos persistentes do STATUS que a escrita de 1 limpa (W1C), combináveis
// com OU em Rv32SpiClearEvents.
enum : uint32_t {
    kRv32SpiEventDone = UINT32_C(1) << 5,
    kRv32SpiEventRxOverrun = UINT32_C(1) << 6,
    kRv32SpiEventTxDropped = UINT32_C(1) << 7,
    kRv32SpiEventAll = kRv32SpiEventDone | kRv32SpiEventRxOverrun |
                       kRv32SpiEventTxDropped
};

// Limpa só os eventos pedidos em `events` (kRv32SpiEvent*). Bits fora dos três
// eventos W1C são ignorados e os eventos não pedidos continuam marcados, então
// um evento que chega entre a leitura do status e a limpeza não se perde.
void Rv32SpiClearEvents(Rv32Spi device, uint32_t events);

// Configura o divisor de meio clock do hardware.
void Rv32SpiSetDivider(Rv32Spi device, uint16_t value);

// Habilita ou desabilita a interrupção de dado recebido; o roteamento até a CPU
// é separado.
void Rv32SpiReceiveInterrupt(Rv32Spi device, bool enabled);

// Habilita ou desabilita a interrupção de fila de transmissão vazia; o
// roteamento até a CPU é separado.
void Rv32SpiEmptyInterrupt(Rv32Spi device, bool enabled);

// Habilita ou desabilita a interrupção de transferência concluída; o roteamento
// até a CPU é separado.
void Rv32SpiDoneInterrupt(Rv32Spi device, bool enabled);

// Habilita ou desabilita a interrupção de erro; o roteamento até a CPU é
// separado.
void Rv32SpiErrorInterrupt(Rv32Spi device, bool enabled);

// Configura modo (0 a 3), largura da palavra e ordem dos bits com o barramento
// ocioso, preservando a seleção de escravo e as máscaras de interrupção.
// Devolve falso para argumento inválido ou barramento ocupado.
bool Rv32SpiConfigure(Rv32Spi device, uint8_t mode, uint8_t bits,
                      bool lsb_first);

// Seleciona ou libera a linha de seleção de escravo de número `index` com o
// barramento ocioso. Devolve falso para índice inválido ou barramento ocupado.
bool Rv32SpiSelect(Rv32Spi device, size_t index, bool asserted);

#endif
