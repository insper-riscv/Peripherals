// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores do receptor de captura de TV.
#include "rv32_tv.h"

#include <rv32_tv_platform.h>

#include "rv32_mmio.h"

// Endereços base das instâncias, gerados a partir da plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_TV_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr`
// porque o -Wtype-limits reprova comparar com a contagem zero dos
// cabeçalhos de plataforma de reserva.
static const size_t kInstanceCount = RV32_TV_INSTANCE_COUNT;

// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32TvValid(Rv32Tv device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 35;
}

// Número de instâncias que a plataforma declara.
size_t Rv32TvInstanceCount(void) { return kInstanceCount; }

// Cria a alça da instância `instance`. Não faz acesso MMIO e devolve
// uma alça inválida se a instância não existe ou a configuração é
// inválida.
Rv32Tv Rv32TvNew(size_t instance) {
    Rv32Tv device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32TvValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê o registrador de índice `word`, em palavras de 32 bits. Devolve 0
// se a alça é inválida.
static uint32_t ReadReg(Rv32Tv device, size_t word) {
    return Rv32TvValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` no registrador de índice `word`. Não faz nada se a
// alça é inválida.
static void WriteReg(Rv32Tv device, size_t word, uint32_t value) {
    if (Rv32TvValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Troca só os bits de `mask` do registrador `word` por `value`, com
// leitura, modificação e escrita. O chamador serializa os escritores.
static void UpdateReg(Rv32Tv device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Libera o reset do receptor externo e habilita seu domínio de clock.
void Rv32TvEnable(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita a interrupção de quadro pronto.
void Rv32TvFrameInterrupt(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita a interrupção de erro do receptor.
void Rv32TvErrorInterrupt(Rv32Tv device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Informa se há uma captura em andamento.
bool Rv32TvBusy(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Informa se há um quadro completo disponível.
bool Rv32TvReady(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Informa se há um erro de captura pendente.
bool Rv32TvHasError(Rv32Tv device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

// Reconhece as flags de quadro pronto e de erro com escritas W1C.
void Rv32TvClearEvents(Rv32Tv device) { WriteReg(device, 1, UINT32_C(6)); }

// Número de quadros completos capturados.
uint32_t Rv32TvFrameCount(Rv32Tv device) {
    return (uint32_t)ReadReg(device, 2);
}

// Largura do quadro em pixels.
uint16_t Rv32TvWidth(Rv32Tv device) {
    return (uint16_t)(ReadReg(device, 5) & UINT32_C(65535));
}

// Altura do quadro em linhas.
uint16_t Rv32TvHeight(Rv32Tv device) {
    return (uint16_t)((ReadReg(device, 5) >> 16) & UINT32_C(65535));
}

// Pede uma captura. Receptor desabilitado ou ocupado bloqueia o pedido
// e a função devolve falso.
bool Rv32TvStart(Rv32Tv device) {
    if (!Rv32TvValid(device) || Rv32TvBusy(device) ||
        (ReadReg(device, 0) & 8u) == 0) {
        return false;
    }

    WriteReg(device, 0, (ReadReg(device, 0) & 14u) | 1u);

    return true;
}

// Capacidade da memória de quadro, em palavras de 32 bits, calculada
// da geometria atual.
size_t Rv32TvWordCount(Rv32Tv device) {
    return ((size_t)Rv32TvWidth(device) * Rv32TvHeight(device) + 1u) / 2u;
}

// Lê `count` palavras do quadro a partir de `first` enquanto a captura
// está parada. Devolve falso se os argumentos são inválidos ou se há
// captura em andamento. Não inventa tempo de acomodação.
bool Rv32TvReadWords(Rv32Tv device, size_t first, uint32_t* words,
                     size_t count) {
    size_t capacity = Rv32TvWordCount(device);

    if (!Rv32TvValid(device) || words == nullptr || Rv32TvBusy(device) ||
        first > capacity || count > capacity - first) {
        return false;
    }

    WriteReg(device, 6, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 7);
    }

    return true;
}

// Define os fatores de decimação em X e Y, que não podem ser zero,
// com a captura parada. Devolve falso se algum é zero ou se há
// captura em andamento.
bool Rv32TvSetDecimation(Rv32Tv device, uint8_t x, uint8_t y) {
    if (!Rv32TvValid(device) || x == 0 || y == 0 || Rv32TvBusy(device)) {
        return false;
    }

    WriteReg(device, 3, x | ((uint32_t)y << 8));

    return true;
}
