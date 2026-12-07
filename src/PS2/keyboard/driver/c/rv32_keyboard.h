// SPDX-License-Identifier: Apache-2.0
// Driver C23 do teclado PS/2.
#ifndef RV32_KEYBOARD_H
#define RV32_KEYBOARD_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância. Construa com Rv32KeyboardNew; os campos são
// estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Keyboard;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Keyboard Rv32KeyboardNew(size_t instance);
// Informa se o identificador tem base não nula e alinhada, com a janela de
// registradores dentro do espaço de endereços.
bool Rv32KeyboardValid(Rv32Keyboard device);
// Número de instâncias de teclado PS/2 da plataforma.
size_t Rv32KeyboardInstanceCount(void);

// Retira um byte de código de varredura do conjunto 2 e o grava em `value`;
// devolve falso se a fila está vazia.
bool Rv32KeyboardTryRead(Rv32Keyboard device, uint8_t* value);

// Envia um comando ao teclado somente se o transmissor está pronto; devolve
// falso caso contrário.
bool Rv32KeyboardTryCommand(Rv32Keyboard device, uint8_t value);

// Quantidade de bytes de código de varredura na fila.
uint8_t Rv32KeyboardQueueLevel(Rv32Keyboard device);

// Indica se há um byte de código de varredura disponível.
bool Rv32KeyboardReady(Rv32Keyboard device);

// Habilita ou desabilita a interrupção de recepção de código de varredura.
void Rv32KeyboardReceiveInterrupt(Rv32Keyboard device, bool enabled);

// Habilita ou desabilita as interrupções de erro de quadro e de estouro.
void Rv32KeyboardErrorInterrupt(Rv32Keyboard device, bool enabled);

// Limpa apenas o estouro de recepção, o erro de recepção e o comando
// descartado.
void Rv32KeyboardClearErrors(Rv32Keyboard device);

#endif
