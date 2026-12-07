// SPDX-License-Identifier: Apache-2.0
// Driver C23 do framebuffer de vídeo. Os endereços das instâncias vêm do
// mapa da plataforma.
#ifndef RV32_VIDEO_H
#define RV32_VIDEO_H

#include <stddef.h>
#include <stdint.h>

// Alça do framebuffer de vídeo. Construa com Rv32VideoNew; os campos são estado
// interno do driver.
typedef struct {
    uintptr_t base;
    uint32_t framebuffer_offset;
    uint32_t window_bytes;
} Rv32Video;

// Cria a alça da instância de plataforma `instance`, um índice a partir
// de zero e nunca um endereço MMIO. Não faz acesso MMIO nem reseta ou
// habilita o hardware. Instância inexistente ou inválida devolve uma
// alça inválida.
Rv32Video Rv32VideoNew(size_t instance);
// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32VideoValid(Rv32Video device);
// Número de instâncias que a plataforma declara.
size_t Rv32VideoInstanceCount(void);

// Habilita a exibição do framebuffer. A temporização do modo vem do perfil
// do hardware.
void Rv32VideoEnable(Rv32Video device, bool enabled);

// Nível sincronizado atual do sinal de sincronismo vertical.
bool Rv32VideoVerticalSync(Rv32Video device);

// Informa se o intervalo de apagamento vertical sincronizado está
// ativo.
bool Rv32VideoVerticalBlank(Rv32Video device);

// Contador de quadros, incrementado no início do apagamento vertical.
uint32_t Rv32VideoFrameCount(Rv32Video device);

// Largura do framebuffer, imutável.
uint16_t Rv32VideoWidth(Rv32Video device);

// Altura do framebuffer, imutável.
uint16_t Rv32VideoHeight(Rv32Video device);

// Bits de armazenamento por pixel do framebuffer.
uint8_t Rv32VideoPixelBits(Rv32Video device);

// Bits armazenados por canal de cor.
uint8_t Rv32VideoChannelBits(Rv32Video device);

// Informa se este hardware tem paleta indexada.
bool Rv32VideoIndexed(Rv32Video device);

// Capacidade do quadro em palavras, conferida contra a geometria
// imutável e contra a janela da plataforma. Devolve 0 se a geometria
// é inválida ou não cabe na janela.
size_t Rv32VideoWordCount(Rv32Video device);

// Escreve a palavra `index` do framebuffer. Nunca lê de volta, porque
// a memória do framebuffer é só de escrita. Devolve falso se o índice
// está fora do quadro.
bool Rv32VideoWriteWord(Rv32Video device, size_t index, uint32_t value);

// Escreve uma entrada da paleta com componentes RGB de oito bits,
// escalados para a largura de canal do hardware. Devolve falso se
// o hardware não é indexado.
bool Rv32VideoPaletteWrite(Rv32Video device, uint8_t index, uint8_t red,
                           uint8_t green, uint8_t blue);

#endif
