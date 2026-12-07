// SPDX-License-Identifier: Apache-2.0
#include "rv32_wifi.h"

#include <rv32_wifi_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_WIFI_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_WIFI_INSTANCE_COUNT;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32WifiValid(Rv32Wifi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 79;
}

// Devolve a quantidade de instâncias WiFi da plataforma.
size_t Rv32WifiInstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Wifi Rv32WifiNew(size_t instance) {
    Rv32Wifi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32WifiValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32Wifi device, size_t word) {
    return Rv32WifiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32Wifi device, size_t word, uint32_t value) {
    if (Rv32WifiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32Wifi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Libera ou mantém o reset do módulo; a partida do firmware é assíncrona.
void Rv32WifiRun(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Leva o GPIO0 a nível baixo para entrar no bootloader do firmware externo.
void Rv32WifiBootloaderMode(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção da borda de subida do ACK.
void Rv32WifiRiseInterrupt(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção da borda de descida do ACK.
void Rv32WifiFallInterrupt(Rv32Wifi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Lê a linha ACK do módulo já sincronizada.
bool Rv32WifiAcknowledge(Rv32Wifi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Diz se um pulso temporizado de reset do módulo está ativo.
bool Rv32WifiResetting(Rv32Wifi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 3)) != 0;
}

// Limpa as flags de borda de subida e de descida do ACK (escrita de 1 para
// limpar).
void Rv32WifiClearEvents(Rv32Wifi device) { WriteReg(device, 1, UINT32_C(6)); }

// Pede o pulso de reset temporizado pelo hardware; o software não inventa
// espera.
void Rv32WifiResetPulse(Rv32Wifi device) { WriteReg(device, 2, UINT32_C(1)); }

// Diz se o transporte SPI ainda tem trabalho pendente.
bool Rv32WifiSpiBusy(Rv32Wifi device) {
    return (ReadReg(device, 10) & (UINT32_C(1) << 3)) != 0;
}

// Retira um byte do transporte SPI e o grava em `value`. Devolve falso se não
// houver dado ou `value` for nulo.
bool Rv32WifiSpiTryRead(Rv32Wifi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 10) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 9);

    return true;
}

// Enfileira um byte no transporte SPI. Devolve falso se a fila estiver cheia ou
// o handle for inválido.
bool Rv32WifiSpiTryWrite(Rv32Wifi device, uint8_t value) {
    if (!Rv32WifiValid(device) || (ReadReg(device, 10) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 8, (uint32_t)value);

    return true;
}

// Configura o divisor de meio clock do SPI.
void Rv32WifiSpiSetDivider(Rv32Wifi device, uint16_t value) {
    WriteReg(device, 12, value);
}

// Muda a seleção de escravo só com o transporte SPI ocioso. Devolve falso se
// estiver ocupado ou o handle for inválido.
bool Rv32WifiSpiSelect(Rv32Wifi device, bool selected) {
    if (!Rv32WifiValid(device) || Rv32WifiSpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 11, 1, selected ? 1u : 0u);

    return true;
}

// Retira um byte do transporte UART e o grava em `value`. Devolve falso se não
// houver dado ou `value` for nulo.
bool Rv32WifiUartTryRead(Rv32Wifi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 18) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 17);

    return true;
}

// Enfileira um byte no transporte UART. Devolve falso se a fila estiver cheia
// ou o handle for inválido.
bool Rv32WifiUartTryWrite(Rv32Wifi device, uint8_t value) {
    if (!Rv32WifiValid(device) || (ReadReg(device, 18) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 16, (uint32_t)value);

    return true;
}

// Limpa as flags persistentes do transporte SPI (escrita de 1 para limpar).
void Rv32WifiSpiClearEvents(Rv32Wifi device) {
    WriteReg(device, 10, UINT32_C(224));
}

// Limpa as flags de estouro de recepção e de byte descartado na transmissão da
// UART (escrita de 1 para limpar).
void Rv32WifiUartClearErrors(Rv32Wifi device) {
    WriteReg(device, 18, UINT32_C(12));
}
