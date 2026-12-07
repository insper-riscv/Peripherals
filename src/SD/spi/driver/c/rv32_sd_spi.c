// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do SD por SPI.

#include "rv32_sd_spi.h"

#include <rv32_sd_spi_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_SD_SPI_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_SD_SPI_INSTANCE_COUNT;

// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32SdSpiValid(Rv32SdSpi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19;
}

// Número de instâncias de SD por SPI da plataforma.
size_t Rv32SdSpiInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32SdSpi Rv32SdSpiNew(size_t instance) {
    Rv32SdSpi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32SdSpiValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32SdSpi device, size_t word) {
    return Rv32SdSpiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32SdSpi device, size_t word, uint32_t value) {
    if (Rv32SdSpiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32SdSpi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Indica se ainda há transferências enfileiradas ou em andamento.
bool Rv32SdSpiBusy(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

// Indica se a fila de transmissão aceita mais uma palavra.
bool Rv32SdSpiTxReady(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 1)) != 0;
}

// Indica se a fila de recepção tem dados.
bool Rv32SdSpiRxReady(Rv32SdSpi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

// Ocupação da fila de recepção.
uint8_t Rv32SdSpiReceiveLevel(Rv32SdSpi device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

// Ocupação da fila de transmissão.
uint8_t Rv32SdSpiTransmitLevel(Rv32SdSpi device) {
    return (uint8_t)((ReadReg(device, 2) >> 16) & UINT32_C(255));
}

// Retira uma palavra recebida e a grava em `value`; devolve falso se não há
// dado.
bool Rv32SdSpiTryRead(Rv32SdSpi device, uint8_t* value) {
    if (value == nullptr || (ReadReg(device, 2) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint8_t)ReadReg(device, 1);

    return true;
}

// Enfileira uma palavra sem esperar; devolve falso se a fila de transmissão
// está cheia.
bool Rv32SdSpiTryWrite(Rv32SdSpi device, uint8_t value) {
    if (!Rv32SdSpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

// Limpa apenas DONE, RX_OVERRUN e TX_DROPPED (W1C).
void Rv32SdSpiClearEvents(Rv32SdSpi device) {
    WriteReg(device, 2, UINT32_C(224));
}

// Define o divisor de meio período do clock SPI no hardware.
void Rv32SdSpiSetDivider(Rv32SdSpi device, uint16_t value) {
    WriteReg(device, 4, value);
}

// Habilita ou desabilita a interrupção de recepção. O roteamento até a CPU é
// separado.
void Rv32SdSpiReceiveInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção de fila de transmissão vazia. O
// roteamento até a CPU é separado.
void Rv32SdSpiEmptyInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção de fim de transferência. O roteamento
// até a CPU é separado.
void Rv32SdSpiDoneInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção de erro. O roteamento até a CPU é
// separado.
void Rv32SdSpiErrorInterrupt(Rv32SdSpi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Ativa ou solta a linha de seleção do cartão SD. Espere o ocioso antes de
// mudá-la; devolve falso se está ocupado.
bool Rv32SdSpiSelect(Rv32SdSpi device, bool enabled) {
    if (!Rv32SdSpiValid(device) || Rv32SdSpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 3, 1, enabled ? 1u : 0u);

    return true;
}
