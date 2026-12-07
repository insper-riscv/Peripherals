// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_I2C_H
#define RV32_I2C_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do controlador I2C; construa com Rv32I2cNew, os
// campos são estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32I2c;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32I2c Rv32I2cNew(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32I2cValid(Rv32I2c device);
// Devolve a quantidade de instâncias I2C da plataforma.
size_t Rv32I2cInstanceCount(void);

// Liga ou desliga o controlador I2C.
void Rv32I2cEnable(Rv32I2c device, bool enabled);

// Habilita ou desabilita a interrupção de comando concluído.
void Rv32I2cDoneInterrupt(Rv32I2c device, bool enabled);

// Habilita ou desabilita as interrupções de NACK, perda de arbitragem e comando
// rejeitado.
void Rv32I2cErrorInterrupt(Rv32I2c device, bool enabled);

// Aborta e libera o barramento, preservando as habilitações de interrupção.
void Rv32I2cAbort(Rv32I2c device);

// Diz se há um comando em execução.
bool Rv32I2cBusy(Rv32I2c device);

// Diz se ainda há uma transação aberta no barramento.
bool Rv32I2cBusActive(Rv32I2c device);

// Diz se o último comando foi concluído.
bool Rv32I2cDone(Rv32I2c device);

// Diz se o escravo deixou de confirmar (NACK).
bool Rv32I2cNack(Rv32I2c device);

// Diz se a arbitragem do barramento foi perdida.
bool Rv32I2cArbitrationLost(Rv32I2c device);

// Diz se o hardware rejeitou um comando.
bool Rv32I2cRejected(Rv32I2c device);

// Limpa só as flags persistentes de conclusão e erro (escrita de 1 para
// limpar).
void Rv32I2cClearEvents(Rv32I2c device);

// Configura o divisor do clock I2C; valores abaixo de 2 ou handle inválido
// devolvem falso.
bool Rv32I2cSetDivider(Rv32I2c device, uint16_t divider);

// Envia uma ação válida de barramento sem esperar. Devolve falso se o
// controlador estiver desabilitado ou ocupado, se a combinação de ações for
// inválida ou se a ação exigir uma transação aberta e não houver.
bool Rv32I2cCommand(Rv32I2c device, uint8_t actions, uint8_t value);

// Enfileira START seguido da escrita de `value`; o estado desabilitado, ocupado
// ou de barramento fechado pode bloquear a ação.
bool Rv32I2cStartWrite(Rv32I2c device, uint8_t value);

// Enfileira a escrita de `value` numa transação aberta; o estado desabilitado,
// ocupado ou de barramento fechado pode bloquear a ação.
bool Rv32I2cWriteByte(Rv32I2c device, uint8_t value);

// Enfileira a escrita de `value` seguida de STOP; o estado desabilitado,
// ocupado ou de barramento fechado pode bloquear a ação.
bool Rv32I2cWriteStop(Rv32I2c device, uint8_t value);

// Enfileira a leitura de um byte com a transação continuando aberta; o byte
// fica disponível em Rv32I2cReceivedByte. O estado desabilitado, ocupado ou de
// barramento fechado pode bloquear a ação.
bool Rv32I2cReadAck(Rv32I2c device);

// Enfileira a leitura do último byte seguida de STOP; o byte fica disponível em
// Rv32I2cReceivedByte. O estado desabilitado, ocupado ou de barramento fechado
// pode bloquear a ação.
bool Rv32I2cReadStop(Rv32I2c device);

// Enfileira STOP para encerrar a transação; o estado desabilitado, ocupado ou
// de barramento fechado pode bloquear a ação.
bool Rv32I2cStop(Rv32I2c device);

// Lê o byte do último comando de leitura concluído.
uint8_t Rv32I2cReceivedByte(Rv32I2c device);

#endif
