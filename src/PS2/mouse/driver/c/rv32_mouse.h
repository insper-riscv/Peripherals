// SPDX-License-Identifier: Apache-2.0
// Driver C23 do mouse PS/2.
#ifndef RV32_MOUSE_H
#define RV32_MOUSE_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância. Construa com Rv32MouseNew; os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Mouse;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Mouse Rv32MouseNew(size_t instance);
// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32MouseValid(Rv32Mouse device);
// Número de instâncias de mouse PS/2 da plataforma.
size_t Rv32MouseInstanceCount(void);

// Lê o status uma vez; a leitura limpa as flags NEW, OVERFLOW e ERROR.
uint32_t Rv32MouseReadStatusClear(Rv32Mouse device);

// Consome o deslocamento X acumulado, com sinal.
int32_t Rv32MouseTakeDx(Rv32Mouse device);

// Consome o deslocamento Y acumulado, com sinal.
int32_t Rv32MouseTakeDy(Rv32Mouse device);

// Lê os bits dos botões esquerdo, direito e do meio, sem limpar o movimento.
uint8_t Rv32MouseButtons(Rv32Mouse device);

// Habilita ou desabilita a interrupção de novo pacote; a leitura do status
// limpa a causa.
void Rv32MouseEnableInterrupt(Rv32Mouse device, bool enabled);

// Reinicia a inicialização do mouse preservando o bit de habilitação da
// interrupção.
void Rv32MouseReinitialize(Rv32Mouse device);

#endif
