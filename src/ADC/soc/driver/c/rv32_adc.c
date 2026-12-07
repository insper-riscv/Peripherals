// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores do conversor analógico-digital.
#include "rv32_adc.h"

#include <rv32_adc_platform.h>

#include "rv32_mmio.h"

// Endereços base das instâncias, gerados a partir da plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_ADC_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr`
// porque o -Wtype-limits reprova comparar com a contagem zero dos
// cabeçalhos de plataforma de reserva.
static const size_t kInstanceCount = RV32_ADC_INSTANCE_COUNT;
// Backend de cada instância, 0 para conversor externo e 1 para MAX10.
static constexpr uint32_t kBackendValues[] = RV32_ADC_BACKEND;
// Quantidade de canais de cada instância.
static constexpr uint32_t kChannelsValues[] = RV32_ADC_CHANNELS;

// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32AdcValid(Rv32Adc device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 43 &&
           (device.backend <= 1 && device.channels > 0 &&
            device.channels <= (device.backend == 1 ? 18u : 8u) &&
            device.base <= UINTPTR_MAX - (device.backend == 1 ? 103u : 43u));
}

// Número de instâncias que a plataforma declara.
size_t Rv32AdcInstanceCount(void) { return kInstanceCount; }

// Cria a alça da instância `instance`. Não faz acesso MMIO e devolve
// uma alça inválida se a instância não existe ou a configuração é
// inválida.
Rv32Adc Rv32AdcNew(size_t instance) {
    Rv32Adc device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.backend = kBackendValues[instance];
        device.channels = kChannelsValues[instance];
    }

    if (!Rv32AdcValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê o registrador de índice `word`, em palavras de 32 bits. Devolve 0
// se a alça é inválida.
static uint32_t ReadReg(Rv32Adc device, size_t word) {
    return Rv32AdcValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` no registrador de índice `word`. Não faz nada se a
// alça é inválida.
static void WriteReg(Rv32Adc device, size_t word, uint32_t value) {
    if (Rv32AdcValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Troca só os bits de `mask` do registrador `word` por `value`, com
// leitura, modificação e escrita. O chamador serializa os escritores.
static void UpdateReg(Rv32Adc device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Número de canais do backend deste conversor. Devolve 0 se a alça é
// inválida.
size_t Rv32AdcChannelCount(Rv32Adc device) {
    return Rv32AdcValid(device) ? device.channels : 0;
}

// Informa se uma varredura de conversão está ativa.
bool Rv32AdcBusy(Rv32Adc device) {
    return (ReadReg(device, device.backend == 1 ? 3 : 9) & 1u) != 0;
}

// Informa se uma varredura terminou desde o último reconhecimento.
bool Rv32AdcDone(Rv32Adc device) {
    return (ReadReg(device, device.backend == 1 ? 3 : 9) & 2u) != 0;
}

// Habilita ou para as varreduras contínuas. Uma conversão ativa
// termina normalmente.
void Rv32AdcContinuous(Rv32Adc device, bool enabled) {
    UpdateReg(device, device.backend == 1 ? 0 : 8, device.backend == 1 ? 3 : 1,
              enabled ? (device.backend == 1 ? 3 : 1) : 0);
}

// Habilita a interrupção de fim de varredura, específica do backend.
void Rv32AdcEnableInterrupt(Rv32Adc device, bool enabled) {
    uint32_t bit = device.backend == 1 ? 4u : 2u;

    UpdateReg(device, device.backend == 1 ? 0 : 8, bit, enabled ? bit : 0);
}

// Inicia uma varredura sem esperar. Hardware ocupado bloqueia o pedido e
// a função devolve falso.
bool Rv32AdcStart(Rv32Adc device) {
    if (!Rv32AdcValid(device) || Rv32AdcBusy(device)) {
        return false;
    }

    size_t control = device.backend == 1 ? 0u : 8u;
    uint32_t value = ReadReg(device, control);

    WriteReg(device, control, device.backend == 1 ? value | 9u : value | 4u);

    return true;
}

// Reconhece só as flags W1C de conclusão e de erro definidas pelo
// backend.
void Rv32AdcClearEvents(Rv32Adc device) {
    WriteReg(device, device.backend == 1 ? 3 : 9, device.backend == 1 ? 6 : 2);
}

// Lê o canal `index`. No MAX10, esta leitura consome os bits VALID e
// OVERRUN. Devolve 0 se a alça ou o índice são inválidos.
uint32_t Rv32AdcReadChannel(Rv32Adc device, size_t index) {
    if (!Rv32AdcValid(device) || index >= device.channels) {
        return 0;
    }

    uint32_t value = ReadReg(device, device.backend == 1 ? 8u + index : index);

    if (device.backend == 0 && (ReadReg(device, 9) & 4u) != 0) {
        value |= 1u << 12;
    }

    return value & 0x3FFFu;
}

// Escolhe os canais varridos no MAX10 com o conversor parado. Os
// conversores externos sempre varrem os oito canais. Devolve falso nos
// demais casos.
bool Rv32AdcSetMask(Rv32Adc device, uint32_t mask) {
    if (!Rv32AdcValid(device) || device.backend != 1 || mask > 0x3FFFFu ||
        Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 1, mask);

    return true;
}

// Define o período da varredura contínua do MAX10 com o conversor
// parado. Zero é rejeitado.
bool Rv32AdcSetPeriod(Rv32Adc device, uint32_t cycles) {
    if (!Rv32AdcValid(device) || device.backend != 1 || cycles == 0 ||
        Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 2, cycles);

    return true;
}

// Define o divisor serial do conversor externo com o conversor
// parado. Indisponível no MAX10.
bool Rv32AdcSetSerialDivider(Rv32Adc device, uint16_t divider) {
    if (!Rv32AdcValid(device) || device.backend != 0 || Rv32AdcBusy(device)) {
        return false;
    }

    WriteReg(device, 10, divider);

    return true;
}
