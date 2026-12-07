// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores do receptor de captura MIPI.
#include "rv32_mipi.h"

#include <rv32_mipi_platform.h>

#include "rv32_mmio.h"

// Endereços base das instâncias, gerados a partir da plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_MIPI_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr`
// porque o -Wtype-limits reprova comparar com a contagem zero dos
// cabeçalhos de plataforma de reserva.
static const size_t kInstanceCount = RV32_MIPI_INSTANCE_COUNT;

// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32MipiValid(Rv32Mipi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 39;
}

// Número de instâncias que a plataforma declara.
size_t Rv32MipiInstanceCount(void) { return kInstanceCount; }

// Cria a alça da instância `instance`. Não faz acesso MMIO e devolve
// uma alça inválida se a instância não existe ou a configuração é
// inválida.
Rv32Mipi Rv32MipiNew(size_t instance) {
    Rv32Mipi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32MipiValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê o registrador de índice `word`, em palavras de 32 bits. Devolve 0
// se a alça é inválida.
static uint32_t ReadReg(Rv32Mipi device, size_t word) {
    return Rv32MipiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` no registrador de índice `word`. Não faz nada se a
// alça é inválida.
static void WriteReg(Rv32Mipi device, size_t word, uint32_t value) {
    if (Rv32MipiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Troca só os bits de `mask` do registrador `word` por `value`, com
// leitura, modificação e escrita. O chamador serializa os escritores.
static void UpdateReg(Rv32Mipi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Libera o reset do receptor externo e habilita seu domínio de clock.
void Rv32MipiEnable(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita a interrupção de quadro pronto.
void Rv32MipiFrameInterrupt(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita a interrupção de erro do receptor.
void Rv32MipiErrorInterrupt(Rv32Mipi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Informa se há uma captura em andamento.
bool Rv32MipiBusy(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Informa se há um quadro completo disponível.
bool Rv32MipiReady(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Informa se há um erro de captura pendente.
bool Rv32MipiHasError(Rv32Mipi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

// Reconhece as flags de quadro pronto e de erro com escritas W1C.
void Rv32MipiClearEvents(Rv32Mipi device) { WriteReg(device, 1, UINT32_C(6)); }

// Número de quadros completos capturados.
uint32_t Rv32MipiFrameCount(Rv32Mipi device) {
    return (uint32_t)ReadReg(device, 2);
}

// Largura do quadro em bytes por linha.
uint16_t Rv32MipiWidth(Rv32Mipi device) {
    return (uint16_t)(ReadReg(device, 4) & UINT32_C(65535));
}

// Altura do quadro em linhas.
uint16_t Rv32MipiHeight(Rv32Mipi device) {
    return (uint16_t)((ReadReg(device, 4) >> 16) & UINT32_C(65535));
}

// Pede uma captura. Receptor desabilitado ou ocupado bloqueia o pedido
// e a função devolve falso.
bool Rv32MipiStart(Rv32Mipi device) {
    if (!Rv32MipiValid(device) || Rv32MipiBusy(device) ||
        (ReadReg(device, 0) & 8u) == 0) {
        return false;
    }

    WriteReg(device, 0, (ReadReg(device, 0) & 14u) | 1u);

    return true;
}

// Capacidade da memória de quadro, em palavras de 32 bits, calculada
// da geometria atual.
size_t Rv32MipiWordCount(Rv32Mipi device) {
    return ((size_t)Rv32MipiWidth(device) * Rv32MipiHeight(device) + 3u) / 4u;
}

// Lê `count` palavras do quadro a partir de `first` enquanto a captura
// está parada. Devolve falso se os argumentos são inválidos ou se há
// captura em andamento. Não inventa tempo de acomodação.
bool Rv32MipiReadWords(Rv32Mipi device, size_t first, uint32_t* words,
                       size_t count) {
    size_t capacity = Rv32MipiWordCount(device);

    if (!Rv32MipiValid(device) || words == nullptr || Rv32MipiBusy(device) ||
        first > capacity || count > capacity - first) {
        return false;
    }

    WriteReg(device, 5, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 6);
    }

    return true;
}

// Escolhe o tipo de dado do pacote longo (de 16 a 63) e o passo de
// linha, que não pode ser zero, com a captura parada. Devolve falso
// se o argumento é inválido ou o receptor está ocupado.
bool Rv32MipiConfigure(Rv32Mipi device, uint8_t data_type, uint8_t line_step) {
    if (!Rv32MipiValid(device) || data_type < 16 || data_type > 63 ||
        line_step == 0 || Rv32MipiBusy(device)) {
        return false;
    }

    WriteReg(device, 3, data_type | ((uint32_t)line_step << 8));

    return true;
}

// Zera os contadores saturantes de ECC, CRC e descartes com uma
// escrita de zero.
void Rv32MipiClearErrorCounts(Rv32Mipi device) {
    WriteReg(device, 8, UINT32_C(0));
}
