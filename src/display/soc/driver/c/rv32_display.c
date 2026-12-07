// SPDX-License-Identifier: Apache-2.0
// Acessos voláteis de 32 bits ao registrador do display de sete segmentos.

#include "rv32_display.h"

#include <rv32_display_platform.h>

// Ponteiro volátil para o registrador de dados do display.
static volatile uint32_t* DisplayReg(Rv32Display display) {
    return (volatile uint32_t*)display.base;
}

// Cria o identificador a partir do endereço base (não nulo e alinhado) e do
// número de dígitos (1 a 8); argumentos inválidos geram identificador
// inválido.
Rv32Display Rv32DisplayNew(uintptr_t base, size_t digit_count) {
    Rv32Display display = {0};

    if (base != 0 && base % 4 == 0 && digit_count > 0 && digit_count <= 8) {
        display.base = base;
        display.digit_count = digit_count;
    }

    return display;
}

// Cria o identificador do grupo `group` de um display cujo primeiro grupo
// começa em `base`; devolve identificador inválido se o endereço estouraria.
Rv32Display Rv32DisplayGroupNew(uintptr_t base, size_t group,
                                size_t digit_count) {
    if (base == 0 || group > (UINTPTR_MAX - base) / kRv32DisplayGroupBytes) {
        return Rv32DisplayNew(0, 0);
    }

    return Rv32DisplayNew(base + group * kRv32DisplayGroupBytes, digit_count);
}

// Informa se o identificador tem base e quantidade de dígitos válidas.
bool Rv32DisplayValid(Rv32Display display) {
    return display.base != 0 && display.digit_count > 0;
}

// Escreve a palavra inteira do display, descartando os bits além dos dígitos
// existentes.
void Rv32DisplayWrite(Rv32Display display, uint32_t value) {
    if (Rv32DisplayValid(display)) {
        uint32_t mask = UINT32_MAX >> (32 - 4 * display.digit_count);

        *DisplayReg(display) = value & mask;
    }
}

// Lê a palavra inteira do display; devolve 0 se o identificador é inválido.
uint32_t Rv32DisplayRead(Rv32Display display) {
    return Rv32DisplayValid(display) ? *DisplayReg(display) : 0;
}

// Escreve o dígito `digit` com valor de 0 a 15, preservando os demais; devolve
// falso se os argumentos são inválidos.
bool Rv32DisplayWriteDigit(Rv32Display display, size_t digit, uint8_t value) {
    if (!Rv32DisplayValid(display) || digit >= display.digit_count ||
        value > 15) {
        return false;
    }

    size_t shift = 4 * digit;
    uint32_t word = Rv32DisplayRead(display);
    uint32_t mask = UINT32_C(15) << shift;

    Rv32DisplayWrite(display, (word & ~mask) | ((uint32_t)value << shift));

    return true;
}

// Lê o dígito `digit` para `value`; devolve falso se o dígito ou o ponteiro
// são inválidos.
bool Rv32DisplayReadDigit(Rv32Display display, size_t digit, uint8_t* value) {
    if (!Rv32DisplayValid(display) || digit >= display.digit_count ||
        value == nullptr) {
        return false;
    }

    *value = (uint8_t)((Rv32DisplayRead(display) >> (4 * digit)) & 15);

    return true;
}

// Cria o identificador do display padrão a partir do cabeçalho de plataforma.
Rv32Display Rv32DisplayPlatformNew(void) {
    return Rv32DisplayNew(RV32_DISPLAY_DEFAULT_BASE,
                          RV32_DISPLAY_DEFAULT_DIGIT_COUNT);
}
