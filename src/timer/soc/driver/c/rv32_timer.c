// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores do temporizador.
#include "rv32_timer.h"

#include <rv32_timer_platform.h>

// Endereço do registrador de deslocamento `offset` em bytes, como
// ponteiro volátil.
static volatile uint32_t* TimerReg(Rv32Timer timer, uintptr_t offset) {
    return (volatile uint32_t*)(timer.base + offset);
}

// Cria a alça a partir do endereço base `base`. Base nula,
// desalinhada ou que não cabe no espaço de endereços dá uma alça
// inválida.
Rv32Timer Rv32TimerNew(uintptr_t base) {
    Rv32Timer timer = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 28) {
        timer.base = base;
    }

    return timer;
}

// Informa se a alça tem base válida.
bool Rv32TimerValid(Rv32Timer timer) { return timer.base != 0; }

// Liga ou desliga o bit `bit` do registrador de controle, com leitura,
// modificação e escrita. Não faz nada se a alça é inválida.
static void ConfigureBit(Rv32Timer timer, uint32_t bit, bool enabled) {
    if (!Rv32TimerValid(timer)) {
        return;
    }

    uint32_t value = *TimerReg(timer, 0x00);

    *TimerReg(timer, 0x00) = enabled ? value | bit : value & ~bit;
}

// Inicia a contagem.
void Rv32TimerStart(Rv32Timer timer) { ConfigureBit(timer, 1, true); }

// Para a contagem.
void Rv32TimerStop(Rv32Timer timer) { ConfigureBit(timer, 1, false); }

// Liga ou desliga o modo de disparo único.
void Rv32TimerOneShot(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 2, enabled);
}

// Habilita ou desabilita a interrupção de estouro.
void Rv32TimerIrqEnable(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 8, enabled);
}

// Habilita ou desabilita a saída PWM.
void Rv32TimerPwmEnable(Rv32Timer timer, bool enabled) {
    ConfigureBit(timer, 4, enabled);
}

// Define o valor de topo da contagem.
void Rv32TimerSetTop(Rv32Timer timer, uint32_t top) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x0c) = top;
    }
}

// Define o ciclo ativo do PWM.
void Rv32TimerSetDuty(Rv32Timer timer, uint32_t duty) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x10) = duty;
    }
}

// Grava o divisor como ciclos menos um, porque o divisor do
// hardware é o prescaler mais um. Zero ciclos é rejeitado.
bool Rv32TimerSetDivider(Rv32Timer timer, uint32_t cycles) {
    if (!Rv32TimerValid(timer) || cycles == 0) {
        return false;
    }

    *TimerReg(timer, 0x1c) = cycles - 1;

    return true;
}

// Carrega o contador com `ticks`.
void Rv32TimerLoad(Rv32Timer timer, uint32_t ticks) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x04) = ticks;
    }
}

// Pede o reset do contador.
void Rv32TimerReset(Rv32Timer timer) {
    if (Rv32TimerValid(timer)) {
        *TimerReg(timer, 0x08) = 0;
    }
}

// Lê o valor atual do contador.
uint32_t Rv32TimerCount(Rv32Timer timer) {
    return Rv32TimerValid(timer) ? *TimerReg(timer, 0x04) : 0;
}

// Lê o evento de estouro e, se pendente, o limpa por uma escrita W1C do bit 0.
bool Rv32TimerOverflowReadClear(Rv32Timer timer) {
    if (!Rv32TimerValid(timer)) {
        return false;
    }

    volatile uint32_t* status = TimerReg(timer, 0x14);
    const bool pending = (*status & 1) != 0;

    if (pending) {
        *status = 1;
    }

    return pending;
}

// Lê o nível atual da saída PWM.
bool Rv32TimerPwmRead(Rv32Timer timer) {
    return Rv32TimerValid(timer) && (*TimerReg(timer, 0x18) & 1) != 0;
}

// Cria a alça com a base padrão gerada a partir da plataforma.
Rv32Timer Rv32TimerPlatformNew(void) {
    return Rv32TimerNew(RV32_TIMER_DEFAULT_BASE);
}
