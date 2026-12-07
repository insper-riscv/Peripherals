// SPDX-License-Identifier: Apache-2.0
#include "rv32_flash.h"

#include <rv32_flash_platform.h>

// Devolve o ponteiro volátil do registrador no deslocamento dado em bytes.
static volatile uint32_t* FlashReg(Rv32Flash flash, uintptr_t offset) {
    return (volatile uint32_t*)(flash.base + offset);
}

// Valida base e página (potência de dois, ao menos 8); inválido dá alça zerada.
Rv32Flash Rv32FlashNew(uintptr_t base, size_t page_bytes) {
    Rv32Flash flash = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 24 &&
        page_bytes >= 8 && (page_bytes & (page_bytes - 1)) == 0) {
        flash.base = base;
        flash.page_bytes = page_bytes;
    }

    return flash;
}

// Uma alça é válida com base não nula e página de ao menos 8 bytes.
bool Rv32FlashValid(Rv32Flash flash) {
    return flash.base != 0 && flash.page_bytes >= 8;
}

// Lê o bit 0 do registrador de status.
bool Rv32FlashBusy(Rv32Flash flash) {
    return Rv32FlashValid(flash) && (*FlashReg(flash, 0x08) & 1) != 0;
}

// Lê o bit 2 do registrador de status.
bool Rv32FlashRefused(Rv32Flash flash) {
    return Rv32FlashValid(flash) && (*FlashReg(flash, 0x08) & 4) != 0;
}

// Escolhe a palavra do buffer e escreve o valor, se o controlador estiver
// livre.
bool Rv32FlashBufferWord(Rv32Flash flash, size_t word, uint32_t value) {
    if (!Rv32FlashValid(flash) || word >= flash.page_bytes / 4 ||
        Rv32FlashBusy(flash)) {
        return false;
    }

    *FlashReg(flash, 0x0c) = (uint32_t)word;
    *FlashReg(flash, 0x10) = value;

    return true;
}

// Grava o endereço, o write-enable e então o comando, se estiver livre.
bool Rv32FlashSubmit(Rv32Flash flash, Rv32FlashCommand command,
                     uint32_t byte_address) {
    if (!Rv32FlashValid(flash) || command < kRv32FlashEraseSector ||
        command > kRv32FlashUnprotectSector || Rv32FlashBusy(flash)) {
        return false;
    }

    *FlashReg(flash, 0x04) = byte_address;
    *FlashReg(flash, 0x00) = 1;
    *FlashReg(flash, 0x00) = (uint32_t)command;

    return true;
}

// Escreve a máscara de interrupção: bit 0 conclusão, bit 1 recusa.
void Rv32FlashIrqConfigure(Rv32Flash flash, bool done, bool refused) {
    if (Rv32FlashValid(flash)) {
        *FlashReg(flash, 0x14) = (done ? 1u : 0u) | (refused ? 2u : 0u);
    }
}

// Lê os eventos pendentes, limitados aos dois bits definidos.
uint32_t Rv32FlashIrqPending(Rv32Flash flash) {
    return Rv32FlashValid(flash) ? *FlashReg(flash, 0x18) & 3 : 0;
}

// Escreve um nos bits dos eventos a reconhecer (W1C).
void Rv32FlashIrqAcknowledge(Rv32Flash flash, bool done, bool refused) {
    if (Rv32FlashValid(flash)) {
        *FlashReg(flash, 0x18) = (done ? 1u : 0u) | (refused ? 2u : 0u);
    }
}

// Constrói a alça com os valores padrão do mapa da plataforma.
Rv32Flash Rv32FlashPlatformNew(void) {
    return Rv32FlashNew(RV32_FLASH_DEFAULT_BASE, RV32_FLASH_DEFAULT_PAGE_BYTES);
}
