// SPDX-License-Identifier: Apache-2.0
// Acessos voláteis de 32 bits aos registradores do GPIO.
#include "rv32_gpio.h"

#include <rv32_gpio_platform.h>

// Deslocamentos em bytes. O decodificador RTL recebe endereços de palavra.
enum : uint32_t {
    kRv32GpioDirection = 0x00,
    kRv32GpioOutput = 0x04,
    kRv32GpioSet = 0x08,
    kRv32GpioClear = 0x0c,
    kRv32GpioToggle = 0x10,
    kRv32GpioIrqEnable = 0x14,
    kRv32GpioIrqRising = 0x18,
    kRv32GpioIrqFalling = 0x1c,
    kRv32GpioIrqStatus = 0x20,
    kRv32GpioPins = 0x24,
    kRv32GpioIrqLevel = 0x28
};

// Devolve o ponteiro volátil do registrador no deslocamento dado em bytes.
static volatile uint32_t* RegAt(Rv32Gpio gpio, uintptr_t offset) {
    return (volatile uint32_t*)(gpio.base + offset);
}

// Escreve a máscara de direção (1 é saída) se a alça for válida.
void Rv32GpioSetDirection(Rv32Gpio gpio, uint32_t outputs) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioDirection) = outputs;
    }
}

// Lê a máscara de direção, ou zero se a alça for inválida.
uint32_t Rv32GpioGetDirection(Rv32Gpio gpio) {
    return Rv32GpioValid(gpio) ? *RegAt(gpio, kRv32GpioDirection) : 0;
}

// Escreve a palavra de saída se a alça for válida.
void Rv32GpioWrite(Rv32Gpio gpio, uint32_t value) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioOutput) = value;
    }
}

// Lê a palavra de saída, ou zero se a alça for inválida.
uint32_t Rv32GpioReadOutput(Rv32Gpio gpio) {
    return Rv32GpioValid(gpio) ? *RegAt(gpio, kRv32GpioOutput) : 0;
}

// Escreve a máscara no registrador de set.
void Rv32GpioSet(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioSet) = mask;
    }
}

// Escreve a máscara no registrador de clear.
void Rv32GpioClear(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioClear) = mask;
    }
}

// Escreve a máscara no registrador de toggle.
void Rv32GpioToggle(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioToggle) = mask;
    }
}

// Lê os pinos sincronizados, sem checar a alça.
uint32_t Rv32GpioRead(Rv32Gpio gpio) { return *RegAt(gpio, kRv32GpioPins); }

// Escreve a máscara de habilitação de interrupção.
void Rv32GpioIrqEnable(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioIrqEnable) = mask;
    }
}

// Zera a habilitação, grava borda de subida, de descida e nível, e
// restaura a habilitação pedida.
void Rv32GpioIrqConfigure(Rv32Gpio gpio, uint32_t enabled, uint32_t rising,
                          uint32_t falling, uint32_t level) {
    if (!Rv32GpioValid(gpio)) {
        return;
    }

    Rv32GpioIrqEnable(gpio, 0);
    *RegAt(gpio, kRv32GpioIrqRising) = rising;
    *RegAt(gpio, kRv32GpioIrqFalling) = falling;
    *RegAt(gpio, kRv32GpioIrqLevel) = level;
    Rv32GpioIrqEnable(gpio, enabled);
}

// Lê o status e escreve de volta os bits lidos (W1C): só os eventos vistos
// são limpos, e um evento que chega depois da leitura continua pendente.
uint32_t Rv32GpioIrqReadClear(Rv32Gpio gpio) {
    volatile uint32_t* status = RegAt(gpio, kRv32GpioIrqStatus);
    const uint32_t pending = *status;

    if (pending != 0) {
        *status = pending;
    }

    return pending;
}

// Valida base, alinhamento e largura; argumento inválido dá alça zerada.
Rv32Gpio Rv32GpioNew(uintptr_t base, size_t pin_count) {
    Rv32Gpio gpio = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 40 &&
        pin_count > 0 && pin_count <= 32) {
        gpio.base = base;
        gpio.pin_count = pin_count;
    }

    return gpio;
}

// Calcula a base do grupo sem estouro e delega ao construtor básico.
Rv32Gpio Rv32GpioGroupNew(uintptr_t base, size_t group, size_t pin_count) {
    if (base == 0 || group > (UINTPTR_MAX - base) / kRv32GpioGroupBytes) {
        return Rv32GpioNew(0, 0);
    }

    return Rv32GpioNew(base + group * kRv32GpioGroupBytes, pin_count);
}

// Uma alça é válida com base não nula e de 1 a 32 pinos.
bool Rv32GpioValid(Rv32Gpio gpio) {
    return gpio.base != 0 && gpio.pin_count > 0 && gpio.pin_count <= 32;
}

// Confere a alça e se o pino está dentro da largura do grupo.
static bool ValidPin(Rv32Gpio gpio, size_t pin) {
    return Rv32GpioValid(gpio) && pin < gpio.pin_count;
}

// Muda um único bit da máscara de direção.
bool Rv32GpioPinDirection(Rv32Gpio gpio, size_t pin,
                          Rv32GpioDirection direction) {
    if (!ValidPin(gpio, pin) ||
        (direction != kRv32GpioInput && direction != kRv32GpioOutputPin)) {
        return false;
    }

    uint32_t mask = UINT32_C(1) << pin;
    uint32_t value = Rv32GpioGetDirection(gpio);

    value = direction == kRv32GpioOutputPin ? value | mask : value & ~mask;
    Rv32GpioSetDirection(gpio, value);

    return true;
}

// Usa set ou clear conforme o nível pedido.
bool Rv32GpioPinWrite(Rv32Gpio gpio, size_t pin, bool high) {
    if (!ValidPin(gpio, pin)) {
        return false;
    }

    uint32_t mask = UINT32_C(1) << pin;

    if (high) {
        Rv32GpioSet(gpio, mask);
    } else {
        Rv32GpioClear(gpio, mask);
    }

    return true;
}

// Inverte o bit do pino pelo registrador de toggle.
bool Rv32GpioPinToggle(Rv32Gpio gpio, size_t pin) {
    if (!ValidPin(gpio, pin)) {
        return false;
    }

    Rv32GpioToggle(gpio, UINT32_C(1) << pin);

    return true;
}

// Lê o nível do pino a partir dos pinos sincronizados.
bool Rv32GpioPinRead(Rv32Gpio gpio, size_t pin, bool* high) {
    if (!ValidPin(gpio, pin) || high == nullptr) {
        return false;
    }

    *high = (Rv32GpioRead(gpio) & (UINT32_C(1) << pin)) != 0;

    return true;
}

// Testa o bit do pino no retrato de eventos; pinos acima de 31 não constam.
bool Rv32GpioIrqContains(uint32_t snapshot, size_t pin) {
    return pin < 32 && (snapshot & (UINT32_C(1) << pin)) != 0;
}

// Recalcula os bits do pino nas quatro máscaras conforme o modo e as grava
// com a habilitação global desligada durante a escrita.
bool Rv32GpioPinIrqConfigure(Rv32Gpio gpio, size_t pin, Rv32GpioIrqMode mode) {
    if (!ValidPin(gpio, pin) || mode < kRv32GpioIrqDisabled ||
        mode > kRv32GpioIrqLowLevel) {
        return false;
    }

    uint32_t bit = UINT32_C(1) << pin;
    uint32_t enabled = *RegAt(gpio, kRv32GpioIrqEnable) & ~bit;
    uint32_t rising = *RegAt(gpio, kRv32GpioIrqRising) & ~bit;
    uint32_t falling = *RegAt(gpio, kRv32GpioIrqFalling) & ~bit;
    uint32_t level = *RegAt(gpio, kRv32GpioIrqLevel) & ~bit;

    if (mode != kRv32GpioIrqDisabled) {
        enabled |= bit;
    }

    if (mode == kRv32GpioIrqRisingEdge || mode == kRv32GpioIrqBothEdges ||
        mode == kRv32GpioIrqHighLevel) {
        rising |= bit;
    }

    if (mode == kRv32GpioIrqFallingEdge || mode == kRv32GpioIrqBothEdges ||
        mode == kRv32GpioIrqLowLevel) {
        falling |= bit;
    }

    if (mode == kRv32GpioIrqHighLevel || mode == kRv32GpioIrqLowLevel) {
        level |= bit;
    }

    Rv32GpioIrqEnable(gpio, enabled & ~bit);
    *RegAt(gpio, kRv32GpioIrqRising) = rising;
    *RegAt(gpio, kRv32GpioIrqFalling) = falling;
    *RegAt(gpio, kRv32GpioIrqLevel) = level;
    Rv32GpioIrqEnable(gpio, enabled);

    return true;
}

// Escolhe base e largura da instância pelo mapa da plataforma.
Rv32Gpio Rv32GpioPlatformNew(Rv32GpioInstance instance) {
    switch (instance) {
        case kRv32GpioDefaultInstance:
            return Rv32GpioNew(RV32_GPIO_DEFAULT_BASE,
                               RV32_GPIO_DEFAULT_PIN_COUNT);
        case kRv32GpioSwitchesInstance:
            return Rv32GpioNew(RV32_GPIO_SWITCHES_BASE,
                               RV32_GPIO_SWITCHES_PIN_COUNT);
        case kRv32GpioKeysInstance:
            return Rv32GpioNew(RV32_GPIO_KEYS_BASE, RV32_GPIO_KEYS_PIN_COUNT);
        default:
            return Rv32GpioNew(0, 0);
    }
}

// Devolve o número de grupos lógicos da plataforma.
size_t Rv32GpioGroupCount(void) { return RV32_GPIO_GROUP_COUNT; }

// Cria a alça do grupo lógico pelas tabelas da plataforma.
Rv32Gpio Rv32GpioPlatformGroupNew(size_t group) {
    // Bases e larguras dos grupos lógicos, geradas da plataforma.
    static constexpr uintptr_t kBases[] = RV32_GPIO_GROUP_BASES;
    static constexpr size_t kWidths[] = RV32_GPIO_GROUP_WIDTHS;
    const size_t count = RV32_GPIO_GROUP_COUNT;

    if (group >= count) {
        return Rv32GpioNew(0, 0);
    }

    return Rv32GpioNew(kBases[group], kWidths[group]);
}
