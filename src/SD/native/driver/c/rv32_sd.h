// SPDX-License-Identifier: Apache-2.0
// Driver C23 do controlador SD nativo.
#ifndef RV32_SD_H
#define RV32_SD_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância. Construa com Rv32SdNew; os campos são estado
// interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Sd;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Sd Rv32SdNew(size_t instance);
// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32SdValid(Rv32Sd device);
// Número de instâncias de SD nativo da plataforma.
size_t Rv32SdInstanceCount(void);

// Lê o estado atual: o motor de comando está ocupado.
bool Rv32SdCommandBusy(Rv32Sd device);

// Lê o estado atual: o motor de dados está ocupado.
bool Rv32SdDataBusy(Rv32Sd device);

// Lê o estado atual: o último comando terminou (CMD_DONE).
bool Rv32SdCommandDone(Rv32Sd device);

// Lê o estado atual: a última transferência de dados terminou (DATA_DONE).
bool Rv32SdDataDone(Rv32Sd device);

// Lê o estado atual: o cartão mantém a linha de dados em ocupado.
bool Rv32SdCardBusy(Rv32Sd device);

// Lê as flags persistentes de erro de comando e de dados.
uint32_t Rv32SdErrors(Rv32Sd device);

// Limpa apenas as flags CMD_DONE e DATA_DONE (W1C).
void Rv32SdClearEvents(Rv32Sd device);

// Limpa apenas as flags de erro de comando e de dados definidas (W1C).
void Rv32SdClearErrors(Rv32Sd device);

// Liga ou desliga o clock do cartão. A negociação com o cartão é separada.
void Rv32SdClockEnable(Rv32Sd device, bool enabled);

// Seleciona o barramento de dados largo (quatro linhas) ou de uma linha. A
// negociação com o cartão é separada.
void Rv32SdWideBus(Rv32Sd device, bool enabled);

// Habilita ou desabilita a interrupção de fim de comando. A negociação com o
// cartão é separada.
void Rv32SdCommandInterrupt(Rv32Sd device, bool enabled);

// Habilita ou desabilita a interrupção de fim de dados. A negociação com o
// cartão é separada.
void Rv32SdDataInterrupt(Rv32Sd device, bool enabled);

// Habilita ou desabilita a interrupção de erro. A negociação com o cartão é
// separada.
void Rv32SdErrorInterrupt(Rv32Sd device, bool enabled);

// Aborta o motor de comando e de dados e solta as linhas, preservando os bits
// de configuração.
void Rv32SdAbort(Rv32Sd device);

// Define o divisor do clock SD para a etapa atual da negociação.
void Rv32SdSetDivider(Rv32Sd device, uint16_t value);

// Define o limite de espera do hardware, em clocks SD. Devolve falso se o
// valor é zero ou grande demais.
bool Rv32SdSetTimeout(Rv32Sd device, uint32_t clocks);

// Envia um comando tipado, sem esconder suposições do protocolo do cartão ou
// de sistema de arquivos. Devolve falso se os argumentos são inválidos ou o
// motor está ocupado.
bool Rv32SdCommand(Rv32Sd device, uint8_t index, uint32_t argument,
                   uint8_t response, bool wait_busy, uint8_t data_direction);

// Lê a palavra 0 da última resposta.
uint32_t Rv32SdResponse0(Rv32Sd device);

// Lê a palavra 1 da última resposta.
uint32_t Rv32SdResponse1(Rv32Sd device);

// Lê a palavra 2 da última resposta.
uint32_t Rv32SdResponse2(Rv32Sd device);

// Lê a palavra 3 da última resposta.
uint32_t Rv32SdResponse3(Rv32Sd device);

// Lê um intervalo do buffer de bloco de 128 palavras, com o motor ocioso.
// Devolve falso se o intervalo é inválido ou o motor está ocupado.
bool Rv32SdReadBuffer(Rv32Sd device, size_t first, uint32_t* words,
                      size_t count);

// Escreve um intervalo do buffer de bloco de 128 palavras, com o motor ocioso.
// Devolve falso se o intervalo é inválido ou o motor está ocupado.
bool Rv32SdWriteBuffer(Rv32Sd device, size_t first, const uint32_t* words,
                       size_t count);

#endif
