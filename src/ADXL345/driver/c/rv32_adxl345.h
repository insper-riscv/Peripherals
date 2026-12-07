// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_ADXL345_H
#define RV32_ADXL345_H

#include <stddef.h>
#include <stdint.h>

// Handle de uma instância do acelerômetro ADXL345; construa com Rv32Adxl345New,
// os campos são estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Adxl345;

// Cria o handle da instância `instance`, índice da plataforma que começa em
// zero e nunca um endereço MMIO. Não acessa MMIO nem reseta ou habilita o
// hardware; instância inexistente ou inválida devolve um handle inválido.
Rv32Adxl345 Rv32Adxl345New(size_t instance);
// Informa se o handle é válido: base não nula, alinhada a 4 bytes e com a
// janela de registradores dentro do espaço de endereços.
bool Rv32Adxl345Valid(Rv32Adxl345 device);
// Devolve a quantidade de instâncias ADXL345 da plataforma.
size_t Rv32Adxl345InstanceCount(void);

// Lê a amostra bruta do eixo X, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345X(Rv32Adxl345 device);

// Lê a amostra bruta do eixo Y, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345Y(Rv32Adxl345 device);

// Lê a amostra bruta do eixo Z, com sinal; a escala depende da faixa e da
// resolução.
int32_t Rv32Adxl345Z(Rv32Adxl345 device);

// Diz se há uma transação ativa ou pendente.
bool Rv32Adxl345Busy(Rv32Adxl345 device);

// Diz se chegou uma amostra nova desde a última confirmação.
bool Rv32Adxl345SampleReady(Rv32Adxl345 device);

// Diz se alguma amostra chegou desde o reset.
bool Rv32Adxl345ValidSample(Rv32Adxl345 device);

// Diz se a configuração do dispositivo foi concluída.
bool Rv32Adxl345Configured(Rv32Adxl345 device);

// Limpa as flags de amostra e de NACK ou arbitragem do I2C com uma escrita só,
// sem ler, modificar e escrever.
void Rv32Adxl345ClearEvents(Rv32Adxl345 device);

// Habilita ou desabilita a configuração e a amostragem automáticas do
// dispositivo.
void Rv32Adxl345Enable(Rv32Adxl345 device, bool enabled);

// Habilita ou desabilita a interrupção de amostra disponível.
void Rv32Adxl345EnableInterrupt(Rv32Adxl345 device, bool enabled);

// Seleciona a operação em resolução total na próxima configuração.
void Rv32Adxl345FullResolution(Rv32Adxl345 device, bool enabled);

// Usa a linha externa de dado pronto no lugar da amostragem periódica.
void Rv32Adxl345InterruptTriggered(Rv32Adxl345 device, bool enabled);

// Lê o identificador devolvido pelo chip.
uint8_t Rv32Adxl345DeviceId(Rv32Adxl345 device);

// Configura o divisor do clock serial; o hardware I2C limita valores abaixo de
// dois.
void Rv32Adxl345SetDivider(Rv32Adxl345 device, uint16_t value);

// Configura a faixa de medição (0 a 3). Devolve falso para valor inválido.
bool Rv32Adxl345SetRange(Rv32Adxl345 device, uint8_t value);

// Configura a taxa de dados de saída (0 a 15). Devolve falso para valor
// inválido.
bool Rv32Adxl345SetRate(Rv32Adxl345 device, uint8_t value);

// Configura o período de amostragem, valor de 1 a 16777215. Devolve falso para
// valor fora da faixa.
bool Rv32Adxl345SetPeriod(Rv32Adxl345 device, uint32_t value);

#endif
