// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do teclado PS/2.

#include "rv32_keyboard.h"

#include <rv32_keyboard_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_KEYBOARD_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_KEYBOARD_INSTANCE_COUNT;

// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32KeyboardValid(Rv32Keyboard device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 15;
}

// Número de instâncias de teclado PS/2 da plataforma.
size_t Rv32KeyboardInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Keyboard Rv32KeyboardNew(size_t instance) {
    Rv32Keyboard device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32KeyboardValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32Keyboard device, size_t word) {
    return Rv32KeyboardValid(device) ? Rv32MmioRead32(device.base + word * 4u)
                                     : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32Keyboard device, size_t word, uint32_t value) {
    if (Rv32KeyboardValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32Keyboard device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Retira um byte de código de varredura do conjunto 2 e o grava em `value`;
// devolve falso se a fila está vazia.
bool Rv32KeyboardTryRead(Rv32Keyboard device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 0);

    return true;
}

// Envia um comando ao teclado somente se o transmissor está pronto; devolve
// falso caso contrário.
bool Rv32KeyboardTryCommand(Rv32Keyboard device, uint8_t value) {
    if (!Rv32KeyboardValid(device) || (ReadReg(device, 1) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 2, (uint32_t)value);

    return true;
}

// Quantidade de bytes de código de varredura na fila.
uint8_t Rv32KeyboardQueueLevel(Rv32Keyboard device) {
    return (uint8_t)((ReadReg(device, 1) >> 8) & UINT32_C(255));
}

// Indica se há um byte de código de varredura disponível.
bool Rv32KeyboardReady(Rv32Keyboard device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Habilita ou desabilita a interrupção de recepção de código de varredura.
void Rv32KeyboardReceiveInterrupt(Rv32Keyboard device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita as interrupções de erro de quadro e de estouro.
void Rv32KeyboardErrorInterrupt(Rv32Keyboard device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Limpa apenas o estouro de recepção, o erro de recepção e o comando
// descartado.
void Rv32KeyboardClearErrors(Rv32Keyboard device) {
    WriteReg(device, 1, UINT32_C(44));
}
