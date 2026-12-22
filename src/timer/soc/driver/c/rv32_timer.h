// SPDX-License-Identifier: Apache-2.0
// Driver C23 do temporizador. O endereço da instância vem do mapa da
// plataforma.
#ifndef RV32_TIMER_H
#define RV32_TIMER_H

#include <stddef.h>
#include <stdint.h>

// Alça do temporizador. Construa com Rv32TimerNew.
typedef struct {
    uintptr_t base;
} Rv32Timer;

// Cria a alça a partir do endereço base `base`. Base nula,
// desalinhada ou que não cabe no espaço de endereços dá uma alça
// inválida.
Rv32Timer Rv32TimerNew(uintptr_t base);
// Informa se a alça tem base válida.
bool Rv32TimerValid(Rv32Timer timer);
// Inicia a contagem. A configuração deve ser serializada contra
// outros escritores.
void Rv32TimerStart(Rv32Timer timer);
// Para a contagem.
void Rv32TimerStop(Rv32Timer timer);
// Liga ou desliga o modo de disparo único.
void Rv32TimerOneShot(Rv32Timer timer, bool enabled);
// Habilita ou desabilita a interrupção de estouro.
void Rv32TimerIrqEnable(Rv32Timer timer, bool enabled);
// Habilita ou desabilita a saída PWM.
void Rv32TimerPwmEnable(Rv32Timer timer, bool enabled);
// Define o valor de topo da contagem.
void Rv32TimerSetTop(Rv32Timer timer, uint32_t top);
// Define o ciclo ativo do PWM.
void Rv32TimerSetDuty(Rv32Timer timer, uint32_t duty);
// Define o divisor de clock em ciclos. O divisor do hardware é o
// prescaler mais um, e zero ciclos é rejeitado.
bool Rv32TimerSetDivider(Rv32Timer timer, uint32_t cycles);
// Carrega o contador com `ticks`.
void Rv32TimerLoad(Rv32Timer timer, uint32_t ticks);
// Pede o reset do contador.
void Rv32TimerReset(Rv32Timer timer);
// Lê o valor atual do contador.
uint32_t Rv32TimerCount(Rv32Timer timer);
// Lê o evento de estouro e o limpa por escrita W1C. Um estouro posterior à
// leitura continua pendente.
bool Rv32TimerOverflowReadClear(Rv32Timer timer);
// Lê o nível atual da saída PWM.
bool Rv32TimerPwmRead(Rv32Timer timer);

// Construtor gerado da plataforma, sem endereços nem larguras
// escolhidos pela aplicação.
Rv32Timer Rv32TimerPlatformNew(void);

#endif
