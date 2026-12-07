// SPDX-License-Identifier: Apache-2.0
// Driver C23 do GPIO. Os endereços de instância vêm do mapa da plataforma.
// Máscaras são valores lógicos; a polaridade física é aplicada pelo hardware.
#ifndef RV32_GPIO_H
#define RV32_GPIO_H

#include <stddef.h>
#include <stdint.h>

// Alça de um grupo de pinos: endereço base e quantidade de pinos implementados.
typedef struct {
    uintptr_t base;
    size_t pin_count;
} Rv32Gpio;

// Construtor de baixo nível; o código de aplicação usa Rv32GpioPlatformNew.
// A alça não aloca memória nem configura o hardware, e argumentos inválidos, de
// alinhamento ou de largura produzem uma alça inválida. Use o número real de
// bits do GPIO implementados, não o tamanho da janela de MMIO.
Rv32Gpio Rv32GpioNew(uintptr_t base, size_t pin_count);

// Bytes do arquivo de registradores de um grupo do bloco GPIO adaptativo.
static constexpr uint32_t kRv32GpioGroupBytes = 64U;

// Alça do grupo `group` de um bloco cujo primeiro grupo começa em `base`. Os
// índices de pino da alça são as posições na lista de membros do grupo, e
// pin_count é o tamanho do grupo.
Rv32Gpio Rv32GpioGroupNew(uintptr_t base, size_t group, size_t pin_count);

// Instâncias de GPIO que a plataforma pode declarar.
typedef enum {
    kRv32GpioDefaultInstance,
    kRv32GpioSwitchesInstance,
    kRv32GpioKeysInstance
} Rv32GpioInstance;

// Cria a alça da instância escolhida; endereço e largura são gerados da
// plataforma. Uma instância ausente devolve uma alça inválida sem tocar o
// hardware.
Rv32Gpio Rv32GpioPlatformNew(Rv32GpioInstance instance);

// Cria a alça do grupo lógico `group`; os grupos são achatados na ordem de
// declaração da plataforma.
Rv32Gpio Rv32GpioPlatformGroupNew(size_t group);
// Número de grupos lógicos declarados pela plataforma.
size_t Rv32GpioGroupCount(void);
// Indica se a alça tem base não nula e de 1 a 32 pinos.
bool Rv32GpioValid(Rv32Gpio gpio);

// Direção de um pino.
typedef enum { kRv32GpioInput, kRv32GpioOutputPin } Rv32GpioDirection;

// Modos de interrupção de um pino.
typedef enum {
    kRv32GpioIrqDisabled,
    kRv32GpioIrqRisingEdge,
    kRv32GpioIrqFallingEdge,
    kRv32GpioIrqBothEdges,
    kRv32GpioIrqHighLevel,
    kRv32GpioIrqLowLevel
} Rv32GpioIrqMode;

// Define a direção de um pino. Os índices de pino começam em zero e argumentos
// inválidos devolvem falso sem acessar o MMIO. É leitura, modificação e
// escrita: serialize os chamadores.
bool Rv32GpioPinDirection(Rv32Gpio gpio, size_t pin,
                          Rv32GpioDirection direction);
// Coloca o pino em nível alto ou baixo pelos registradores atômicos de set e
// clear.
bool Rv32GpioPinWrite(Rv32Gpio gpio, size_t pin, bool high);
// Inverte o pino pelo registrador atômico de toggle.
bool Rv32GpioPinToggle(Rv32Gpio gpio, size_t pin);
// Lê o nível sincronizado do pino em `*high`; falso se algum argumento for
// inválido.
bool Rv32GpioPinRead(Rv32Gpio gpio, size_t pin, bool* high);
// Configura o modo de interrupção de um pino sem alterar os demais. É leitura,
// modificação e escrita: serialize os chamadores.
bool Rv32GpioPinIrqConfigure(Rv32Gpio gpio, size_t pin, Rv32GpioIrqMode mode);
// Indica se o pino consta em um retrato de eventos lido por IrqReadClear.
bool Rv32GpioIrqContains(uint32_t snapshot, size_t pin);

// API de compatibilidade, que opera sobre máscaras inteiras de registrador.
// Substitui a direção de todos os pinos, com 1 para saída e 0 para entrada.
void Rv32GpioSetDirection(Rv32Gpio gpio, uint32_t outputs);
// Lê a máscara de direção, com 1 para saída.
uint32_t Rv32GpioGetDirection(Rv32Gpio gpio);
// Substitui a palavra de saída; a direção não é alterada.
void Rv32GpioWrite(Rv32Gpio gpio, uint32_t value);
// Lê a palavra de saída, não o nível dos pinos.
uint32_t Rv32GpioReadOutput(Rv32Gpio gpio);
// Liga os bits da máscara em uma única escrita, sem leitura, modificação e
// escrita.
void Rv32GpioSet(Rv32Gpio gpio, uint32_t mask);
// Desliga os bits da máscara em uma única escrita.
void Rv32GpioClear(Rv32Gpio gpio, uint32_t mask);
// Inverte os bits da máscara em uma única escrita.
void Rv32GpioToggle(Rv32Gpio gpio, uint32_t mask);
// Lê o valor sincronizado dos pinos, inclusive quando configurados como saída.
uint32_t Rv32GpioRead(Rv32Gpio gpio);
// Configura as máscaras completas. Em level, rising indica alto e falling
// baixo. Desabilita a máscara global durante a configuração e a restaura ao
// final. Não limpa eventos pendentes; o chamador serializa configurações
// concorrentes.
void Rv32GpioIrqConfigure(Rv32Gpio gpio, uint32_t enabled, uint32_t rising,
                          uint32_t falling, uint32_t level);
// Escreve a máscara de habilitação de interrupção por pino.
void Rv32GpioIrqEnable(Rv32Gpio gpio, uint32_t mask);
// Retorna e limpa TODOS os eventos pendentes dessa instância em uma leitura.
// Não há leitura sem efeito colateral nem escrita W1C no RTL atual. Uma
// condição de nível persistente pode levantar o status novamente.
uint32_t Rv32GpioIrqReadClear(Rv32Gpio gpio);

#endif
