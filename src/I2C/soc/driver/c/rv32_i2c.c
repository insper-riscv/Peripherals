// SPDX-License-Identifier: Apache-2.0
#include "rv32_i2c.h"

#include <rv32_i2c_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_I2C_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_I2C_INSTANCE_COUNT;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32I2cValid(Rv32I2c device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23;
}

// Devolve a quantidade de instâncias I2C da plataforma.
size_t Rv32I2cInstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32I2c Rv32I2cNew(size_t instance) {
    Rv32I2c device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32I2cValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32I2c device, size_t word) {
    return Rv32I2cValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32I2c device, size_t word, uint32_t value) {
    if (Rv32I2cValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32I2c device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Liga ou desliga o controlador I2C.
void Rv32I2cEnable(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita a interrupção de comando concluído.
void Rv32I2cDoneInterrupt(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita as interrupções de NACK, perda de arbitragem e comando
// rejeitado.
void Rv32I2cErrorInterrupt(Rv32I2c device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Aborta e libera o barramento, preservando as habilitações de interrupção.
void Rv32I2cAbort(Rv32I2c device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(7)) | (UINT32_C(1) << 3));
}

// Diz se há um comando em execução.
bool Rv32I2cBusy(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 0)) != 0;
}

// Diz se ainda há uma transação aberta no barramento.
bool Rv32I2cBusActive(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 1)) != 0;
}

// Diz se o último comando foi concluído.
bool Rv32I2cDone(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 2)) != 0;
}

// Diz se o escravo deixou de confirmar (NACK).
bool Rv32I2cNack(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 3)) != 0;
}

// Diz se a arbitragem do barramento foi perdida.
bool Rv32I2cArbitrationLost(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 4)) != 0;
}

// Diz se o hardware rejeitou um comando.
bool Rv32I2cRejected(Rv32I2c device) {
    return (ReadReg(device, 5) & (UINT32_C(1) << 5)) != 0;
}

// Limpa só as flags persistentes de conclusão e erro (escrita de 1 para
// limpar).
void Rv32I2cClearEvents(Rv32I2c device) { WriteReg(device, 5, UINT32_C(60)); }

// Configura o divisor do clock I2C; valores abaixo de 2 ou handle inválido
// devolvem falso.
bool Rv32I2cSetDivider(Rv32I2c device, uint16_t divider) {
    if (divider < 2 || !Rv32I2cValid(device)) {
        return false;
    }

    WriteReg(device, 1, divider);

    return true;
}

// Envia uma ação válida de barramento sem esperar. Devolve falso se o
// controlador estiver desabilitado ou ocupado, se a combinação de ações for
// inválida ou se a ação exigir uma transação aberta e não houver.
bool Rv32I2cCommand(Rv32I2c device, uint8_t actions, uint8_t value) {
    if (!Rv32I2cValid(device) || (ReadReg(device, 0) & 1u) == 0 ||
        Rv32I2cBusy(device) || (actions & 0x0Fu) == 0 ||
        (actions & 0xE0u) != 0 || (actions & 0x0Cu) == 0x0Cu ||
        ((actions & 1u) == 0 && !Rv32I2cBusActive(device))) {
        return false;
    }

    WriteReg(device, 5, 60);
    WriteReg(device, 3, value);
    WriteReg(device, 2, actions);

    return true;
}

// Enfileira START seguido da escrita de `value`; o estado desabilitado, ocupado
// ou de barramento fechado pode bloquear a ação.
bool Rv32I2cStartWrite(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 9, value);
}

// Enfileira a escrita de `value` numa transação aberta; o estado desabilitado,
// ocupado ou de barramento fechado pode bloquear a ação.
bool Rv32I2cWriteByte(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 8, value);
}

// Enfileira a escrita de `value` seguida de STOP; o estado desabilitado,
// ocupado ou de barramento fechado pode bloquear a ação.
bool Rv32I2cWriteStop(Rv32I2c device, uint8_t value) {
    return Rv32I2cCommand(device, 10, value);
}

// Enfileira a leitura de um byte com a transação continuando aberta; o byte
// fica disponível em Rv32I2cReceivedByte. O estado desabilitado, ocupado ou de
// barramento fechado pode bloquear a ação.
bool Rv32I2cReadAck(Rv32I2c device) { return Rv32I2cCommand(device, 4, 0); }

// Enfileira a leitura do último byte seguida de STOP; o byte fica disponível em
// Rv32I2cReceivedByte. O estado desabilitado, ocupado ou de barramento fechado
// pode bloquear a ação.
bool Rv32I2cReadStop(Rv32I2c device) { return Rv32I2cCommand(device, 22, 0); }

// Enfileira STOP para encerrar a transação; o estado desabilitado, ocupado ou
// de barramento fechado pode bloquear a ação.
bool Rv32I2cStop(Rv32I2c device) { return Rv32I2cCommand(device, 2, 0); }

// Lê o byte do último comando de leitura concluído.
uint8_t Rv32I2cReceivedByte(Rv32I2c device) {
    return (uint8_t)ReadReg(device, 4);
}
