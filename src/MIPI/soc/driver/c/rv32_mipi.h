// SPDX-License-Identifier: Apache-2.0
// Driver C23 do receptor de captura MIPI. Os endereços das instâncias
// vêm do mapa da plataforma.
#ifndef RV32_MIPI_H
#define RV32_MIPI_H

#include <stddef.h>
#include <stdint.h>

// Alça do receptor MIPI. Construa com Rv32MipiNew; os campos são estado
// interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Mipi;

// Cria a alça da instância de plataforma `instance`, um índice a partir
// de zero e nunca um endereço MMIO. Não faz acesso MMIO nem reseta ou
// habilita o hardware. Instância inexistente ou inválida devolve uma
// alça inválida.
Rv32Mipi Rv32MipiNew(size_t instance);
// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32MipiValid(Rv32Mipi device);
// Número de instâncias que a plataforma declara.
size_t Rv32MipiInstanceCount(void);

// Libera o reset do receptor externo e habilita seu domínio de clock.
void Rv32MipiEnable(Rv32Mipi device, bool enabled);

// Habilita a interrupção de quadro pronto.
void Rv32MipiFrameInterrupt(Rv32Mipi device, bool enabled);

// Habilita a interrupção de erro do receptor.
void Rv32MipiErrorInterrupt(Rv32Mipi device, bool enabled);

// Informa se há uma captura em andamento.
bool Rv32MipiBusy(Rv32Mipi device);

// Informa se há um quadro completo disponível.
bool Rv32MipiReady(Rv32Mipi device);

// Informa se há um erro de captura pendente.
bool Rv32MipiHasError(Rv32Mipi device);

// Reconhece as flags de quadro pronto e de erro com escritas W1C.
void Rv32MipiClearEvents(Rv32Mipi device);

// Número de quadros completos capturados.
uint32_t Rv32MipiFrameCount(Rv32Mipi device);

// Largura do quadro em bytes por linha.
uint16_t Rv32MipiWidth(Rv32Mipi device);

// Altura do quadro em linhas.
uint16_t Rv32MipiHeight(Rv32Mipi device);

// Pede uma captura. Receptor desabilitado ou ocupado bloqueia o pedido
// e a função devolve falso.
bool Rv32MipiStart(Rv32Mipi device);

// Capacidade da memória de quadro, em palavras de 32 bits, calculada
// da geometria atual.
size_t Rv32MipiWordCount(Rv32Mipi device);

// Lê `count` palavras do quadro a partir de `first` enquanto a captura
// está parada. Devolve falso se os argumentos são inválidos ou se há
// captura em andamento. Não inventa tempo de acomodação.
bool Rv32MipiReadWords(Rv32Mipi device, size_t first, uint32_t* words,
                       size_t count);

// Escolhe o tipo de dado do pacote longo (de 16 a 63) e o passo de
// linha, que não pode ser zero, com a captura parada. Devolve falso
// se o argumento é inválido ou o receptor está ocupado.
bool Rv32MipiConfigure(Rv32Mipi device, uint8_t data_type, uint8_t line_step);

// Zera os contadores saturantes de ECC, CRC e descartes com uma
// escrita de zero.
void Rv32MipiClearErrorCounts(Rv32Mipi device);

#endif
