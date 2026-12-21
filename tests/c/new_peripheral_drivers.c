// SPDX-License-Identifier: Apache-2.0
// Modelos independentes do lado do barramento para o comportamento de FIFO,
// leitura que limpa, W1C e ponteiros.
// Os testes de entidades RTL verificam à parte os dispositivos reais e os
// protocolos dos pinos.
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "rv32_adc.h"
#include "rv32_adxl345.h"
#include "rv32_audio.h"
#include "rv32_eth.h"
#include "rv32_hdmi.h"
#include "rv32_i2c.h"
#include "rv32_ir.h"
#include "rv32_keyboard.h"
#include "rv32_lcd.h"
#include "rv32_mipi.h"
#include "rv32_mouse.h"
#include "rv32_sd.h"
#include "rv32_sd_spi.h"
#include "rv32_spi.h"
#include "rv32_tv.h"
#include "rv32_video.h"
#include "rv32_wifi.h"

// Índices dos blocos de registradores simulados, um por periférico, e o
// tamanho de cada bloco em palavras.
enum : uint32_t {
    kSlotSpi = 0,
    kSlotSdSpi = 1,
    kSlotI2c = 2,
    kSlotIr = 3,
    kSlotLcd = 4,
    kSlotKeyboard = 5,
    kSlotMouse = 6,
    kSlotAudio = 7,
    kSlotAdxl345 = 8,
    kSlotAdc = 9,
    kSlotEth = 10,
    kSlotTv = 11,
    kSlotMipi = 12,
    kSlotSd = 13,
    kSlotVideo = 14,
    kSlotHdmi = 15,
    kSlotWifi = 16,
    kSlotMax10 = 17,
    kSlotCount = 18,
    kWords = 65536
};

// Registradores simulados de cada periférico, indexados por slot e palavra.
static uint32_t registers[kSlotCount][kWords];
// Buffer de dados do cartão SD simulado, de 128 palavras.
static uint32_t sd_buffer[128];
// Palavras enviadas ao transmissor Ethernet simulado.
static uint32_t eth_sent[8];
// Palavras que o receptor Ethernet simulado entrega na leitura.
static uint32_t eth_received[2] = {0x04030201u, 0x08070605u};
// Quantas palavras já foram enviadas ao Ethernet simulado.
static size_t eth_sent_count;
// Posição da próxima palavra a entregar pelo Ethernet simulado.
static size_t eth_received_index;
// Contagem de leituras de MMIO feitas pelos drivers.
static size_t reads;
// Contagem de escritas de MMIO feitas pelos drivers.
static size_t writes;
// Endereço da última escrita de MMIO.
static uintptr_t last_address;
// Valor da última escrita de MMIO.
static uint32_t last_value;

// Converte um endereço de MMIO no índice do periférico simulado.
static size_t SlotOf(uintptr_t address) {
    assert(address >= 0x10000000u);

    size_t slot = (address - 0x10000000u) / 0x100000u;

    assert(slot < kSlotCount);

    return slot;
}

// Converte um endereço de MMIO no índice da palavra dentro do bloco.
static size_t WordOf(uintptr_t address) {
    assert(address % 4u == 0);

    size_t word = (address & 0xFFFFFu) / 4u;

    assert(word < kWords);

    return word;
}

// Gancho de leitura de 32 bits, chamado pelos drivers com RV32_MMIO_TEST; este
// teste o implementa como modelo do lado do barramento.
uint32_t Rv32MmioRead32(uintptr_t address);
// Gancho de escrita de 32 bits, implementado como modelo do lado do barramento.
void Rv32MmioWrite32(uintptr_t address, uint32_t value);
// Gancho de escrita de 8 bits, que nenhum driver deve usar.
void Rv32MmioWrite8(uintptr_t address, uint8_t value);
// Gancho de escrita de 16 bits, que nenhum driver deve usar.
void Rv32MmioWrite16(uintptr_t address, uint16_t value);

// Leitura de 32 bits do modelo, com os efeitos colaterais de leitura que
// limpam eventos, avançam ponteiros e consomem filas.
uint32_t Rv32MmioRead32(uintptr_t address) {
    size_t slot = SlotOf(address);
    size_t word = WordOf(address);
    uint32_t value = registers[slot][word];

    reads++;

    if (slot == kSlotVideo || slot == kSlotHdmi) {
        assert(word < 512);  // Framebuffers e paletas são só de escrita.
    }

    if (slot == kSlotMouse && word < 3) {
        registers[slot][word] = word == 0 ? value & ~7u : 0;
    }

    if (slot == kSlotMax10 && word >= 8 && word < 26) {
        registers[slot][word] &= ~0x3000u;
    }

    if ((slot == kSlotKeyboard && word == 0) ||
        (slot == kSlotIr && word == 2)) {
        registers[slot][1] &= ~1u;
    }

    if ((slot == kSlotSpi || slot == kSlotSdSpi) && word == 1) {
        registers[slot][2] &= ~1u;
    }

    if (slot == kSlotEth && word == 10) {
        assert(eth_received_index < 2);
        value = eth_received[eth_received_index++];
    }

    if (slot == kSlotSd && word == 11) {
        value = sd_buffer[registers[slot][12]];
        registers[slot][12] = (registers[slot][12] + 1u) & 127u;
    }

    if ((slot == kSlotTv && word == 7) || (slot == kSlotMipi && word == 6)) {
        size_t pointer = slot == kSlotTv ? 6u : 5u;

        value = 0x11000000u | registers[slot][pointer];
        registers[slot][pointer]++;
    }

    return value;
}

// Escrita de 32 bits do modelo, com os bits W1C, o buffer do SD e a fila de
// transmissão do Ethernet.
void Rv32MmioWrite32(uintptr_t address, uint32_t value) {
    size_t slot = SlotOf(address);
    size_t word = WordOf(address);

    writes++;
    last_address = address;
    last_value = value;

    if ((slot == kSlotSpi || slot == kSlotSdSpi) && word == 2) {
        registers[slot][word] &= ~(value & 0xE0u);
    } else if (slot == kSlotIr && word == 1) {
        registers[slot][word] &= ~(value & 0x2Cu);
    } else if (slot == kSlotEth && word == 2) {
        registers[slot][word] &= ~(value & 0xFu);
    } else if (slot == kSlotI2c && word == 5) {
        registers[slot][word] &= ~(value & 0x3Cu);
    } else if ((slot == kSlotAdc && word == 9) ||
               (slot == kSlotMax10 && word == 3)) {
        registers[slot][word] &= ~(value & (slot == kSlotAdc ? 2u : 6u));
    } else if (slot == kSlotSd && word == 11) {
        sd_buffer[registers[slot][12]] = value;
        registers[slot][12] = (registers[slot][12] + 1u) & 127u;
    } else {
        registers[slot][word] = value;
    }

    if (slot == kSlotEth && word == 8) {
        assert(eth_sent_count < 8);
        eth_sent[eth_sent_count++] = value;
    }

    if (slot == kSlotEth && word == 11) {
        if (value == 2) {
            eth_received_index = 0;
        } else if (value == 1) {
            registers[slot][1] &= ~2u;
        }
    }
}

// Escrita de 8 bits: nenhum driver deve fazê-la, então o modelo aborta.
void Rv32MmioWrite8(uintptr_t address, uint8_t value) {
    (void)address;
    (void)value;
    assert(false);  // Estas APIs nunca inventam escritas parciais.
}

// Escrita de 16 bits: nenhum driver deve fazê-la, então o modelo aborta.
void Rv32MmioWrite16(uintptr_t address, uint16_t value) {
    (void)address;
    (void)value;
    assert(false);
}

// Confere que os construtores aceitam o índice zero, rejeitam o inválido e
// não fazem acesso de MMIO.
static void Constructors(void) {
    assert(Rv32SpiValid(Rv32SpiNew(0)));
    assert(!Rv32SpiValid(Rv32SpiNew(SIZE_MAX)));
    assert(Rv32SdSpiValid(Rv32SdSpiNew(0)));
    assert(!Rv32SdSpiValid(Rv32SdSpiNew(SIZE_MAX)));
    assert(Rv32I2cValid(Rv32I2cNew(0)));
    assert(!Rv32I2cValid(Rv32I2cNew(SIZE_MAX)));
    assert(Rv32IrValid(Rv32IrNew(0)));
    assert(!Rv32IrValid(Rv32IrNew(SIZE_MAX)));
    assert(Rv32LcdValid(Rv32LcdNew(0)));
    assert(!Rv32LcdValid(Rv32LcdNew(SIZE_MAX)));
    assert(Rv32KeyboardValid(Rv32KeyboardNew(0)));
    assert(!Rv32KeyboardValid(Rv32KeyboardNew(SIZE_MAX)));
    assert(Rv32MouseValid(Rv32MouseNew(0)));
    assert(!Rv32MouseValid(Rv32MouseNew(SIZE_MAX)));
    assert(Rv32AudioValid(Rv32AudioNew(0)));
    assert(!Rv32AudioValid(Rv32AudioNew(SIZE_MAX)));
    assert(Rv32Adxl345Valid(Rv32Adxl345New(0)));
    assert(!Rv32Adxl345Valid(Rv32Adxl345New(SIZE_MAX)));
    assert(Rv32AdcValid(Rv32AdcNew(0)));
    assert(!Rv32AdcValid(Rv32AdcNew(SIZE_MAX)));
    assert(Rv32EthValid(Rv32EthNew(0)));
    assert(!Rv32EthValid(Rv32EthNew(SIZE_MAX)));
    assert(Rv32TvValid(Rv32TvNew(0)));
    assert(!Rv32TvValid(Rv32TvNew(SIZE_MAX)));
    assert(Rv32MipiValid(Rv32MipiNew(0)));
    assert(!Rv32MipiValid(Rv32MipiNew(SIZE_MAX)));
    assert(Rv32SdValid(Rv32SdNew(0)));
    assert(!Rv32SdValid(Rv32SdNew(SIZE_MAX)));
    assert(Rv32VideoValid(Rv32VideoNew(0)));
    assert(!Rv32VideoValid(Rv32VideoNew(SIZE_MAX)));
    assert(Rv32HdmiValid(Rv32HdmiNew(0)));
    assert(!Rv32HdmiValid(Rv32HdmiNew(SIZE_MAX)));
    assert(Rv32WifiValid(Rv32WifiNew(0)));
    assert(!Rv32WifiValid(Rv32WifiNew(SIZE_MAX)));
    assert(reads == 0 && writes == 0);
}

// Confere as filas seriais (SPI, teclado, SD SPI): prontidão, leitura,
// configuração e eventos.
static void SerialQueues(void) {
    Rv32Spi spi = Rv32SpiNew(0);
    uint32_t value = 99;

    assert(!Rv32SpiTryWrite(spi, 123));
    assert(!Rv32SpiTryRead(spi, &value));
    assert(value == 99);
    registers[kSlotSpi][2] = 3;
    assert(Rv32SpiTryWrite(spi, 0x12345678));
    assert(last_address == spi.base && last_value == 0x12345678);
    registers[kSlotSpi][1] = 0xDEADBEEF;
    assert(Rv32SpiTryRead(spi, &value));
    assert(value == 0xDEADBEEF);
    assert(!Rv32SpiTryRead(spi, &value));
    assert(!Rv32SpiConfigure(spi, 4, 8, false));
    assert(!Rv32SpiConfigure(spi, 0, 0, false));
    assert(Rv32SpiConfigure(spi, 3, 12, true));
    assert(registers[kSlotSpi][3] == 0xCE0);
    assert(!Rv32SpiSelect(spi, 2, true));
    assert(Rv32SpiSelect(spi, 1, true));
    assert(registers[kSlotSpi][3] == 0x10CE1);
    registers[kSlotSpi][2] = 0xE3;
    Rv32SpiClearEvents(spi, kRv32SpiEventRxOverrun);
    assert(registers[kSlotSpi][2] == 0xA3);
    Rv32SpiClearEvents(spi, kRv32SpiEventAll | 0x3u);
    assert(registers[kSlotSpi][2] == 3);

    Rv32Keyboard keyboard = Rv32KeyboardNew(0);
    uint8_t byte = 0;

    registers[kSlotKeyboard][0] = 0xF0;
    registers[kSlotKeyboard][1] = 1;
    assert(Rv32KeyboardTryRead(keyboard, &byte) && byte == 0xF0);
    assert(!Rv32KeyboardTryRead(keyboard, &byte));
    assert(!Rv32KeyboardTryCommand(keyboard, 0xED));
    registers[kSlotKeyboard][1] = 2;
    assert(Rv32KeyboardTryCommand(keyboard, 0xED));
    assert(last_value == 0xED);

    Rv32SdSpi sd_spi = Rv32SdSpiNew(0);

    registers[kSlotSdSpi][2] = 2;
    assert(Rv32SdSpiTryWrite(sd_spi, 0xFF));
    assert(last_value == 0xFF);
}

// Confere os comandos do I2C: início, escrita, leitura com parada e eventos.
static void I2cCommands(void) {
    Rv32I2c i2c = Rv32I2cNew(0);

    assert(!Rv32I2cStartWrite(i2c, 0xA0));
    Rv32I2cEnable(i2c, true);
    assert(!Rv32I2cCommand(i2c, 13, 0));  // READ e WRITE juntos.
    assert(!Rv32I2cWriteByte(i2c, 1));    // Sem transação aberta.
    assert(!Rv32I2cSetDivider(i2c, 1));
    assert(Rv32I2cSetDivider(i2c, 99));
    assert(Rv32I2cStartWrite(i2c, 0xA0));
    assert(registers[kSlotI2c][2] == 9);
    assert(registers[kSlotI2c][3] == 0xA0);
    registers[kSlotI2c][5] = 3;
    assert(!Rv32I2cWriteStop(i2c, 7));
    registers[kSlotI2c][5] = 2;
    assert(Rv32I2cReadStop(i2c));
    assert(registers[kSlotI2c][2] == 22);
    registers[kSlotI2c][5] = 63;
    Rv32I2cClearEvents(i2c);
    assert(registers[kSlotI2c][5] == 3);
}

// Confere amostras e eventos: ADC, IR, mouse e acelerômetro.
static void SamplesAndEvents(void) {
    Rv32Adc external = Rv32AdcNew(0);
    Rv32Adc max10 = Rv32AdcNew(1);

    assert(Rv32AdcChannelCount(external) == 8);
    assert(Rv32AdcChannelCount(max10) == 18);
    registers[kSlotAdc][7] = 0xABC;
    registers[kSlotAdc][9] = 4;
    assert(Rv32AdcReadChannel(external, 7) == 0x1ABC);
    assert(Rv32AdcReadChannel(external, 8) == 0);
    registers[kSlotMax10][25] = 0x3123;
    assert(Rv32AdcReadChannel(max10, 17) == 0x3123);
    assert(Rv32AdcReadChannel(max10, 17) == 0x123);
    assert(!Rv32AdcSetMask(external, 1));
    assert(Rv32AdcSetMask(max10, 1u << 17));
    assert(registers[kSlotMax10][1] == (1u << 17));
    assert(!Rv32AdcSetMask(max10, 1u << 18));
    assert(Rv32AdcStart(max10));
    assert((registers[kSlotMax10][0] & 9u) == 9u);

    Rv32Ir ir = Rv32IrNew(0);
    uint32_t frame = 0;

    registers[kSlotIr][1] = 1;
    registers[kSlotIr][2] = 0x035A1234;
    assert(Rv32IrTryRead(ir, &frame) && frame == 0x035A1234);
    assert(!Rv32IrTryRead(ir, &frame));
    registers[kSlotIr][1] = 0x2Du;
    Rv32IrClearEvents(ir, kRv32IrEventOverflow);
    assert(registers[kSlotIr][1] == 0x25u);
    Rv32IrClearEvents(ir, kRv32IrEventAll | 1u);
    assert(registers[kSlotIr][1] == 1u);

    Rv32Mouse mouse = Rv32MouseNew(0);

    registers[kSlotMouse][0] = 15;
    assert(Rv32MouseReadStatusClear(mouse) == 15);
    assert(Rv32MouseReadStatusClear(mouse) == 8);
    registers[kSlotMouse][1] = (uint32_t)-123;
    assert(Rv32MouseTakeDx(mouse) == -123);
    assert(Rv32MouseTakeDx(mouse) == 0);

    Rv32Adxl345 accelerometer = Rv32Adxl345New(0);

    registers[kSlotAdxl345][0] = (uint32_t)-256;
    assert(Rv32Adxl345X(accelerometer) == -256);
    assert(!Rv32Adxl345SetRange(accelerometer, 4));
    assert(Rv32Adxl345SetRange(accelerometer, 3));
    assert((registers[kSlotAdxl345][4] & 12u) == 12u);
}

// Confere os buffers de bloco e de quadro: SD, TV e MIPI.
static void FrameAndBlockBuffers(void) {
    Rv32Sd sd = Rv32SdNew(0);
    uint32_t words[2] = {0x12345678, 0};

    assert(Rv32SdWriteBuffer(sd, 127, words, 1));
    assert(sd_buffer[127] == words[0]);
    assert(!Rv32SdWriteBuffer(sd, 127, words, 2));
    words[0] = 0;
    assert(Rv32SdReadBuffer(sd, 127, words, 1));
    assert(words[0] == 0x12345678);
    assert(!Rv32SdCommand(sd, 64, 0, 1, false, 0));
    assert(Rv32SdCommand(sd, 17, 0x234, 1, true, 1));
    assert(registers[kSlotSd][0] == 0x234);
    assert(registers[kSlotSd][1] == (17u | 64u | 256u | 512u));

    Rv32Tv tv = Rv32TvNew(0);
    Rv32Mipi mipi = Rv32MipiNew(0);

    registers[kSlotTv][5] = (2u << 16) | 4u;
    registers[kSlotMipi][4] = (2u << 16) | 8u;
    assert(Rv32TvWordCount(tv) == 4);
    assert(Rv32MipiWordCount(mipi) == 4);
    assert(Rv32TvReadWords(tv, 1, words, 2));
    assert(words[0] == 0x11000001 && words[1] == 0x11000002);
    assert(!Rv32TvReadWords(tv, 3, words, 2));
    assert(Rv32MipiReadWords(mipi, 1, words, 2));
    assert(words[0] == 0x11000001 && words[1] == 0x11000002);
    registers[kSlotMipi][1] = 1;
    assert(!Rv32MipiReadWords(mipi, 0, words, 1));
    assert(!Rv32MipiConfigure(mipi, 0x2A, 1));
}

// Confere framebuffer e saídas: vídeo, HDMI, LCD, áudio e Wi-Fi.
static void FramebufferAndOutput(void) {
    Rv32Video video = Rv32VideoNew(0);
    Rv32Hdmi hdmi = Rv32HdmiNew(0);

    registers[kSlotVideo][3] = (2u << 16) | 4u;
    registers[kSlotVideo][4] = (1u << 24) | (8u << 16) | 8u;
    registers[kSlotHdmi][3] = registers[kSlotVideo][3];
    registers[kSlotHdmi][4] = registers[kSlotVideo][4];
    assert(Rv32VideoWordCount(video) == 2);
    assert(Rv32VideoWriteWord(video, 1, 0x04030201));
    assert(registers[kSlotVideo][513] == 0x04030201);
    assert(!Rv32VideoWriteWord(video, 2, 0));
    assert(Rv32VideoPaletteWrite(video, 3, 255, 0, 0));
    assert(registers[kSlotVideo][259] == 0xFF0000);
    assert(Rv32HdmiWriteWord(hdmi, 0, 0x01010101));
    assert(!Rv32HdmiRestartInitialization(hdmi));
    registers[kSlotHdmi][9] = 16;
    assert(Rv32HdmiRestartInitialization(hdmi));
    assert(registers[kSlotHdmi][12] == 1);

    Rv32Lcd lcd = Rv32LcdNew(0);

    registers[kSlotLcd][2] = 2;
    assert(!Rv32LcdTryWrite(lcd, 'A'));
    registers[kSlotLcd][2] = 0;
    assert(Rv32LcdCursor(lcd, 1, 15));
    assert(registers[kSlotLcd][0] == 0xCF);
    assert(!Rv32LcdCursor(lcd, 2, 0));

    Rv32Audio audio = Rv32AudioNew(0);
    int32_t sample = 0;

    assert(!Rv32AudioTryWrite(audio, -1));
    assert(!Rv32AudioTryRead(audio, &sample));
    registers[kSlotAudio][1] = 3;
    registers[kSlotAudio][4] = (uint32_t)-1234;
    assert(Rv32AudioTryRead(audio, &sample) && sample == -1234);
    assert(Rv32AudioTryWrite(audio, -1));
    assert(registers[kSlotAudio][3] == UINT32_MAX);

    Rv32Wifi wifi = Rv32WifiNew(0);
    uint8_t byte = 0;

    registers[kSlotWifi][18] = 3;
    registers[kSlotWifi][17] = 0xFA;
    assert(Rv32WifiUartTryRead(wifi, &byte) && byte == 0xFA);
    assert(Rv32WifiUartTryWrite(wifi, 0xA5));
    assert(registers[kSlotWifi][16] == 0xA5);
}

// Confere o envio e o recebimento de quadros Ethernet, o MAC e o MDIO.
static void EthernetFrames(void) {
    Rv32Eth eth = Rv32EthNew(0);
    const uint8_t mac[6] = {2, 3, 4, 5, 6, 7};
    const uint8_t send[5] = {1, 2, 3, 4, 5};
    uint8_t received[5] = {0};
    size_t length = 0;

    Rv32EthSetMac(eth, mac);
    assert(registers[kSlotEth][4] == 0x05040302);
    assert(registers[kSlotEth][5] == 0x0706);
    assert(!Rv32EthSend(eth, send, 0));
    registers[kSlotEth][1] = 1;
    assert(!Rv32EthSend(eth, send, 5));
    registers[kSlotEth][1] = 0;
    assert(Rv32EthSend(eth, send, 5));
    assert(eth_sent_count == 2);
    assert(eth_sent[0] == 0x04030201 && eth_sent[1] == 5);
    registers[kSlotEth][1] = 2;
    registers[kSlotEth][9] = 5;
    assert(!Rv32EthReceive(eth, received, 4, &length));
    assert(eth_received_index == 0 && length == 0);
    assert(Rv32EthReceive(eth, received, 5, &length));
    assert(length == 5 && memcmp(received, send, 5) == 0);
    assert(!Rv32EthRxReady(eth));
    assert(!Rv32EthMdioStart(eth, 32, 0, false, 0));
    assert(Rv32EthMdioStart(eth, 16, 3, true, 0x1234));
    assert(registers[kSlotEth][12] == (3u | (16u << 5) | (1u << 10)));
    registers[kSlotEth][2] = 0x1Fu;
    Rv32EthClearEvents(eth, kRv32EthEventTxDone);
    assert(registers[kSlotEth][2] == 0x1Du);
    Rv32EthClearEvents(eth, kRv32EthEventAll | 0x10u);
    assert(registers[kSlotEth][2] == 0x10u);
}

// Roda os contratos de barramento dos periféricos novos; falha aborta por
// assert.
int main(void) {
    Constructors();
    SerialQueues();
    I2cCommands();
    SamplesAndEvents();
    FrameAndBlockBuffers();
    FramebufferAndOutput();
    EthernetFrames();
    puts("new peripheral driver bus contracts: PASS");

    return 0;
}
