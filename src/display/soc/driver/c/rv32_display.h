// SPDX-License-Identifier: Apache-2.0
// Driver C23 do display de sete segmentos.
#ifndef RV32_DISPLAY_H
#define RV32_DISPLAY_H

#include <stddef.h>
#include <stdint.h>

// Identificador de um grupo de dígitos do display: endereço base e quantidade
// de dígitos.
typedef struct {
    uintptr_t base;
    size_t digit_count;
} Rv32Display;

// Cria o identificador a partir do endereço base (não nulo e alinhado) e do
// número de dígitos (1 a 8); argumentos inválidos geram identificador
// inválido.
Rv32Display Rv32DisplayNew(uintptr_t base, size_t digit_count);

// Bytes do banco de registradores de um grupo do display.
static constexpr uint32_t kRv32DisplayGroupBytes = 64U;

// Cria o identificador do grupo `group` de um display cujo primeiro grupo
// começa em `base`; `digit_count` é o número de dígitos do grupo.
Rv32Display Rv32DisplayGroupNew(uintptr_t base, size_t group,
                                size_t digit_count);
// Informa se o identificador tem base e quantidade de dígitos válidas.
bool Rv32DisplayValid(Rv32Display display);
// Escreve o dígito `digit` (zero é o nibble menos significativo) com valor de
// 0 a 15. Usa leitura, modificação e escrita, então deve ser serializada
// contra outros escritores e o hospedeiro.
bool Rv32DisplayWriteDigit(Rv32Display display, size_t digit, uint8_t value);
// Lê o dígito `digit` para `value`; devolve falso se o dígito ou o ponteiro
// são inválidos.
bool Rv32DisplayReadDigit(Rv32Display display, size_t digit, uint8_t* value);
// Escreve a palavra inteira do display, descartando os bits além dos dígitos
// existentes.
void Rv32DisplayWrite(Rv32Display display, uint32_t value);
// Lê a palavra inteira do display; devolve 0 se o identificador é inválido.
uint32_t Rv32DisplayRead(Rv32Display display);

// Construtor gerado a partir da plataforma, sem endereços nem larguras
// escritos na aplicação.
Rv32Display Rv32DisplayPlatformNew(void);

#endif
