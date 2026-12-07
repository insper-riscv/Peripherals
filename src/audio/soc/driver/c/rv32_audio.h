// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_AUDIO_H
#define RV32_AUDIO_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do áudio; construa com Rv32AudioNew, os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Audio;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Audio Rv32AudioNew(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32AudioValid(Rv32Audio device);
// Devolve a quantidade de instâncias de áudio da plataforma.
size_t Rv32AudioInstanceCount(void);

// Liga ou desliga a reprodução; a configuração do codec e a política de clock
// continuam explícitas.
void Rv32AudioPlayback(Rv32Audio device, bool enabled);

// Liga ou desliga a gravação; a configuração do codec e a política de clock
// continuam explícitas.
void Rv32AudioRecording(Rv32Audio device, bool enabled);

// Habilita ou desabilita a interrupção da fila de reprodução; o roteamento até
// a CPU é separado.
void Rv32AudioTransmitInterrupt(Rv32Audio device, bool enabled);

// Habilita ou desabilita a interrupção da fila de gravação; o roteamento até a
// CPU é separado.
void Rv32AudioReceiveInterrupt(Rv32Audio device, bool enabled);

// Habilita ou desabilita a interrupção de erro de áudio; o roteamento até a CPU
// é separado.
void Rv32AudioErrorInterrupt(Rv32Audio device, bool enabled);

// Liga ou desliga os clocks de áudio gerados pelo hardware; a política de clock
// continua explícita.
void Rv32AudioClocks(Rv32Audio device, bool enabled);

// Liga ou desliga o gerador de tom de teste.
void Rv32AudioTone(Rv32Audio device, bool enabled);

// Diz se a fila de reprodução aceita uma amostra.
bool Rv32AudioTxReady(Rv32Audio device);

// Diz se a fila de gravação contém uma amostra.
bool Rv32AudioRxReady(Rv32Audio device);

// Enfileira uma amostra com sinal sem esperar; canais esquerdo e direito se
// alternam. Devolve falso se a fila estiver cheia.
bool Rv32AudioTryWrite(Rv32Audio device, int32_t value);

// Retira uma amostra da fila de gravação, com extensão de sinal, e a grava em
// `value`. Devolve falso se a fila estiver vazia ou `value` for nulo.
bool Rv32AudioTryRead(Rv32Audio device, int32_t* value);

// Limpa só o esvaziamento da reprodução, o estouro da gravação e a escrita
// descartada.
void Rv32AudioClearErrors(Rv32Audio device);

// Lê a capacidade da fila de reprodução informada pelo hardware.
uint16_t Rv32AudioPlaybackDepth(Rv32Audio device);

// Lê a capacidade da fila de gravação informada pelo hardware.
uint16_t Rv32AudioRecordingDepth(Rv32Audio device);

// Configura o passo do acumulador do clock mestre, com os clocks desligados.
void Rv32AudioSetXckStep(Rv32Audio device, uint32_t value);

// Configura o módulo do acumulador do clock mestre, com os clocks desligados.
void Rv32AudioSetXckModulus(Rv32Audio device, uint32_t value);

// Configura o divisor do clock de bit, com a reprodução e os clocks parados.
void Rv32AudioSetBitDivider(Rv32Audio device, uint16_t value);

// Configura a quantidade de bits de cada intervalo (slot) do quadro, com a
// reprodução e os clocks parados.
void Rv32AudioSetSlotBits(Rv32Audio device, uint16_t value);

// Configura o meio período do tom de teste, com a reprodução e os clocks
// parados.
void Rv32AudioSetToneHalfPeriod(Rv32Audio device, uint16_t value);

// Configura a amplitude do tom de teste, com a reprodução e os clocks parados.
void Rv32AudioSetToneAmplitude(Rv32Audio device, uint16_t value);

// Seleciona a largura da amostra pelo código (0 a 2); devolve falso para código
// inválido. Serialize as mudanças de estado do hardware.
bool Rv32AudioSetSampleWidth(Rv32Audio device, uint8_t code);

#endif
