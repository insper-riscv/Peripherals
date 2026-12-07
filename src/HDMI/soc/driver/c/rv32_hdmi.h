// SPDX-License-Identifier: Apache-2.0
// Driver C23 do HDMI.
#ifndef RV32_HDMI_H
#define RV32_HDMI_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância. Construa com Rv32HdmiNew; os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
    uint32_t framebuffer_offset;
    uint32_t window_bytes;
} Rv32Hdmi;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Hdmi Rv32HdmiNew(size_t instance);
// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32HdmiValid(Rv32Hdmi device);
// Número de instâncias de HDMI da plataforma.
size_t Rv32HdmiInstanceCount(void);

// Liga ou desliga o framebuffer de vídeo; a temporização do modo vem do perfil
// do hardware.
void Rv32HdmiEnable(Rv32Hdmi device, bool enabled);

// Nível atual, já sincronizado, do sinal de sincronismo vertical.
bool Rv32HdmiVerticalSync(Rv32Hdmi device);

// Indica se o intervalo de apagamento vertical está ativo, já sincronizado.
bool Rv32HdmiVerticalBlank(Rv32Hdmi device);

// Contador de quadros, incrementado no início do apagamento vertical.
uint32_t Rv32HdmiFrameCount(Rv32Hdmi device);

// Largura imutável do framebuffer, em pixels.
uint16_t Rv32HdmiWidth(Rv32Hdmi device);

// Altura imutável do framebuffer, em pixels.
uint16_t Rv32HdmiHeight(Rv32Hdmi device);

// Bits de armazenamento por pixel no framebuffer.
uint8_t Rv32HdmiPixelBits(Rv32Hdmi device);

// Bits armazenados por canal de cor.
uint8_t Rv32HdmiChannelBits(Rv32Hdmi device);

// Indica se este hardware tem paleta indexada.
bool Rv32HdmiIndexed(Rv32Hdmi device);

// Capacidade do quadro em palavras de 32 bits, conferida contra a geometria
// imutável e a janela da plataforma; devolve 0 se o formato é inválido ou não
// cabe.
size_t Rv32HdmiWordCount(Rv32Hdmi device);

// Escreve a palavra numerada `index` do framebuffer; nunca lê de volta, pois a
// memória do framebuffer é só de escrita. Devolve falso se o índice está fora
// do quadro.
bool Rv32HdmiWriteWord(Rv32Hdmi device, size_t index, uint32_t value);

// Escreve uma entrada da paleta com componentes RGB de oito bits, reduzidos
// para a largura de canal do hardware. Devolve falso se o hardware não é
// indexado.
bool Rv32HdmiPaletteWrite(Rv32Hdmi device, uint8_t index, uint8_t red,
                          uint8_t green, uint8_t blue);

// Lê o modo de vídeo e a polaridade dos sincronismos do hardware.
uint32_t Rv32HdmiMode(Rv32Hdmi device);

// Lê o clock de pixel declarado do modo, em kHz; não é um clock medido na
// FPGA.
uint32_t Rv32HdmiPixelClockKhz(Rv32Hdmi device);

// Interrupção do transmissor externo, ou HPD no caso de TMDS direto.
bool Rv32HdmiTransmitterInterrupt(Rv32Hdmi device);

// Indica se o sequenciador de inicialização do transmissor está ativo.
bool Rv32HdmiInitializing(Rv32Hdmi device);

// Indica se a tabela de inicialização terminou.
bool Rv32HdmiInitialized(Rv32Hdmi device);

// Indica se uma escrita da tabela no transmissor não foi reconhecida.
bool Rv32HdmiInitializationNack(Rv32Hdmi device);

// Indica se este hardware inclui o sequenciador de inicialização do
// transmissor.
bool Rv32HdmiHasInitialization(Rv32Hdmi device);

// Habilita ou desabilita a interrupção de fim de quadro.
void Rv32HdmiFrameInterrupt(Rv32Hdmi device, bool enabled);

// Habilita ou desabilita a interrupção externa ou de borda de hot-plug.
void Rv32HdmiTransmitterIrqEnable(Rv32Hdmi device, bool enabled);

// Limpa apenas os eventos de quadro e de borda do transmissor.
void Rv32HdmiClearEvents(Rv32Hdmi device);

// Reinicia a tabela de inicialização fornecida pela plataforma; TMDS direto
// não tem transmissor externo a inicializar. Devolve falso se não há
// sequenciador ou ele está ocupado.
bool Rv32HdmiRestartInitialization(Rv32Hdmi device);

#endif
