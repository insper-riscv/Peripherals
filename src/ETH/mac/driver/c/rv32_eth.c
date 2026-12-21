// SPDX-License-Identifier: Apache-2.0
// Acessos de 32 bits aos registradores do MAC Ethernet.

#include "rv32_eth.h"

#include <rv32_eth_platform.h>

#include "rv32_mmio.h"

// Endereço base de cada instância, vindo do cabeçalho de plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_ETH_BASES;
// Número de instâncias da plataforma. É const e não constexpr porque o
// -Wtype-limits reprova comparar com a contagem zero dos cabeçalhos de
// plataforma de reserva.
static const size_t kInstanceCount = RV32_ETH_INSTANCE_COUNT;
// Tamanho da fila de transmissão de cada instância, em palavras de 32 bits.
static constexpr uint32_t kTxWordsValues[] = RV32_ETH_TX_WORDS;
// Tamanho da fila de recepção de cada instância, em palavras de 32 bits.
static constexpr uint32_t kRxWordsValues[] = RV32_ETH_RX_WORDS;

// Informa se o identificador tem base alinhada e tamanhos de fila coerentes.
bool Rv32EthValid(Rv32Eth device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 87 &&
           (device.tx_words > 0 && device.tx_words <= 1048576 &&
            device.rx_words > 0 && device.rx_words <= 1048576);
}

// Número de instâncias de MAC Ethernet da plataforma.
size_t Rv32EthInstanceCount(void) { return kInstanceCount; }

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Eth Rv32EthNew(size_t instance) {
    Rv32Eth device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
        device.tx_words = kTxWordsValues[instance];
        device.rx_words = kRxWordsValues[instance];
    }

    if (!Rv32EthValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê a palavra `word` do banco de registradores; devolve 0 se o identificador
// é inválido.
static uint32_t ReadReg(Rv32Eth device, size_t word) {
    return Rv32EthValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` na palavra `word` do banco de registradores; ignora
// identificador inválido.
static void WriteReg(Rv32Eth device, size_t word, uint32_t value) {
    if (Rv32EthValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Altera só os bits de `mask` da palavra `word` para os de `value`, com
// leitura, modificação e escrita.
static void UpdateReg(Rv32Eth device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Liga ou desliga a recepção de quadros. Serialize as mudanças de
// configuração, pois usa leitura, modificação e escrita.
void Rv32EthEnableReceive(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Liga ou desliga o modo promíscuo, que aceita quadros de qualquer destino.
// Serialize as mudanças de configuração.
void Rv32EthPromiscuous(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Liga ou desliga a aceitação de quadros de difusão. Serialize as mudanças de
// configuração.
void Rv32EthBroadcast(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Liga ou desliga a aceitação de quadros multicast. Serialize as mudanças de
// configuração.
void Rv32EthMulticast(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Liga ou desliga a entrega de quadros com erro à fila de recepção. Serialize
// as mudanças de configuração.
void Rv32EthAcceptErrors(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Segura ou solta o reset da PHY externa. Serialize as mudanças de
// configuração.
void Rv32EthHoldPhyReset(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(64), enabled ? UINT32_C(64) : 0);
}

// Pede o reset do MAC; o hardware limpa registradores e filas. Preserva os
// bits de configuração do registrador de controle.
void Rv32EthReset(Rv32Eth device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(95)) | (UINT32_C(1) << 5));
}

// Lê o estado atual: a transmissão está ocupada. Não limpa eventos.
bool Rv32EthTxBusy(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

// Lê o estado atual: há quadro pronto na recepção. Não limpa eventos.
bool Rv32EthRxReady(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

// Lê o estado atual: uma transação MDIO está em andamento. Não limpa eventos.
bool Rv32EthMdioBusy(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

// Lê o nível atual da interrupção da PHY. Não limpa eventos.
bool Rv32EthPhyInterrupt(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 3)) != 0;
}

// Lê o estado atual: a última transação MDIO não foi reconhecida. Não limpa
// eventos.
bool Rv32EthMdioNoAck(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 4)) != 0;
}

// Reconhece só os eventos pedidos em `events`; o nível da PHY não é W1C.
void Rv32EthClearEvents(Rv32Eth device, uint32_t events) {
    WriteReg(device, 2, events & kRv32EthEventAll);
}

// Habilita ou desabilita a interrupção de recepção.
void Rv32EthReceiveInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Habilita ou desabilita a interrupção de transmissão.
void Rv32EthTransmitInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Habilita ou desabilita a interrupção de erro.
void Rv32EthErrorInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Habilita ou desabilita a interrupção de fim de transação MDIO.
void Rv32EthMdioInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Habilita ou desabilita a interrupção vinda da PHY.
void Rv32EthPhyIrqEnable(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

// Lê o contador de quadros transmitidos, sem zerá-lo.
uint32_t Rv32EthTransmittedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 16);
}

// Lê o contador de quadros recebidos, sem zerá-lo.
uint32_t Rv32EthReceivedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 17);
}

// Lê o contador de quadros com erro de CRC, sem zerá-lo.
uint32_t Rv32EthCrcErrors(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 18);
}

// Lê o contador de erros da PHY, sem zerá-lo.
uint32_t Rv32EthPhyErrors(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 19);
}

// Lê o contador de quadros descartados, sem zerá-lo.
uint32_t Rv32EthDroppedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 20);
}

// Lê o contador de quadros barrados pelo filtro, sem zerá-lo.
uint32_t Rv32EthFilteredFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 21);
}

// Tamanho em bytes do quadro pronto, sem o FCS.
uint32_t Rv32EthReceiveLength(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 9);
}

// Resultado da última leitura MDIO concluída.
uint16_t Rv32EthMdioData(Rv32Eth device) {
    return (uint16_t)(ReadReg(device, 13) & UINT32_C(65535));
}

// Grava os seis octetos do endereço MAC na ordem do fio, sem conversões
// dependentes da ordem de bytes do processador. Endereço nulo é ignorado.
void Rv32EthSetMac(Rv32Eth device, const uint8_t address[6]) {
    if (address == nullptr) {
        return;
    }

    WriteReg(device, 4,
             (uint32_t)address[0] | ((uint32_t)address[1] << 8) |
                 ((uint32_t)address[2] << 16) | ((uint32_t)address[3] << 24));
    WriteReg(device, 5, (uint32_t)address[4] | ((uint32_t)address[5] << 8));
}

// Enfileira um quadro; o hardware completa o preenchimento e o FCS e a função
// não espera o término. Devolve falso se os argumentos são inválidos, o quadro
// não cabe ou o transmissor está ocupado.
bool Rv32EthSend(Rv32Eth device, const uint8_t* frame, size_t length) {
    if (!Rv32EthValid(device) || frame == nullptr || length == 0 ||
        length > (size_t)device.tx_words * 4u || Rv32EthTxBusy(device)) {
        return false;
    }

    WriteReg(device, 7, 2);

    for (size_t offset = 0; offset < length; offset += 4) {
        uint32_t word = 0;

        for (size_t byte = 0; byte < 4 && offset + byte < length; byte++) {
            word |= (uint32_t)frame[offset + byte] << (8u * byte);
        }

        WriteReg(device, 8, word);
    }

    WriteReg(device, 6, (uint32_t)length);
    WriteReg(device, 7, 1);

    return true;
}

// Copia e libera o quadro pronto para `frame`, gravando o tamanho em `length`.
// Se o destino for pequeno demais o quadro continua pendente e a função
// devolve falso.
bool Rv32EthReceive(Rv32Eth device, uint8_t* frame, size_t capacity,
                    size_t* length) {
    if (!Rv32EthValid(device) || frame == nullptr || length == nullptr ||
        !Rv32EthRxReady(device)) {
        return false;
    }

    size_t size = ReadReg(device, 9);

    if (size > capacity || size > (size_t)device.rx_words * 4u) {
        return false;
    }

    WriteReg(device, 11, 2);

    for (size_t offset = 0; offset < size; offset += 4) {
        uint32_t word = ReadReg(device, 10);

        for (size_t byte = 0; byte < 4 && offset + byte < size; byte++) {
            frame[offset + byte] = (uint8_t)(word >> (8u * byte));
        }
    }

    *length = size;
    WriteReg(device, 11, 1);

    return true;
}

// Inicia uma transação MDIO da cláusula 22 sem esperar indefinidamente;
// devolve falso se algum argumento é inválido ou o MDIO está ocupado.
bool Rv32EthMdioStart(Rv32Eth device, uint8_t phy, uint8_t reg, bool writing,
                      uint16_t value) {
    if (!Rv32EthValid(device) || phy > 31 || reg > 31 ||
        Rv32EthMdioBusy(device)) {
        return false;
    }

    WriteReg(device, 13, value);
    WriteReg(device, 12,
             (uint32_t)reg | ((uint32_t)phy << 5) | ((uint32_t)writing << 10));

    return true;
}
