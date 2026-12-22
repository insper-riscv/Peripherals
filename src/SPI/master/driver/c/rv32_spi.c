// SPDX-License-Identifier: Apache-2.0
#include "rv32_spi.h"

#include <rv32_spi_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_SPI_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_SPI_INSTANCE_COUNT;
// Quantidade de linhas de seleção de escravo de cada instância, vinda do
// cabeçalho de plataforma.
static constexpr uint32_t kSelectCountValues[] = RV32_SPI_SELECT_COUNT;
// Largura máxima da palavra, em bits, de cada instância, vinda do cabeçalho de
// plataforma.
static constexpr uint32_t kWordBitsValues[] = RV32_SPI_WORD_BITS;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores no espaço de endereços, de 1 a 64 linhas de seleção e
// palavra de 1 a 32 bits.
bool Rv32SpiValid(Rv32Spi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23 &&
           (device.select_count > 0 && device.select_count <= 64 &&
            device.word_bits > 0 && device.word_bits <= 32);
}

// Devolve a quantidade de instâncias SPI da plataforma.
size_t Rv32SpiInstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Spi Rv32SpiNew(size_t instance) {
    Rv32Spi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.select_count = kSelectCountValues[instance];
        device.word_bits = kWordBitsValues[instance];
    }

    if (!Rv32SpiValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32Spi device, size_t word) {
    return Rv32SpiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32Spi device, size_t word, uint32_t value) {
    if (Rv32SpiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32Spi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Diz se ainda há transferências enfileiradas ou ativas.
bool Rv32SpiBusy(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

// Diz se a fila de transmissão aceita outra palavra.
bool Rv32SpiTxReady(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 1)) != 0;
}

// Diz se a fila de recepção contém dados.
bool Rv32SpiRxReady(Rv32Spi device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

// Lê a ocupação da fila de recepção.
uint8_t Rv32SpiReceiveLevel(Rv32Spi device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

// Lê a ocupação da fila de transmissão.
uint8_t Rv32SpiTransmitLevel(Rv32Spi device) {
    return (uint8_t)((ReadReg(device, 2) >> 16) & UINT32_C(255));
}

// Retira uma palavra recebida e a grava em `value`. Devolve falso se não houver
// dado ou `value` for nulo.
bool Rv32SpiTryRead(Rv32Spi device, uint32_t* value) {
    if (value == nullptr || (ReadReg(device, 2) & UINT32_C(1)) == 0) {
        return false;
    }

    *value = (uint32_t)ReadReg(device, 1);

    return true;
}

// Enfileira uma palavra para transmitir sem esperar. Devolve falso se a fila
// estiver cheia ou o handle for inválido.
bool Rv32SpiTryWrite(Rv32Spi device, uint32_t value) {
    if (!Rv32SpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

// Gera o clock de uma palavra liberando a linha MOSI, para só receber. Devolve
// falso se a fila estiver cheia ou o handle for inválido.
bool Rv32SpiTryListen(Rv32Spi device, uint32_t value) {
    if (!Rv32SpiValid(device) || (ReadReg(device, 2) & UINT32_C(2)) == 0) {
        return false;
    }

    WriteReg(device, 5, (uint32_t)value);

    return true;
}

// Limpa só os eventos pedidos em `events` (escrita de 1 para limpar).
void Rv32SpiClearEvents(Rv32Spi device, uint32_t events) {
    WriteReg(device, 2, events & kRv32SpiEventAll);
}

// Configura o divisor de meio clock do hardware.
void Rv32SpiSetDivider(Rv32Spi device, uint16_t value) {
    WriteReg(device, 4, value);
}

// Habilita ou desabilita a interrupção de dado recebido; o roteamento até a CPU
// é separado.
void Rv32SpiReceiveInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção de fila de transmissão vazia; o
// roteamento até a CPU é separado.
void Rv32SpiEmptyInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção de transferência concluída; o roteamento
// até a CPU é separado.
void Rv32SpiDoneInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção de erro; o roteamento até a CPU é
// separado.
void Rv32SpiErrorInterrupt(Rv32Spi device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Configura modo (0 a 3), largura da palavra e ordem dos bits com o barramento
// ocioso, preservando a seleção de escravo e as máscaras de interrupção.
// Devolve falso para argumento inválido ou barramento ocupado.
bool Rv32SpiConfigure(Rv32Spi device, uint8_t mode, uint8_t bits,
                      bool lsb_first) {
    if (!Rv32SpiValid(device) || mode > 3 || bits == 0 ||
        bits > device.word_bits || Rv32SpiBusy(device)) {
        return false;
    }

    uint32_t value = ((uint32_t)(mode >> 1) << 5) |
                     ((uint32_t)(mode & 1u) << 6) | ((uint32_t)lsb_first << 7) |
                     ((uint32_t)bits << 8);

    UpdateReg(device, 3, UINT32_C(0x3FE0), value);

    return true;
}

// Seleciona ou libera a linha de seleção de escravo de número `index` com o
// barramento ocioso. Devolve falso para índice inválido ou barramento ocupado.
bool Rv32SpiSelect(Rv32Spi device, size_t index, bool asserted) {
    if (!Rv32SpiValid(device) || index >= device.select_count ||
        Rv32SpiBusy(device)) {
        return false;
    }

    UpdateReg(device, 3, UINT32_C(0x3F0001),
              ((uint32_t)index << 16) | (uint32_t)asserted);

    return true;
}
