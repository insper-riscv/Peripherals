// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do mouse PS/2.

#include "rv32_mouse.h"

#include <rv32_mouse_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_MOUSE_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_MOUSE_INSTANCE_COUNT;

// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32MouseValid(Rv32Mouse device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

// Número de instâncias de mouse PS/2 da plataforma.
size_t Rv32MouseInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Mouse Rv32MouseNew(size_t instance) {
    Rv32Mouse device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32MouseValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32Mouse device, size_t word) {
    return Rv32MouseValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32Mouse device, size_t word, uint32_t value) {
    if (Rv32MouseValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32Mouse device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Lê o status uma vez; a leitura limpa as flags NEW, OVERFLOW e ERROR.
uint32_t Rv32MouseReadStatusClear(Rv32Mouse device) {
    return (uint32_t)ReadReg(device, 0);
}

// Consome o deslocamento X acumulado, com sinal.
int32_t Rv32MouseTakeDx(Rv32Mouse device) {
    return (int32_t)ReadReg(device, 1);
}

// Consome o deslocamento Y acumulado, com sinal.
int32_t Rv32MouseTakeDy(Rv32Mouse device) {
    return (int32_t)ReadReg(device, 2);
}

// Lê os bits dos botões esquerdo, direito e do meio, sem limpar o movimento.
uint8_t Rv32MouseButtons(Rv32Mouse device) {
    return (uint8_t)(ReadReg(device, 3) & UINT32_C(7));
}

// Habilita ou desabilita a interrupção de novo pacote; a leitura do status
// limpa a causa.
void Rv32MouseEnableInterrupt(Rv32Mouse device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Reinicia a inicialização do mouse preservando o bit de habilitação da
// interrupção.
void Rv32MouseReinitialize(Rv32Mouse device) {
    WriteReg(device, 4,
             (ReadReg(device, 4) & UINT32_C(1)) | (UINT32_C(1) << 1));
}
