// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_WIFI_H
#define RV32_WIFI_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do módulo WiFi; construa com Rv32WifiNew, os campos
// são estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Wifi;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Wifi Rv32WifiNew(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32WifiValid(Rv32Wifi device);
// Devolve a quantidade de instâncias WiFi da plataforma.
size_t Rv32WifiInstanceCount(void);

// Libera ou mantém o reset do módulo; a partida do firmware é assíncrona.
void Rv32WifiRun(Rv32Wifi device, bool enabled);

// Leva o GPIO0 a nível baixo para entrar no bootloader do firmware externo.
void Rv32WifiBootloaderMode(Rv32Wifi device, bool enabled);

// Habilita ou desabilita a interrupção da borda de subida do ACK.
void Rv32WifiRiseInterrupt(Rv32Wifi device, bool enabled);

// Habilita ou desabilita a interrupção da borda de descida do ACK.
void Rv32WifiFallInterrupt(Rv32Wifi device, bool enabled);

// Lê a linha ACK do módulo já sincronizada.
bool Rv32WifiAcknowledge(Rv32Wifi device);

// Diz se um pulso temporizado de reset do módulo está ativo.
bool Rv32WifiResetting(Rv32Wifi device);

// Limpa as flags de borda de subida e de descida do ACK (escrita de 1 para
// limpar).
void Rv32WifiClearEvents(Rv32Wifi device);

// Pede o pulso de reset temporizado pelo hardware; o software não inventa
// espera.
void Rv32WifiResetPulse(Rv32Wifi device);

// Diz se o transporte SPI ainda tem trabalho pendente.
bool Rv32WifiSpiBusy(Rv32Wifi device);

// Retira um byte do transporte SPI e o grava em `value`. Devolve falso se não
// houver dado ou `value` for nulo.
bool Rv32WifiSpiTryRead(Rv32Wifi device, uint8_t* value);

// Enfileira um byte no transporte SPI. Devolve falso se a fila estiver cheia ou
// o handle for inválido.
bool Rv32WifiSpiTryWrite(Rv32Wifi device, uint8_t value);

// Configura o divisor de meio clock do SPI.
void Rv32WifiSpiSetDivider(Rv32Wifi device, uint16_t value);

// Muda a seleção de escravo só com o transporte SPI ocioso. Devolve falso se
// estiver ocupado ou o handle for inválido.
bool Rv32WifiSpiSelect(Rv32Wifi device, bool selected);

// Retira um byte do transporte UART e o grava em `value`. Devolve falso se não
// houver dado ou `value` for nulo.
bool Rv32WifiUartTryRead(Rv32Wifi device, uint8_t* value);

// Enfileira um byte no transporte UART. Devolve falso se a fila estiver cheia
// ou o handle for inválido.
bool Rv32WifiUartTryWrite(Rv32Wifi device, uint8_t value);

// Limpa as flags persistentes do transporte SPI (escrita de 1 para limpar).
void Rv32WifiSpiClearEvents(Rv32Wifi device);

// Limpa as flags de estouro de recepção e de byte descartado na transmissão da
// UART (escrita de 1 para limpar).
void Rv32WifiUartClearErrors(Rv32Wifi device);

#endif
