// SPDX-License-Identifier: Apache-2.0
// Driver C23 do receptor de captura de TV. Os endereços das instâncias
// vêm do mapa da plataforma.
#ifndef RV32_TV_H
#define RV32_TV_H

#include <stddef.h>
#include <stdint.h>

// Alça do receptor de vídeo analógico (TV). Construa com Rv32TvNew; os campos
// são estado interno do driver.
typedef struct {
    uintptr_t base;
} Rv32Tv;

// Cria a alça da instância de plataforma `instance`, um índice a partir
// de zero e nunca um endereço MMIO. Não faz acesso MMIO nem reseta ou
// habilita o hardware. Instância inexistente ou inválida devolve uma
// alça inválida.
Rv32Tv Rv32TvNew(size_t instance);
// Informa se a alça tem base alinhada e janela de registradores que
// cabe no espaço de endereços.
bool Rv32TvValid(Rv32Tv device);
// Número de instâncias que a plataforma declara.
size_t Rv32TvInstanceCount(void);

// Libera o reset do receptor externo e habilita seu domínio de clock.
void Rv32TvEnable(Rv32Tv device, bool enabled);

// Habilita a interrupção de quadro pronto.
void Rv32TvFrameInterrupt(Rv32Tv device, bool enabled);

// Habilita a interrupção de erro do receptor.
void Rv32TvErrorInterrupt(Rv32Tv device, bool enabled);

// Informa se há uma captura em andamento.
bool Rv32TvBusy(Rv32Tv device);

// Informa se há um quadro completo disponível.
bool Rv32TvReady(Rv32Tv device);

// Informa se há um erro de captura pendente.
bool Rv32TvHasError(Rv32Tv device);

// Reconhece as flags de quadro pronto e de erro com escritas W1C.
void Rv32TvClearEvents(Rv32Tv device);

// Número de quadros completos capturados.
uint32_t Rv32TvFrameCount(Rv32Tv device);

// Largura do quadro em pixels.
uint16_t Rv32TvWidth(Rv32Tv device);

// Altura do quadro em linhas.
uint16_t Rv32TvHeight(Rv32Tv device);

// Pede uma captura. Receptor desabilitado ou ocupado bloqueia o pedido
// e a função devolve falso.
bool Rv32TvStart(Rv32Tv device);

// Capacidade da memória de quadro, em palavras de 32 bits, calculada
// da geometria atual.
size_t Rv32TvWordCount(Rv32Tv device);

// Lê `count` palavras do quadro a partir de `first` enquanto a captura
// está parada. Devolve falso se os argumentos são inválidos ou se há
// captura em andamento. Não inventa tempo de acomodação.
bool Rv32TvReadWords(Rv32Tv device, size_t first, uint32_t* words,
                     size_t count);

// Define os fatores de decimação em X e Y, que não podem ser zero,
// com a captura parada. Devolve falso se algum é zero ou se há
// captura em andamento.
bool Rv32TvSetDecimation(Rv32Tv device, uint8_t x, uint8_t y);

#endif
