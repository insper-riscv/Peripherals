// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_IR_H
#define RV32_IR_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do receptor infravermelho; construa com Rv32IrNew, os
// campos são estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Ir;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Ir Rv32IrNew(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32IrValid(Rv32Ir device);
// Devolve a quantidade de instâncias IR da plataforma.
size_t Rv32IrInstanceCount(void);

// Habilita ou desabilita a recepção sem descartar os quadros pendentes.
void Rv32IrEnable(Rv32Ir device, bool enabled);

// Habilita ou desabilita a interrupção de quadro disponível.
void Rv32IrFrameInterrupt(Rv32Ir device, bool enabled);

// Habilita ou desabilita as interrupções de quadro malformado e de estouro.
void Rv32IrErrorInterrupt(Rv32Ir device, bool enabled);

// Aceita ou recusa os endereços NEC estendidos de 16 bits.
void Rv32IrExtendedAddresses(Rv32Ir device, bool enabled);

// Habilita ou desabilita a interrupção de medida bruta de tempo.
void Rv32IrRawInterrupt(Rv32Ir device, bool enabled);

// Descarta os quadros enfileirados sem alterar as habilitações.
void Rv32IrFlush(Rv32Ir device);

// Diz se há um quadro NEC completo na fila.
bool Rv32IrReady(Rv32Ir device);

// Limpa as flags de erro de quadro, estouro e medida bruta nova (escrita de 1
// para limpar).
void Rv32IrClearEvents(Rv32Ir device);

// Retira um quadro NEC empacotado da fila e o grava em `value`. Devolve falso
// se a fila estiver vazia ou `value` for nulo.
bool Rv32IrTryRead(Rv32Ir device, uint32_t* value);

// Lê a duração, em ciclos, da marca infravermelha mais recente.
uint32_t Rv32IrRawMarkCycles(Rv32Ir device);

// Lê a duração, em ciclos, do espaço infravermelho mais recente.
uint32_t Rv32IrRawSpaceCycles(Rv32Ir device);

#endif
