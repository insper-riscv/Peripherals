// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do HDMI.

#include "rv32_hdmi.h"

#include <rv32_hdmi_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_HDMI_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_HDMI_INSTANCE_COUNT;
// Deslocamento do framebuffer dentro da janela, em bytes, de cada instância.
static constexpr uint32_t kFramebufferOffsetValues[] =
    RV32_HDMI_FRAMEBUFFER_OFFSET;
// Tamanho da janela de endereços, em bytes, de cada instância.
static constexpr uint32_t kWindowBytesValues[] = RV32_HDMI_WINDOW_BYTES;

// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32HdmiValid(Rv32Hdmi device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 59 &&
           (device.framebuffer_offset >= 2048 &&
            device.window_bytes > device.framebuffer_offset &&
            device.base <= UINTPTR_MAX - device.window_bytes);
}

// Número de instâncias de HDMI da plataforma.
size_t Rv32HdmiInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Hdmi Rv32HdmiNew(size_t instance) {
    Rv32Hdmi device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.framebuffer_offset = kFramebufferOffsetValues[instance];
        device.window_bytes = kWindowBytesValues[instance];
    }

    if (!Rv32HdmiValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32Hdmi device, size_t word) {
    return Rv32HdmiValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32Hdmi device, size_t word, uint32_t value) {
    if (Rv32HdmiValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32Hdmi device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Liga ou desliga o framebuffer de vídeo; a temporização do modo vem do perfil
// do hardware.
void Rv32HdmiEnable(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Nível atual, já sincronizado, do sinal de sincronismo vertical.
bool Rv32HdmiVerticalSync(Rv32Hdmi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Indica se o intervalo de apagamento vertical está ativo, já sincronizado.
bool Rv32HdmiVerticalBlank(Rv32Hdmi device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Contador de quadros, incrementado no início do apagamento vertical.
uint32_t Rv32HdmiFrameCount(Rv32Hdmi device) {
    return (uint32_t)ReadReg(device, 2);
}

// Largura imutável do framebuffer, em pixels.
uint16_t Rv32HdmiWidth(Rv32Hdmi device) {
    return (uint16_t)(ReadReg(device, 3) & UINT32_C(65535));
}

// Altura imutável do framebuffer, em pixels.
uint16_t Rv32HdmiHeight(Rv32Hdmi device) {
    return (uint16_t)((ReadReg(device, 3) >> 16) & UINT32_C(65535));
}

// Bits de armazenamento por pixel no framebuffer.
uint8_t Rv32HdmiPixelBits(Rv32Hdmi device) {
    return (uint8_t)(ReadReg(device, 4) & UINT32_C(255));
}

// Bits armazenados por canal de cor.
uint8_t Rv32HdmiChannelBits(Rv32Hdmi device) {
    return (uint8_t)((ReadReg(device, 4) >> 16) & UINT32_C(255));
}

// Indica se este hardware tem paleta indexada.
bool Rv32HdmiIndexed(Rv32Hdmi device) {
    return (ReadReg(device, 4) & (UINT32_C(1) << 24)) != 0;
}

// Capacidade do quadro em palavras de 32 bits, conferida contra a geometria
// imutável e a janela da plataforma; devolve 0 se o formato é inválido ou não
// cabe.
size_t Rv32HdmiWordCount(Rv32Hdmi device) {
    uint32_t bits = Rv32HdmiPixelBits(device);
    uint32_t width = Rv32HdmiWidth(device);
    uint32_t height = Rv32HdmiHeight(device);

    if ((bits != 8 && bits != 16 && bits != 32) || width == 0 || height == 0 ||
        !Rv32HdmiValid(device)) {
        return 0;
    }

    uint64_t count = (((uint64_t)width * bits + 31u) / 32u) * height;
    size_t capacity = (device.window_bytes - device.framebuffer_offset) / 4u;

    return count <= capacity ? (size_t)count : 0;
}

// Escreve a palavra numerada `index` do framebuffer; nunca lê de volta, pois a
// memória do framebuffer é só de escrita. Devolve falso se o índice está fora
// do quadro.
bool Rv32HdmiWriteWord(Rv32Hdmi device, size_t index, uint32_t value) {
    if (!Rv32HdmiValid(device) || index >= Rv32HdmiWordCount(device)) {
        return false;
    }

    Rv32MmioWrite32(device.base + device.framebuffer_offset + 4u * index,
                    value);

    return true;
}

// Escreve uma entrada da paleta com componentes RGB de oito bits, reduzidos
// para a largura de canal do hardware. Devolve falso se o hardware não é
// indexado.
bool Rv32HdmiPaletteWrite(Rv32Hdmi device, uint8_t index, uint8_t red,
                          uint8_t green, uint8_t blue) {
    uint8_t bits = Rv32HdmiChannelBits(device);

    if (!Rv32HdmiValid(device) || !Rv32HdmiIndexed(device) || bits == 0 ||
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

// Lê o modo de vídeo e a polaridade dos sincronismos do hardware.
uint32_t Rv32HdmiMode(Rv32Hdmi device) { return (uint32_t)ReadReg(device, 8); }

// Lê o clock de pixel declarado do modo, em kHz; não é um clock medido na
// FPGA.
uint32_t Rv32HdmiPixelClockKhz(Rv32Hdmi device) {
    return (uint32_t)ReadReg(device, 14);
}

// Interrupção do transmissor externo, ou HPD no caso de TMDS direto.
bool Rv32HdmiTransmitterInterrupt(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 0)) != 0;
}

// Indica se o sequenciador de inicialização do transmissor está ativo.
bool Rv32HdmiInitializing(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 1)) != 0;
}

// Indica se a tabela de inicialização terminou.
bool Rv32HdmiInitialized(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 2)) != 0;
}

// Indica se uma escrita da tabela no transmissor não foi reconhecida.
bool Rv32HdmiInitializationNack(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 3)) != 0;
}

// Indica se este hardware inclui o sequenciador de inicialização do
// transmissor.
bool Rv32HdmiHasInitialization(Rv32Hdmi device) {
    return (ReadReg(device, 9) & (UINT32_C(1) << 4)) != 0;
}

// Habilita ou desabilita a interrupção de fim de quadro.
void Rv32HdmiFrameInterrupt(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 10, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita a interrupção externa ou de borda de hot-plug.
void Rv32HdmiTransmitterIrqEnable(Rv32Hdmi device, bool enabled) {
    UpdateReg(device, 10, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Limpa apenas os eventos de quadro e de borda do transmissor.
void Rv32HdmiClearEvents(Rv32Hdmi device) { WriteReg(device, 11, UINT32_C(3)); }

// Reinicia a tabela de inicialização fornecida pela plataforma; TMDS direto
// não tem transmissor externo a inicializar. Devolve falso se não há
// sequenciador ou ele está ocupado.
bool Rv32HdmiRestartInitialization(Rv32Hdmi device) {
    if (!Rv32HdmiValid(device) || !Rv32HdmiHasInitialization(device) ||
        Rv32HdmiInitializing(device)) {
        return false;
    }

    WriteReg(device, 12, 1);

    return true;
}
