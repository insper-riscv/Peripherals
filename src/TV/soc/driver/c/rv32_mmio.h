// SPDX-License-Identifier: Apache-2.0
// Acesso MMIO de 8, 16 e 32 bits usado pelos drivers.
#ifndef RV32_DRIVER_MMIO_H
#define RV32_DRIVER_MMIO_H

#include <stdint.h>

// Os ganchos de teste modelam os efeitos colaterais do dispositivo. Em produção
// o acesso é sempre volátil. Serialize as operações de leitura, modificação e
// escrita contra interrupções e outros escritores.
#ifdef RV32_MMIO_TEST
// Lê a palavra de 32 bits em `address`.
uint32_t Rv32MmioRead32(uintptr_t address);
// Escreve a palavra de 32 bits `value` em `address`.
void Rv32MmioWrite32(uintptr_t address, uint32_t value);
// Escreve o byte `value` em `address`.
void Rv32MmioWrite8(uintptr_t address, uint8_t value);
// Escreve a meia palavra `value` em `address`.
void Rv32MmioWrite16(uintptr_t address, uint16_t value);
#else
// Lê a palavra de 32 bits em `address` por acesso volátil.
static inline uint32_t Rv32MmioRead32(uintptr_t address) {
    return *(volatile uint32_t*)address;
}

// Escreve a palavra de 32 bits `value` em `address` por acesso volátil.
static inline void Rv32MmioWrite32(uintptr_t address, uint32_t value) {
    *(volatile uint32_t*)address = value;
}

// Escreve o byte `value` em `address` por acesso volátil.
static inline void Rv32MmioWrite8(uintptr_t address, uint8_t value) {
    *(volatile uint8_t*)address = value;
}

// Escreve a meia palavra `value` em `address` por acesso volátil.
static inline void Rv32MmioWrite16(uintptr_t address, uint16_t value) {
    *(volatile uint16_t*)address = value;
}
#endif

#endif
