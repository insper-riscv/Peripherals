// SPDX-License-Identifier: Apache-2.0
#include "rv32_ir.h"

#include <rv32_ir_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_IR_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_IR_INSTANCE_COUNT;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32IrValid(Rv32Ir device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

// Devolve a quantidade de instâncias IR da plataforma.
size_t Rv32IrInstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Ir Rv32IrNew(size_t instance) {
    Rv32Ir device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32IrValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32Ir device, size_t word) {
    return Rv32IrValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32Ir device, size_t word, uint32_t value) {
    if (Rv32IrValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32Ir device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Habilita ou desabilita a recepção sem descartar os quadros pendentes.
void Rv32IrEnable(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita a interrupção de quadro disponível.
void Rv32IrFrameInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita as interrupções de quadro malformado e de estouro.
void Rv32IrErrorInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Aceita ou recusa os endereços NEC estendidos de 16 bits.
void Rv32IrExtendedAddresses(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção de medida bruta de tempo.
void Rv32IrRawInterrupt(Rv32Ir device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Descarta os quadros enfileirados sem alterar as habilitações.
void Rv32IrFlush(Rv32Ir device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(31)) | (UINT32_C(1) << 5));
}

// Diz se há um quadro NEC completo na fila.
bool Rv32IrReady(Rv32Ir device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Limpa só as flags pedidas em `events` (escrita de 1 para limpar).
void Rv32IrClearEvents(Rv32Ir device, uint32_t events) {
    WriteReg(device, 1, events & kRv32IrEventAll);
}

// Retira um quadro NEC empacotado da fila e o grava em `value`. Devolve falso
// se a fila estiver vazia ou `value` for nulo.
bool Rv32IrTryRead(Rv32Ir device, uint32_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint32_t)ReadReg(device, 2);

    return true;
}

// Lê a duração, em ciclos, da marca infravermelha mais recente.
uint32_t Rv32IrRawMarkCycles(Rv32Ir device) {
    return (uint32_t)ReadReg(device, 3);
}

// Lê a duração, em ciclos, do espaço infravermelho mais recente.
uint32_t Rv32IrRawSpaceCycles(Rv32Ir device) {
    return (uint32_t)ReadReg(device, 4);
}
