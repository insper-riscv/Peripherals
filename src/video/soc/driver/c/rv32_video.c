// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores e à memória do framebuffer de vídeo.
#include "rv32_video.h"

#include <rv32_video_platform.h>

#include "rv32_mmio.h"

// Endereços base das instâncias, gerados a partir da plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_VIDEO_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr`
// porque o -Wtype-limits reprova comparar com a contagem zero dos
// cabeçalhos de plataforma de reserva.
static const size_t kInstanceCount = RV32_VIDEO_INSTANCE_COUNT;
// Deslocamento do framebuffer na janela de cada instância, em bytes.
static constexpr uint32_t kFramebufferOffsetValues[] =
    RV32_VIDEO_FRAMEBUFFER_OFFSET;
// Tamanho da janela MMIO de cada instância, em bytes.
static constexpr uint32_t kWindowBytesValues[] = RV32_VIDEO_WINDOW_BYTES;

// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32VideoValid(Rv32Video device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 19 &&
           (device.framebuffer_offset >= 2048 &&
            device.window_bytes > device.framebuffer_offset &&
            device.base <= UINTPTR_MAX - device.window_bytes);
}

// Número de instâncias que a plataforma declara.
size_t Rv32VideoInstanceCount(void) { return kInstanceCount; }

// Cria a alça da instância `instance`. Não faz acesso MMIO e devolve
// uma alça inválida se a instância não existe ou a configuração é
// inválida.
Rv32Video Rv32VideoNew(size_t instance) {
    Rv32Video device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.framebuffer_offset = kFramebufferOffsetValues[instance];
        device.window_bytes = kWindowBytesValues[instance];
    }

    if (!Rv32VideoValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê o registrador de índice `word`, em palavras de 32 bits. Devolve 0
// se a alça é inválida.
static uint32_t ReadReg(Rv32Video device, size_t word) {
    return Rv32VideoValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` no registrador de índice `word`. Não faz nada se a
// alça é inválida.
static void WriteReg(Rv32Video device, size_t word, uint32_t value) {
    if (Rv32VideoValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Troca só os bits de `mask` do registrador `word` por `value`, com
// leitura, modificação e escrita. O chamador serializa os escritores.
static void UpdateReg(Rv32Video device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Habilita a exibição do framebuffer. A temporização do modo vem do perfil
// do hardware.
void Rv32VideoEnable(Rv32Video device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Nível sincronizado atual do sinal de sincronismo vertical.
bool Rv32VideoVerticalSync(Rv32Video device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Informa se o intervalo de apagamento vertical sincronizado está
// ativo.
bool Rv32VideoVerticalBlank(Rv32Video device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Contador de quadros, incrementado no início do apagamento vertical.
uint32_t Rv32VideoFrameCount(Rv32Video device) {
    return (uint32_t)ReadReg(device, 2);
}

// Largura do framebuffer, imutável.
uint16_t Rv32VideoWidth(Rv32Video device) {
    return (uint16_t)(ReadReg(device, 3) & UINT32_C(65535));
}

// Altura do framebuffer, imutável.
uint16_t Rv32VideoHeight(Rv32Video device) {
    return (uint16_t)((ReadReg(device, 3) >> 16) & UINT32_C(65535));
}

// Bits de armazenamento por pixel do framebuffer.
uint8_t Rv32VideoPixelBits(Rv32Video device) {
    return (uint8_t)(ReadReg(device, 4) & UINT32_C(255));
}

// Bits armazenados por canal de cor.
uint8_t Rv32VideoChannelBits(Rv32Video device) {
    return (uint8_t)((ReadReg(device, 4) >> 16) & UINT32_C(255));
}

// Informa se este hardware tem paleta indexada.
bool Rv32VideoIndexed(Rv32Video device) {
    return (ReadReg(device, 4) & (UINT32_C(1) << 24)) != 0;
}

// Capacidade do quadro em palavras, conferida contra a geometria
// imutável e contra a janela da plataforma. Devolve 0 se a geometria
// é inválida ou não cabe na janela.
size_t Rv32VideoWordCount(Rv32Video device) {
    uint32_t bits = Rv32VideoPixelBits(device);
    uint32_t width = Rv32VideoWidth(device);
    uint32_t height = Rv32VideoHeight(device);

    if ((bits != 8 && bits != 16 && bits != 32) || width == 0 || height == 0 ||
        !Rv32VideoValid(device)) {
        return 0;
    }

    uint64_t count = (((uint64_t)width * bits + 31u) / 32u) * height;
    size_t capacity = (device.window_bytes - device.framebuffer_offset) / 4u;

    return count <= capacity ? (size_t)count : 0;
}

// Escreve a palavra `index` do framebuffer. Nunca lê de volta, porque
// a memória do framebuffer é só de escrita. Devolve falso se o índice
// está fora do quadro.
bool Rv32VideoWriteWord(Rv32Video device, size_t index, uint32_t value) {
    if (!Rv32VideoValid(device) || index >= Rv32VideoWordCount(device)) {
        return false;
    }

    Rv32MmioWrite32(device.base + device.framebuffer_offset + 4u * index,
                    value);

    return true;
}

// Escreve uma entrada da paleta com componentes RGB de oito bits,
// escalados para a largura de canal do hardware. Devolve falso se
// o hardware não é indexado.
bool Rv32VideoPaletteWrite(Rv32Video device, uint8_t index, uint8_t red,
                           uint8_t green, uint8_t blue) {
    uint8_t bits = Rv32VideoChannelBits(device);

    if (!Rv32VideoValid(device) || !Rv32VideoIndexed(device) || bits == 0 ||
        bits > 10) {
        return false;
    }

    uint32_t maximum = (UINT32_C(1) << bits) - 1u;
    uint32_t r = (uint32_t)red * maximum / 255u;
    uint32_t g = (uint32_t)green * maximum / 255u;
    uint32_t b = (uint32_t)blue * maximum / 255u;

    WriteReg(device, 256u + index, (r << (2u * bits)) | (g << bits) | b);

    return true;
}
