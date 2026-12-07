// SPDX-License-Identifier: Apache-2.0
// Driver C23 do LCD de caracteres. Os endereços das instâncias vêm do
// mapa da plataforma.
#ifndef RV32_LCD_H
#define RV32_LCD_H

#include <stddef.h>
#include <stdint.h>

// Alça do LCD de caracteres. Construa com Rv32LcdNew; os campos são estado
// interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Lcd;

// Cria a alça da instância de plataforma `instance`, um índice a partir
// de zero e nunca um endereço MMIO. Não faz acesso MMIO nem reseta ou
// habilita o hardware. Instância inexistente ou inválida devolve uma
// alça inválida.
Rv32Lcd Rv32LcdNew(size_t instance);
// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32LcdValid(Rv32Lcd device);
// Número de instâncias que a plataforma declara.
size_t Rv32LcdInstanceCount(void);

// Informa se a inicialização ou uma operação enfileirada do LCD está
// ativa.
bool Rv32LcdBusy(Rv32Lcd device);

// Informa se a inicialização do hardware está ativa.
bool Rv32LcdInitializing(Rv32Lcd device);

// Quantidade de comandos e bytes de dado na fila.
uint8_t Rv32LcdQueueLevel(Rv32Lcd device);

// Habilita a interrupção de fila vazia.
void Rv32LcdEmptyInterrupt(Rv32Lcd device, bool enabled);

// Usa a linha de ocupado do LCD quando este backend a oferece.
void Rv32LcdBusyPolling(Rv32Lcd device, bool enabled);

// Controla a saída de alimentação do LCD.
void Rv32LcdPower(Rv32Lcd device, bool enabled);

// Controla a saída da luz de fundo do LCD.
void Rv32LcdBacklight(Rv32Lcd device, bool enabled);

// Limpa só as flags de escrita descartada e de timeout (W1C).
void Rv32LcdClearErrors(Rv32Lcd device);

// Enfileira um comando do controlador sem esperar. Devolve falso se a
// alça é inválida ou a fila está bloqueada.
bool Rv32LcdTryCommand(Rv32Lcd device, uint8_t value);

// Enfileira um caractere sem esperar. Devolve falso se a alça é
// inválida ou a fila está bloqueada.
bool Rv32LcdTryWrite(Rv32Lcd device, uint8_t value);

// Enfileira a limpeza do display. O hardware impõe o atraso de execução
// necessário.
bool Rv32LcdClear(Rv32Lcd device);

// Enfileira o posicionamento do cursor, validado para o display de
// 16 colunas por 2 linhas. Devolve falso se a posição é inválida.
bool Rv32LcdCursor(Rv32Lcd device, size_t row, size_t column);

#endif
