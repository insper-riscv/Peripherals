// SPDX-License-Identifier: Apache-2.0
#include "rv32_adxl345.h"

#include <rv32_adxl345_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_ADXL345_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_ADXL345_INSTANCE_COUNT;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32Adxl345Valid(Rv32Adxl345 device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 31;
}

// Devolve a quantidade de instâncias ADXL345 da plataforma.
size_t Rv32Adxl345InstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Adxl345 Rv32Adxl345New(size_t instance) {
    Rv32Adxl345 device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32Adxl345Valid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32Adxl345 device, size_t word) {
    return Rv32Adxl345Valid(device) ? Rv32MmioRead32(device.base + word * 4u)
                                    : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32Adxl345 device, size_t word, uint32_t value) {
    if (Rv32Adxl345Valid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32Adxl345 device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Lê a amostra bruta do eixo X, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345X(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 0); }

// Lê a amostra bruta do eixo Y, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345Y(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 1); }

// Lê a amostra bruta do eixo Z, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345Z(Rv32Adxl345 device) { return (int32_t)ReadReg(device, 2); }

// Diz se há uma transação ativa ou pendente.
bool Rv32Adxl345Busy(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 0)) != 0;
}

// Diz se chegou uma amostra nova desde a última confirmação.
bool Rv32Adxl345SampleReady(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 1)) != 0;
}

// Diz se alguma amostra chegou desde o reset.
bool Rv32Adxl345ValidSample(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 2)) != 0;
}

// Diz se a configuração do dispositivo foi concluída.
bool Rv32Adxl345Configured(Rv32Adxl345 device) {
    return (ReadReg(device, 3) & (UINT32_C(1) << 3)) != 0;
}

// Limpa as flags de amostra e de NACK ou arbitragem do I2C com uma escrita só,
// sem ler, modificar e escrever.
void Rv32Adxl345ClearEvents(Rv32Adxl345 device) {
    WriteReg(device, 3, UINT32_C(50));
}

// Habilita ou desabilita a configuração e a amostragem automáticas do
// dispositivo.
void Rv32Adxl345Enable(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita a interrupção de amostra disponível.
void Rv32Adxl345EnableInterrupt(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Seleciona a operação em resolução total na próxima configuração.
void Rv32Adxl345FullResolution(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Usa a linha externa de dado pronto no lugar da amostragem periódica.
void Rv32Adxl345InterruptTriggered(Rv32Adxl345 device, bool enabled) {
    UpdateReg(device, 4, UINT32_C(32), enabled ? UINT32_C(32) : 0);
}

// Lê o identificador devolvido pelo chip.
uint8_t Rv32Adxl345DeviceId(Rv32Adxl345 device) {
    return (uint8_t)(ReadReg(device, 6) & UINT32_C(255));
}

// Configura o divisor do clock serial; o hardware I2C limita valores abaixo de
// dois.
void Rv32Adxl345SetDivider(Rv32Adxl345 device, uint16_t value) {
    WriteReg(device, 7, value);
}

// Configura a faixa de medição (0 a 3). Devolve falso para valor inválido.
bool Rv32Adxl345SetRange(Rv32Adxl345 device, uint8_t value) {
    if (!Rv32Adxl345Valid(device) || value > 3u) {
        return false;
    }

    UpdateReg(device, 4, UINT32_C(12), (uint32_t)value << 2);

    return true;
}

// Configura a taxa de dados de saída (0 a 15). Devolve falso para valor
// inválido.
bool Rv32Adxl345SetRate(Rv32Adxl345 device, uint8_t value) {
    if (!Rv32Adxl345Valid(device) || value > 15u) {
        return false;
    }

    UpdateReg(device, 4, UINT32_C(3840), (uint32_t)value << 8);

    return true;
}

// Configura o período de amostragem, valor de 1 a 16777215. Devolve falso para
// valor fora da faixa.
bool Rv32Adxl345SetPeriod(Rv32Adxl345 device, uint32_t value) {
    if (!Rv32Adxl345Valid(device) || value > 16777215u || value == 0) {
        return false;
    }

    UpdateReg(device, 5, UINT32_C(16777215), (uint32_t)value << 0);

    return true;
}
