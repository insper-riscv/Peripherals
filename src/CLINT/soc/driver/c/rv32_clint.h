// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_CLINT_H
#define RV32_CLINT_H

#include <stddef.h>
#include <stdint.h>

// Alça de uma instância do CLINT; guarda só o endereço base dos registradores.
typedef struct {
    uintptr_t base;
} Rv32Clint;

// Cria a alça a partir do endereço base. Base nula, desalinhada ou que não
// comporta a janela de registradores produz uma alça inválida.
Rv32Clint Rv32ClintNew(uintptr_t base);
// Indica se a alça aponta para um CLINT presente (base não nula).
bool Rv32ClintValid(Rv32Clint clint);
// Lê o contador de 64 bits ao vivo de forma coerente (alto, baixo, alto).
uint64_t Rv32ClintTime(Rv32Clint clint);
// Programa o prazo de 64 bits na ordem baixo=todos uns, alto, baixo, sem
// disparos espúrios no meio da atualização.
void Rv32ClintSetDeadline(Rv32Clint clint, uint64_t deadline);
// Liga ou desliga o pedido de interrupção de software.
void Rv32ClintSoftwareIrq(Rv32Clint clint, bool pending);
// Lê se a interrupção de software está pendente.
bool Rv32ClintSoftwareIrqPending(Rv32Clint clint);

// Construtor gerado da plataforma: o endereço vem do mapa, não da aplicação.
Rv32Clint Rv32ClintPlatformNew(void);

#endif
