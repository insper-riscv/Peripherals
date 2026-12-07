/* SPDX-License-Identifier: Apache-2.0 */
#include "rv32_eth.h"

#include <rv32_eth_platform.h>

#include "rv32_mmio.h"

static constexpr uintptr_t kInstanceBases[] = RV32_ETH_BASES;
static const size_t kInstanceCount = RV32_ETH_INSTANCE_COUNT;
static constexpr uint32_t kTxWordsValues[] = RV32_ETH_TX_WORDS;
static constexpr uint32_t kRxWordsValues[] = RV32_ETH_RX_WORDS;

bool Rv32EthValid(Rv32Eth device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 87 &&
           (device.tx_words > 0 && device.tx_words <= 1048576 &&
            device.rx_words > 0 && device.rx_words <= 1048576);
}

size_t Rv32EthInstanceCount(void) { return kInstanceCount; }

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

static uint32_t ReadReg(Rv32Eth device, size_t word) {
    return Rv32EthValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

static void WriteReg(Rv32Eth device, size_t word, uint32_t value) {
    if (Rv32EthValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

static void UpdateReg(Rv32Eth device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

void Rv32EthEnableReceive(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32EthPromiscuous(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32EthBroadcast(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32EthMulticast(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32EthAcceptErrors(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

void Rv32EthHoldPhyReset(Rv32Eth device, bool enabled) {
    UpdateReg(device, 0, UINT32_C(64), enabled ? UINT32_C(64) : 0);
}

void Rv32EthReset(Rv32Eth device) {
    WriteReg(device, 0,
             (ReadReg(device, 0) & UINT32_C(95)) | (UINT32_C(1) << 5));
}

bool Rv32EthTxBusy(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 0)) != 0;
}

bool Rv32EthRxReady(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 1)) != 0;
}

bool Rv32EthMdioBusy(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 2)) != 0;
}

bool Rv32EthPhyInterrupt(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 3)) != 0;
}

bool Rv32EthMdioNoAck(Rv32Eth device) {
    return (ReadReg(device, 1) & (UINT32_C(1) << 4)) != 0;
}

void Rv32EthClearEvents(Rv32Eth device) { WriteReg(device, 2, UINT32_C(15)); }

void Rv32EthReceiveInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

void Rv32EthTransmitInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

void Rv32EthErrorInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

void Rv32EthMdioInterrupt(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

void Rv32EthPhyIrqEnable(Rv32Eth device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(16), enabled ? UINT32_C(16) : 0);
}

uint32_t Rv32EthTransmittedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 16);
}

uint32_t Rv32EthReceivedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 17);
}

uint32_t Rv32EthCrcErrors(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 18);
}

uint32_t Rv32EthPhyErrors(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 19);
}

uint32_t Rv32EthDroppedFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 20);
}

uint32_t Rv32EthFilteredFrames(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 21);
}

uint32_t Rv32EthReceiveLength(Rv32Eth device) {
    return (uint32_t)ReadReg(device, 9);
}

uint16_t Rv32EthMdioData(Rv32Eth device) {
    return (uint16_t)(ReadReg(device, 13) & UINT32_C(65535));
}

void Rv32EthSetMac(Rv32Eth device, const uint8_t address[6]) {
    if (address == nullptr) {
        return;
    }

    WriteReg(device, 4,
             (uint32_t)address[0] | ((uint32_t)address[1] << 8) |
                 ((uint32_t)address[2] << 16) | ((uint32_t)address[3] << 24));
    WriteReg(device, 5, (uint32_t)address[4] | ((uint32_t)address[5] << 8));
}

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
