// SPDX-License-Identifier: Apache-2.0
// Driver C23 do conversor analógico-digital. Os endereços das instâncias
// vêm do mapa da plataforma.
#ifndef RV32_ADC_H
#define RV32_ADC_H

#include <stddef.h>
#include <stdint.h>

// Alça do conversor analógico-digital. Construa com Rv32AdcNew; os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
    uint32_t backend;
    uint32_t channels;
} Rv32Adc;

// Cria a alça da instância de plataforma `instance`, um índice a partir
// de zero e nunca um endereço MMIO. Não faz acesso MMIO nem reseta ou
// habilita o hardware. Instância inexistente ou inválida devolve uma
// alça inválida.
Rv32Adc Rv32AdcNew(size_t instance);
// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32AdcValid(Rv32Adc device);
// Número de instâncias que a plataforma declara.
size_t Rv32AdcInstanceCount(void);

// Número de canais do backend deste conversor. Devolve 0 se a alça é
// inválida.
size_t Rv32AdcChannelCount(Rv32Adc device);

// Informa se uma varredura de conversão está ativa.
bool Rv32AdcBusy(Rv32Adc device);

// Informa se uma varredura terminou desde o último reconhecimento.
bool Rv32AdcDone(Rv32Adc device);

// Habilita ou para as varreduras contínuas. Uma conversão ativa
// termina normalmente.
void Rv32AdcContinuous(Rv32Adc device, bool enabled);

// Habilita a interrupção de fim de varredura, específica do backend.
void Rv32AdcEnableInterrupt(Rv32Adc device, bool enabled);

// Inicia uma varredura sem esperar. Hardware ocupado bloqueia o pedido e
// a função devolve falso.
bool Rv32AdcStart(Rv32Adc device);

// Reconhece só as flags W1C de conclusão e de erro definidas pelo
// backend.
void Rv32AdcClearEvents(Rv32Adc device);

// Lê o canal `index`. No MAX10, esta leitura consome os bits VALID e
// OVERRUN. Devolve 0 se a alça ou o índice são inválidos.
uint32_t Rv32AdcReadChannel(Rv32Adc device, size_t index);

// Escolhe os canais varridos no MAX10 com o conversor parado. Os
// conversores externos sempre varrem os oito canais. Devolve falso nos
// demais casos.
bool Rv32AdcSetMask(Rv32Adc device, uint32_t mask);

// Define o período da varredura contínua do MAX10 com o conversor
// parado. Zero é rejeitado.
bool Rv32AdcSetPeriod(Rv32Adc device, uint32_t cycles);

// Define o divisor serial do conversor externo com o conversor
// parado. Indisponível no MAX10.
bool Rv32AdcSetSerialDivider(Rv32Adc device, uint16_t divider);

#endif
