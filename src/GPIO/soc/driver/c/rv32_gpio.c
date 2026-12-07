/* SPDX-License-Identifier: Apache-2.0
 * Acessos voláteis de 32 bits aos registradores do GPIO.
 */
#include "rv32_gpio.h"

#include <rv32_gpio_platform.h>

/* Deslocamentos em bytes. O decodificador RTL recebe endereços de palavra. */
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

static volatile uint32_t* RegAt(Rv32Gpio gpio, uintptr_t offset) {
    return (volatile uint32_t*)(gpio.base + offset);
}

void Rv32GpioSetDirection(Rv32Gpio gpio, uint32_t outputs) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioDirection) = outputs;
    }
}

uint32_t Rv32GpioGetDirection(Rv32Gpio gpio) {
    return Rv32GpioValid(gpio) ? *RegAt(gpio, kRv32GpioDirection) : 0;
}

void Rv32GpioWrite(Rv32Gpio gpio, uint32_t value) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioOutput) = value;
    }
}

uint32_t Rv32GpioReadOutput(Rv32Gpio gpio) {
    return Rv32GpioValid(gpio) ? *RegAt(gpio, kRv32GpioOutput) : 0;
}

void Rv32GpioSet(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioSet) = mask;
    }
}

void Rv32GpioClear(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioClear) = mask;
    }
}

void Rv32GpioToggle(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioToggle) = mask;
    }
}

uint32_t Rv32GpioRead(Rv32Gpio gpio) { return *RegAt(gpio, kRv32GpioPins); }

void Rv32GpioIrqEnable(Rv32Gpio gpio, uint32_t mask) {
    if (Rv32GpioValid(gpio)) {
        *RegAt(gpio, kRv32GpioIrqEnable) = mask;
    }
}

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

uint32_t Rv32GpioIrqReadClear(Rv32Gpio gpio) {
    return *RegAt(gpio, kRv32GpioIrqStatus);
}

Rv32Gpio Rv32GpioNew(uintptr_t base, size_t pin_count) {
    Rv32Gpio gpio = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 40 &&
        pin_count > 0 && pin_count <= 32) {
        gpio.base = base;
        gpio.pin_count = pin_count;
    }

    return gpio;
}

Rv32Gpio Rv32GpioGroupNew(uintptr_t base, size_t group, size_t pin_count) {
    if (base == 0 || group > (UINTPTR_MAX - base) / kRv32GpioGroupBytes) {
        return Rv32GpioNew(0, 0);
    }

    return Rv32GpioNew(base + group * kRv32GpioGroupBytes, pin_count);
}

bool Rv32GpioValid(Rv32Gpio gpio) {
    return gpio.base != 0 && gpio.pin_count > 0 && gpio.pin_count <= 32;
}

static bool ValidPin(Rv32Gpio gpio, size_t pin) {
    return Rv32GpioValid(gpio) && pin < gpio.pin_count;
}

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

bool Rv32GpioPinToggle(Rv32Gpio gpio, size_t pin) {
    if (!ValidPin(gpio, pin)) {
        return false;
    }

    Rv32GpioToggle(gpio, UINT32_C(1) << pin);

    return true;
}

bool Rv32GpioPinRead(Rv32Gpio gpio, size_t pin, bool* high) {
    if (!ValidPin(gpio, pin) || high == nullptr) {
        return false;
    }

    *high = (Rv32GpioRead(gpio) & (UINT32_C(1) << pin)) != 0;

    return true;
}

bool Rv32GpioIrqContains(uint32_t snapshot, size_t pin) {
    return pin < 32 && (snapshot & (UINT32_C(1) << pin)) != 0;
}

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

size_t Rv32GpioGroupCount(void) { return RV32_GPIO_GROUP_COUNT; }

Rv32Gpio Rv32GpioPlatformGroupNew(size_t group) {
    static constexpr uintptr_t kBases[] = RV32_GPIO_GROUP_BASES;
    static constexpr size_t kWidths[] = RV32_GPIO_GROUP_WIDTHS;
    const size_t count = RV32_GPIO_GROUP_COUNT;

    if (group >= count) {
        return Rv32GpioNew(0, 0);
    }

    return Rv32GpioNew(kBases[group], kWidths[group]);
}
