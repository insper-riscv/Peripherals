// SPDX-License-Identifier: Apache-2.0
#include "rv32_plic.h"

#include <rv32_plic_platform.h>

// Devolve o ponteiro volátil do registrador no deslocamento dado em bytes.
static volatile uint32_t* PlicReg(Rv32Plic plic, uintptr_t offset) {
    return (volatile uint32_t*)(plic.base + offset);
}

// Valida os argumentos e monta a alça; a prioridade máxima vem dos bits.
Rv32Plic Rv32PlicNew(uintptr_t base, size_t source_count,
                     size_t priority_bits) {
    Rv32Plic plic = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 0x200004 &&
        source_count > 0 && source_count <= 1023 && priority_bits > 0 &&
        priority_bits <= 32) {
        plic.base = base;
        plic.source_count = source_count;
        plic.max_priority = UINT32_MAX >> (32 - priority_bits);
    }

    return plic;
}

// Uma alça é válida com base não nula e ao menos uma fonte.
bool Rv32PlicValid(Rv32Plic plic) {
    return plic.base != 0 && plic.source_count > 0;
}

// Confere a alça e se a fonte está entre 1 e source_count.
static bool ValidSource(Rv32Plic plic, size_t source) {
    return Rv32PlicValid(plic) && source > 0 && source <= plic.source_count;
}

// Escreve a prioridade da fonte no registrador de prioridades.
bool Rv32PlicSetPriority(Rv32Plic plic, size_t source, uint32_t priority) {
    if (!ValidSource(plic, source) || priority > plic.max_priority) {
        return false;
    }

    *PlicReg(plic, 4 * source) = priority;

    return true;
}

// Escreve o limiar de prioridade do contexto.
bool Rv32PlicSetThreshold(Rv32Plic plic, uint32_t threshold) {
    if (!Rv32PlicValid(plic) || threshold > plic.max_priority) {
        return false;
    }

    *PlicReg(plic, 0x200000) = threshold;

    return true;
}

// Liga ou desliga o bit da fonte no registrador de habilitação (leitura,
// modificação e escrita).
bool Rv32PlicEnable(Rv32Plic plic, size_t source, bool enabled) {
    if (!ValidSource(plic, source)) {
        return false;
    }

    volatile uint32_t* reg = PlicReg(plic, 0x2000 + 4 * (source / 32));
    uint32_t bit = UINT32_C(1) << (source % 32);
    uint32_t value = *reg;

    *reg = enabled ? value | bit : value & ~bit;

    return true;
}

// Lê o bit de pendência da fonte, sem efeito colateral.
bool Rv32PlicPending(Rv32Plic plic, size_t source) {
    if (!ValidSource(plic, source)) {
        return false;
    }

    uint32_t value = *PlicReg(plic, 0x1000 + 4 * (source / 32));

    return (value & (UINT32_C(1) << (source % 32))) != 0;
}

// Lê o registrador de claim, que consome o pedido vencedor.
size_t Rv32PlicClaim(Rv32Plic plic) {
    return Rv32PlicValid(plic) ? *PlicReg(plic, 0x200004) : 0;
}

// Escreve o ID da fonte no registrador de complete.
bool Rv32PlicComplete(Rv32Plic plic, size_t source) {
    if (!ValidSource(plic, source)) {
        return false;
    }

    *PlicReg(plic, 0x200004) = (uint32_t)source;

    return true;
}

// Constrói a alça com os valores padrão do mapa da plataforma.
Rv32Plic Rv32PlicPlatformNew(void) {
    return Rv32PlicNew(RV32_PLIC_DEFAULT_BASE, RV32_PLIC_DEFAULT_SOURCE_COUNT,
                       RV32_PLIC_DEFAULT_PRIORITY_BITS);
}
