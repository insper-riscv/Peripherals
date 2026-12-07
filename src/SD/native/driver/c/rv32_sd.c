// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do controlador SD nativo.

#include "rv32_sd.h"

#include <rv32_sd_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_SD_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_SD_INSTANCE_COUNT;

// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32SdValid(Rv32Sd device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 51;
}

// Número de instâncias de SD nativo da plataforma.
size_t Rv32SdInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Sd Rv32SdNew(size_t instance) {
    Rv32Sd device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32SdValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32Sd device, size_t word) {
    return Rv32SdValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32Sd device, size_t word, uint32_t value) {
    if (Rv32SdValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32Sd device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Lê o estado atual: o motor de comando está ocupado.
bool Rv32SdCommandBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 0)) != 0;
}

// Lê o estado atual: o motor de dados está ocupado.
bool Rv32SdDataBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 1)) != 0;
}

// Lê o estado atual: o último comando terminou (CMD_DONE).
bool Rv32SdCommandDone(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 2)) != 0;
}

// Lê o estado atual: a última transferência de dados terminou (DATA_DONE).
bool Rv32SdDataDone(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 3)) != 0;
}

// Lê o estado atual: o cartão mantém a linha de dados em ocupado.
bool Rv32SdCardBusy(Rv32Sd device) {
    return (ReadReg(device, 6) & (UINT32_C(1) << 4)) != 0;
}

// Lê as flags persistentes de erro de comando e de dados.
uint32_t Rv32SdErrors(Rv32Sd device) { return (uint32_t)ReadReg(device, 7); }

// Limpa apenas as flags CMD_DONE e DATA_DONE (W1C).
void Rv32SdClearEvents(Rv32Sd device) { WriteReg(device, 6, UINT32_C(12)); }

// Limpa apenas as flags de erro de comando e de dados definidas (W1C).
void Rv32SdClearErrors(Rv32Sd device) { WriteReg(device, 7, UINT32_C(1023)); }

// Liga ou desliga o clock do cartão. A negociação com o cartão é separada.
void Rv32SdClockEnable(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Seleciona o barramento de dados largo (quatro linhas) ou de uma linha. A
// negociação com o cartão é separada.
void Rv32SdWideBus(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção de fim de comando. A negociação com o
// cartão é separada.
void Rv32SdCommandInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção de fim de dados. A negociação com o
// cartão é separada.
void Rv32SdDataInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção de erro. A negociação com o cartão é
// separada.
void Rv32SdErrorInterrupt(Rv32Sd device, bool enabled) {
    UpdateReg(device, 8, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Aborta o motor de comando e de dados e solta as linhas, preservando os bits
// de configuração.
void Rv32SdAbort(Rv32Sd device) {
    WriteReg(device, 8,
             (ReadReg(device, 8) & UINT32_C(31)) | (UINT32_C(1) << 8));
}

// Define o divisor do clock SD para a etapa atual da negociação.
void Rv32SdSetDivider(Rv32Sd device, uint16_t value) {
    WriteReg(device, 9, value);
}

// Define o limite de espera do hardware, em clocks SD. Devolve falso se o
// valor é zero ou grande demais.
bool Rv32SdSetTimeout(Rv32Sd device, uint32_t clocks) {
    if (!Rv32SdValid(device) || clocks == 0 || clocks > 0xFFFFFFu) {
        return false;
    }

    WriteReg(device, 10, clocks);

    return true;
}

// Envia um comando tipado, sem esconder suposições do protocolo do cartão ou
// de sistema de arquivos. Devolve falso se os argumentos são inválidos ou o
// motor está ocupado.
bool Rv32SdCommand(Rv32Sd device, uint8_t index, uint32_t argument,
                   uint8_t response, bool wait_busy, uint8_t data_direction) {
    if (!Rv32SdValid(device) || index > 63 || response > 3 ||
        data_direction > 2 || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    uint32_t value =
        index | ((uint32_t)response << 6) | ((uint32_t)wait_busy << 8);

    if (data_direction != 0) {
        value |= (1u << 9) | ((uint32_t)(data_direction == 2) << 10);
    }

    WriteReg(device, 0, argument);
    WriteReg(device, 1, value);

    return true;
}

// Lê a palavra 0 da última resposta.
uint32_t Rv32SdResponse0(Rv32Sd device) { return (uint32_t)ReadReg(device, 2); }

// Lê a palavra 1 da última resposta.
uint32_t Rv32SdResponse1(Rv32Sd device) { return (uint32_t)ReadReg(device, 3); }

// Lê a palavra 2 da última resposta.
uint32_t Rv32SdResponse2(Rv32Sd device) { return (uint32_t)ReadReg(device, 4); }

// Lê a palavra 3 da última resposta.
uint32_t Rv32SdResponse3(Rv32Sd device) { return (uint32_t)ReadReg(device, 5); }

// Lê um intervalo do buffer de bloco de 128 palavras, com o motor ocioso.
// Devolve falso se o intervalo é inválido ou o motor está ocupado.
bool Rv32SdReadBuffer(Rv32Sd device, size_t first, uint32_t* words,
                      size_t count) {
    if (!Rv32SdValid(device) || words == nullptr || first > 128 ||
        count > 128 - first || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    WriteReg(device, 12, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        words[index] = ReadReg(device, 11);
    }

    return true;
}

// Escreve um intervalo do buffer de bloco de 128 palavras, com o motor ocioso.
// Devolve falso se o intervalo é inválido ou o motor está ocupado.
bool Rv32SdWriteBuffer(Rv32Sd device, size_t first, const uint32_t* words,
                       size_t count) {
    if (!Rv32SdValid(device) || words == nullptr || first > 128 ||
        count > 128 - first || Rv32SdCommandBusy(device) ||
        Rv32SdDataBusy(device)) {
        return false;
    }

    WriteReg(device, 12, (uint32_t)first);

    for (size_t index = 0; index < count; index++) {
        WriteReg(device, 11, words[index]);
    }

    return true;
}
