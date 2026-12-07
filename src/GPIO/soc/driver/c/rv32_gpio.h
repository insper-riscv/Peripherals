/* SPDX-License-Identifier: Apache-2.0
 * Driver C23 do GPIO. Os endereços de instância vêm do mapa da plataforma.
 * Máscaras são valores lógicos; a polaridade física é aplicada pelo hardware.
 */
#ifndef RV32_GPIO_H
#define RV32_GPIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
    size_t pin_count;
} Rv32Gpio;

/* Handles do not allocate memory or configure hardware.
 * Invalid/alignment/width arguments produce an invalid handle.
 * Use the actual number of implemented GPIO bits (not the MMIO window size).
 */
/* Low-level compatibility constructor. Application code uses platform_new. */
Rv32Gpio Rv32GpioNew(uintptr_t base, size_t pin_count);

/* Bytes of the register file of one group of the adaptive GPIO block. */
#define RV32_GPIO_GROUP_BYTES 64U

/* Handle for group `group` of a block whose first group starts at `base`.
 * The pin indices of the handle are the positions in the member list of the
 * group, and pin_count is the size of the group.
 */
Rv32Gpio Rv32GpioGroupNew(uintptr_t base, size_t group, size_t pin_count);

typedef enum {
    kRv32GpioDefaultInstance,
    kRv32GpioSwitchesInstance,
    kRv32GpioKeysInstance
} Rv32GpioInstance;

/* Address and width are generated from the selected platform. An absent
 * instance returns an invalid handle without touching hardware.
 */
Rv32Gpio Rv32GpioPlatformNew(Rv32GpioInstance instance);

/* Logical groups are flattened in platform declaration order. */
Rv32Gpio Rv32GpioPlatformGroupNew(size_t group);
size_t Rv32GpioGroupCount(void);
bool Rv32GpioValid(Rv32Gpio gpio);

typedef enum { kRv32GpioInput, kRv32GpioOutputPin } Rv32GpioDirection;

typedef enum {
    kRv32GpioIrqDisabled,
    kRv32GpioIrqRisingEdge,
    kRv32GpioIrqFallingEdge,
    kRv32GpioIrqBothEdges,
    kRv32GpioIrqHighLevel,
    kRv32GpioIrqLowLevel
} Rv32GpioIrqMode;

/* Pin indices are zero-based. Invalid arguments return false without MMIO.
 * Direction and IRQ configuration use read/modify/write: serialize callers.
 * Pin set/clear/toggle use the atomic hardware registers.
 */
bool Rv32GpioPinDirection(Rv32Gpio gpio, size_t pin,
                          Rv32GpioDirection direction);
bool Rv32GpioPinWrite(Rv32Gpio gpio, size_t pin, bool high);
bool Rv32GpioPinToggle(Rv32Gpio gpio, size_t pin);
bool Rv32GpioPinRead(Rv32Gpio gpio, size_t pin, bool* high);
bool Rv32GpioPinIrqConfigure(Rv32Gpio gpio, size_t pin, Rv32GpioIrqMode mode);
bool Rv32GpioIrqContains(uint32_t snapshot, size_t pin);

/* Compatibility API for operations on whole register masks. */
/* Substitui a direção de todos os pinos, com 1 para saída e 0 para entrada. */
void Rv32GpioSetDirection(Rv32Gpio gpio, uint32_t outputs);
uint32_t Rv32GpioGetDirection(Rv32Gpio gpio);
/* Substitui a palavra de saída; a direção não é alterada. */
void Rv32GpioWrite(Rv32Gpio gpio, uint32_t value);
uint32_t Rv32GpioReadOutput(Rv32Gpio gpio);
/* Operações de máscara em uma única escrita, sem leitura/modificação/escrita.
 */
void Rv32GpioSet(Rv32Gpio gpio, uint32_t mask);
void Rv32GpioClear(Rv32Gpio gpio, uint32_t mask);
void Rv32GpioToggle(Rv32Gpio gpio, uint32_t mask);
/* Lê o valor sincronizado dos pinos, inclusive quando configurados como saída.
 */
uint32_t Rv32GpioRead(Rv32Gpio gpio);
/* Configura as máscaras completas. Em level, rising indica alto e falling
 * baixo. Desabilita a máscara global durante a configuração e a restaura ao
 * final. Não limpa eventos pendentes; o chamador serializa configurações
 * concorrentes.
 */
void Rv32GpioIrqConfigure(Rv32Gpio gpio, uint32_t enabled, uint32_t rising,
                          uint32_t falling, uint32_t level);
void Rv32GpioIrqEnable(Rv32Gpio gpio, uint32_t mask);
/* Retorna e limpa TODOS os eventos pendentes dessa instância em uma leitura.
 * Não há leitura sem efeito colateral nem escrita W1C no RTL atual.
 * Uma condição de nível persistente pode levantar o status novamente.
 */
uint32_t Rv32GpioIrqReadClear(Rv32Gpio gpio);

#endif
