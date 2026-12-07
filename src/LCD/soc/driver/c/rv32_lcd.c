// SPDX-License-Identifier: Apache-2.0
// Acesso aos registradores do LCD de caracteres.
#include "rv32_lcd.h"

#include <rv32_lcd_platform.h>

#include "rv32_mmio.h"

// Endereços base das instâncias, gerados a partir da plataforma.
static constexpr uintptr_t kInstanceBases[] = RV32_LCD_BASES;
// Quantidade de instâncias da plataforma. É `const` e não `constexpr`
// porque o -Wtype-limits reprova comparar com a contagem zero dos
// cabeçalhos de plataforma de reserva.
static const size_t kInstanceCount = RV32_LCD_INSTANCE_COUNT;

// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32LcdValid(Rv32Lcd device) {
    return device.base != 0 && device.base % 4 == 0 &&
           device.base <= UINTPTR_MAX - 23;
}

// Número de instâncias que a plataforma declara.
size_t Rv32LcdInstanceCount(void) { return kInstanceCount; }

// Cria a alça da instância `instance`. Não faz acesso MMIO e devolve
// uma alça inválida se a instância não existe ou a configuração é
// inválida.
Rv32Lcd Rv32LcdNew(size_t instance) {
    Rv32Lcd device = {0};

    if (instance < kInstanceCount) {
        device.base = kInstanceBases[instance];
    }

    if (!Rv32LcdValid(device)) {
        device.base = 0;
    }

    return device;
}

// Lê o registrador de índice `word`, em palavras de 32 bits. Devolve 0
// se a alça é inválida.
static uint32_t ReadReg(Rv32Lcd device, size_t word) {
    return Rv32LcdValid(device) ? Rv32MmioRead32(device.base + word * 4u) : 0;
}

// Escreve `value` no registrador de índice `word`. Não faz nada se a
// alça é inválida.
static void WriteReg(Rv32Lcd device, size_t word, uint32_t value) {
    if (Rv32LcdValid(device)) {
        Rv32MmioWrite32(device.base + word * 4u, value);
    }
}

// Troca só os bits de `mask` do registrador `word` por `value`, com
// leitura, modificação e escrita. O chamador serializa os escritores.
static void UpdateReg(Rv32Lcd device, size_t word, uint32_t mask,
                      uint32_t value) {
    WriteReg(device, word, (ReadReg(device, word) & ~mask) | (value & mask));
}

// Informa se a inicialização ou uma operação enfileirada do LCD está
// ativa.
bool Rv32LcdBusy(Rv32Lcd device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 0)) != 0;
}

// Informa se a inicialização do hardware está ativa.
bool Rv32LcdInitializing(Rv32Lcd device) {
    return (ReadReg(device, 2) & (UINT32_C(1) << 3)) != 0;
}

// Quantidade de comandos e bytes de dado na fila.
uint8_t Rv32LcdQueueLevel(Rv32Lcd device) {
    return (uint8_t)((ReadReg(device, 2) >> 8) & UINT32_C(255));
}

// Habilita a interrupção de fila vazia.
void Rv32LcdEmptyInterrupt(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(1), enabled ? UINT32_C(1) : 0);
}

// Usa a linha de ocupado do LCD quando este backend a oferece.
void Rv32LcdBusyPolling(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(2), enabled ? UINT32_C(2) : 0);
}

// Controla a saída de alimentação do LCD.
void Rv32LcdPower(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(4), enabled ? UINT32_C(4) : 0);
}

// Controla a saída da luz de fundo do LCD.
void Rv32LcdBacklight(Rv32Lcd device, bool enabled) {
    UpdateReg(device, 3, UINT32_C(8), enabled ? UINT32_C(8) : 0);
}

// Limpa só as flags de escrita descartada e de timeout (W1C).
void Rv32LcdClearErrors(Rv32Lcd device) { WriteReg(device, 2, UINT32_C(48)); }

// Enfileira um comando do controlador sem esperar. Devolve falso se a
// alça é inválida ou a fila está bloqueada.
bool Rv32LcdTryCommand(Rv32Lcd device, uint8_t value) {
    if (!Rv32LcdValid(device) || (ReadReg(device, 2) & UINT32_C(2)) != 0) {
        return false;
    }

    WriteReg(device, 0, (uint32_t)value);

    return true;
}

// Enfileira um caractere sem esperar. Devolve falso se a alça é
// inválida ou a fila está bloqueada.
bool Rv32LcdTryWrite(Rv32Lcd device, uint8_t value) {
    if (!Rv32LcdValid(device) || (ReadReg(device, 2) & UINT32_C(2)) != 0) {
        return false;
    }

    WriteReg(device, 1, (uint32_t)value);

    return true;
}

// Enfileira a limpeza do display. O hardware impõe o atraso de execução
// necessário.
bool Rv32LcdClear(Rv32Lcd device) { return Rv32LcdTryCommand(device, 1); }

// Enfileira o posicionamento do cursor, validado para o display de
// 16 colunas por 2 linhas. Devolve falso se a posição é inválida.
bool Rv32LcdCursor(Rv32Lcd device, size_t row, size_t column) {
    if (row >= 2 || column >= 16) {
        return false;
    }

    return Rv32LcdTryCommand(
        device, (uint8_t)(0x80u | (row == 0 ? 0u : 0x40u) | column));
}
