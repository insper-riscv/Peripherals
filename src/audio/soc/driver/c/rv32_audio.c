// SPDX-License-Identifier: Apache-2.0
#include "rv32_audio.h"

#include <rv32_audio_platform.h>

#include "rv32_mmio.h"

// Endereços base de cada instância, vindos do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_AUDIO_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr` porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_AUDIO_INSTANCE_COUNT;

// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32AudioValid(Rv32Audio device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 55;
}

// Devolve a quantidade de instâncias de áudio da plataforma.
size_t Rv32AudioInstanceCount(void) { return kInstanceCount; }

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Audio Rv32AudioNew(size_t instance) {
    Rv32Audio device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32AudioValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra de registrador de índice `word` do dispositivo; devolve 0 se o
// handle for inválido.
static uint32_t ReadReg(Rv32Audio device, size_t word) {
    return Rv32AudioValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra de registrador de índice `word`; não faz nada se o
// handle for inválido.
static void WriteReg(Rv32Audio device, size_t word, uint32_t value) {
    if (Rv32AudioValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` (ler, mascarar, escrever); não
// é atômico, então os chamadores devem ser serializados.
static void UpdateReg(Rv32Audio device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Liga ou desliga a reprodução; a configuração do codec e a política de clock
// continuam explícitas.
void Rv32AudioPlayback(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Liga ou desliga a gravação; a configuração do codec e a política de clock
// continuam explícitas.
void Rv32AudioRecording(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção da fila de reprodução; o roteamento até
// a CPU é separado.
void Rv32AudioTransmitInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção da fila de gravação; o roteamento até a
// CPU é separado.
void Rv32AudioReceiveInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção de erro de áudio; o roteamento até a CPU
// é separado.
void Rv32AudioErrorInterrupt(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Liga ou desliga os clocks de áudio gerados pelo hardware; a política de clock
// continua explícita.
void Rv32AudioClocks(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(32), enabled ? UINT32_C(32) : 0);
}

// Liga ou desliga o gerador de tom de teste.
void Rv32AudioTone(Rv32Audio device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(64), enabled ? UINT32_C(64) : 0);
}

// Diz se a fila de reprodução aceita uma amostra.
bool Rv32AudioTxReady(Rv32Audio device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Diz se a fila de gravação contém uma amostra.
bool Rv32AudioRxReady(Rv32Audio device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Enfileira uma amostra com sinal sem esperar; canais esquerdo e direito se
// alternam. Devolve falso se a fila estiver cheia.
bool Rv32AudioTryWrite(Rv32Audio device, int32_t value) {
    if (!Rv32AudioValid(device) || (ReadReg(device, 1) & UINT32_C(1)) == 0) {
        return false;
    }

    WriteReg(device, 3, (uint32_t)value);

    return true;
}

// Retira uma amostra da fila de gravação, com extensão de sinal, e a grava em
// `value`. Devolve falso se a fila estiver vazia ou `value` for nulo.
bool Rv32AudioTryRead(Rv32Audio device, int32_t* value) {
    if (value == nullptr || (ReadReg(device, 1) & UINT32_C(2)) == 0) {
        return false;
    }

    *value = (int32_t)ReadReg(device, 4);

    return true;
}

// Limpa só o esvaziamento da reprodução, o estouro da gravação e a escrita
// descartada.
void Rv32AudioClearErrors(Rv32Audio device) {
    WriteReg(device, 1, UINT32_C(112));
}

// Lê a capacidade da fila de reprodução informada pelo hardware.
uint16_t Rv32AudioPlaybackDepth(Rv32Audio device) {
    return (uint16_t)(ReadReg(device, 12) & UINT32_C(65535));
}

// Lê a capacidade da fila de gravação informada pelo hardware.
uint16_t Rv32AudioRecordingDepth(Rv32Audio device) {
    return (uint16_t)((ReadReg(device, 12) >> 16) & UINT32_C(65535));
}

// Configura o passo do acumulador do clock mestre, com os clocks desligados.
void Rv32AudioSetXckStep(Rv32Audio device, uint32_t value) {
    WriteReg(device, 6, value);
}

// Configura o módulo do acumulador do clock mestre, com os clocks desligados.
void Rv32AudioSetXckModulus(Rv32Audio device, uint32_t value) {
    WriteReg(device, 7, value);
}

// Configura o divisor do clock de bit, com a reprodução e os clocks parados.
void Rv32AudioSetBitDivider(Rv32Audio device, uint16_t value) {
    WriteReg(device, 8, value);
}

// Configura a quantidade de bits de cada intervalo (slot) do quadro, com a
// reprodução e os clocks parados.
void Rv32AudioSetSlotBits(Rv32Audio device, uint16_t value) {
    WriteReg(device, 9, value);
}

// Configura o meio período do tom de teste, com a reprodução e os clocks
// parados.
void Rv32AudioSetToneHalfPeriod(Rv32Audio device, uint16_t value) {
    WriteReg(device, 10, value);
}

// Configura a amplitude do tom de teste, com a reprodução e os clocks parados.
void Rv32AudioSetToneAmplitude(Rv32Audio device, uint16_t value) {
    WriteReg(device, 11, value);
}

// Seleciona a largura da amostra pelo código (0 a 2); devolve falso para código
// inválido. Serialize as mudanças de estado do hardware.
bool Rv32AudioSetSampleWidth(Rv32Audio device, uint8_t code) {
    if (code > 2 || !Rv32AudioValid(device)) {
        return false;
    }

    UpdateReg(device, 0, 0x300, (uint32_t)code << 8);

    return true;
}
