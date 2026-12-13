// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_PLIC_H
#define RV32_PLIC_H

#include <stddef.h>
#include <stdint.h>

// Alça de uma instância do PLIC: base, número de fontes e a maior prioridade
// representável com a largura de prioridade da instância.
typedef struct {
    uintptr_t base;
    size_t source_count;
    uint32_t max_priority;
} Rv32Plic;

// Cria a alça. Os IDs de fonte vão de 1 a source_count (zero é reservado) e os
// bits de prioridade vão de 1 a 32. Argumentos inválidos dão uma alça inválida.
Rv32Plic Rv32PlicNew(uintptr_t base, size_t source_count, size_t priority_bits);
// Indica se a alça tem base e ao menos uma fonte.
bool Rv32PlicValid(Rv32Plic plic);
// Define a prioridade de uma fonte; falso se a fonte ou a prioridade forem
// inválidas, sem acesso ao hardware.
bool Rv32PlicSetPriority(Rv32Plic plic, size_t source, uint32_t priority);
// Define o limiar de prioridade; falso se a alça ou o valor forem inválidos.
bool Rv32PlicSetThreshold(Rv32Plic plic, uint32_t threshold);
// Habilita ou desabilita uma fonte. É leitura, modificação e escrita:
// serialize contra configurações concorrentes.
bool Rv32PlicEnable(Rv32Plic plic, size_t source, bool enabled);
// Lê se a fonte está pendente, sem consumir o pedido.
bool Rv32PlicPending(Rv32Plic plic, size_t source);
// Reivindica o pedido pendente vencedor e o consome; zero indica que não há
// candidato. O limiar não afeta o claim.
size_t Rv32PlicClaim(Rv32Plic plic);
// Informa a conclusão do atendimento da fonte reivindicada.
bool Rv32PlicComplete(Rv32Plic plic, size_t source);

// Construtor gerado da plataforma: o endereço e as larguras vêm do mapa.
Rv32Plic Rv32PlicPlatformNew(void);

#endif
