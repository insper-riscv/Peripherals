// SPDX-License-Identifier: Apache-2.0
#include "rv32_clint.h"

#include <rv32_clint_platform.h>

// Devolve o ponteiro volátil do registrador no deslocamento dado em bytes.
static volatile uint32_t* ClintReg(Rv32Clint clint, uintptr_t offset) {
    return (volatile uint32_t*)(clint.base + offset);
}

// Valida a base e devolve a alça; base inválida dá uma alça zerada.
Rv32Clint Rv32ClintNew(uintptr_t base) {
    Rv32Clint clint = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 0xbffc) {
        clint.base = base;
    }

    return clint;
}

// Uma alça é válida quando a base não é nula.
bool Rv32ClintValid(Rv32Clint clint) { return clint.base != 0; }

// Relê o alto até que não mude entre as duas leituras, evitando rasgo do
// contador de 64 bits em acessos de 32 bits.
uint64_t Rv32ClintTime(Rv32Clint clint) {
    if (!Rv32ClintValid(clint)) {
        return 0;
    }

    uint32_t high;
    uint32_t low;
    uint32_t check;

    do {
        high = *ClintReg(clint, 0xbffc);
        low = *ClintReg(clint, 0xbff8);
        check = *ClintReg(clint, 0xbffc);
    } while (high != check);

    return ((uint64_t)high << 32) | low;
}

// Escreve primeiro todos uns no baixo para que o prazo parcial nunca fique
// menor que o tempo atual, depois o alto e por fim o baixo definitivo.
void Rv32ClintSetDeadline(Rv32Clint clint, uint64_t deadline) {
    if (!Rv32ClintValid(clint)) {
        return;
    }

    *ClintReg(clint, 0x4000) = UINT32_MAX;
    *ClintReg(clint, 0x4004) = (uint32_t)(deadline >> 32);
    *ClintReg(clint, 0x4000) = (uint32_t)deadline;
}

// Escreve o bit de pendência da interrupção de software (MSIP).
void Rv32ClintSoftwareIrq(Rv32Clint clint, bool pending) {
    if (Rv32ClintValid(clint)) {
        *ClintReg(clint, 0x0000) = pending ? 1 : 0;
    }
}

// Lê o bit de pendência da interrupção de software (MSIP).
bool Rv32ClintSoftwareIrqPending(Rv32Clint clint) {
    return Rv32ClintValid(clint) && (*ClintReg(clint, 0x0000) & 1) != 0;
}

// Constrói a alça com a base padrão do mapa da plataforma.
Rv32Clint Rv32ClintPlatformNew(void) {
    return Rv32ClintNew(RV32_CLINT_DEFAULT_BASE);
}
