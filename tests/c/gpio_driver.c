// SPDX-License-Identifier: Apache-2.0
// MMIO em RAM valida endereços, índices e máscaras. RAM não emula efeitos
// como SET/CLEAR/TOGGLE ou read-to-clear; esses efeitos são testados no RTL.
#include <assert.h>
#include <stdint.h>

#include "rv32_gpio.h"

// Confere a API de máscaras de registrador contra as palavras de RAM que
// fazem o papel dos registradores.
static void TestRegisterCompatibility(Rv32Gpio gpio, volatile uint32_t* words) {
    Rv32GpioSetDirection(gpio, 0xa5);
    assert(words[0] == 0xa5);
    assert(Rv32GpioGetDirection(gpio) == 0xa5);

    Rv32GpioWrite(gpio, 0x81234567);
    assert(words[1] == 0x81234567);
    assert(Rv32GpioReadOutput(gpio) == 0x81234567);

    Rv32GpioSet(gpio, 0x80);
    Rv32GpioClear(gpio, 0x40);
    Rv32GpioToggle(gpio, 0x20);
    assert(words[2] == 0x80);
    assert(words[3] == 0x40);
    assert(words[4] == 0x20);

    words[9] = 0x55;
    assert(Rv32GpioRead(gpio) == 0x55);

    Rv32GpioIrqConfigure(gpio, 5, 1, 4, 4);
    assert(words[5] == 5);
    assert(words[6] == 1);
    assert(words[7] == 4);
    assert(words[10] == 4);

    words[8] = 5;
    assert(Rv32GpioIrqReadClear(gpio) == 5);
    assert(words[8] == 5);
}

// Confere o acesso por pino: direção, escrita, inversão, leitura e rejeição
// de argumentos inválidos.
static void TestPinAccess(Rv32Gpio gpio, volatile uint32_t* words) {
    words[0] = 2;
    assert(Rv32GpioPinDirection(gpio, 0, kRv32GpioOutputPin));
    assert(words[0] == 3);
    assert(Rv32GpioPinDirection(gpio, 1, kRv32GpioInput));
    assert(words[0] == 1);

    for (size_t pin = 0; pin < 32; ++pin) {
        uint32_t bit = UINT32_C(1) << pin;
        bool high = false;

        assert(Rv32GpioPinWrite(gpio, pin, true));
        assert(words[2] == bit);
        assert(Rv32GpioPinWrite(gpio, pin, false));
        assert(words[3] == bit);
        assert(Rv32GpioPinToggle(gpio, pin));
        assert(words[4] == bit);

        words[9] = bit;
        assert(Rv32GpioPinRead(gpio, pin, &high));
        assert(high);
        assert(Rv32GpioIrqContains(bit, pin));
    }

    assert(!Rv32GpioPinWrite(gpio, 32, true));
    assert(!Rv32GpioPinToggle(gpio, SIZE_MAX));
    assert(!Rv32GpioPinRead(gpio, 0, nullptr));
    assert(!Rv32GpioPinDirection(gpio, 0, (Rv32GpioDirection)99));
    assert(!Rv32GpioIrqContains(UINT32_MAX, 32));
}

// Confere a configuração de interrupção por pino em todos os modos.
static void TestPinInterrupts(Rv32Gpio gpio, volatile uint32_t* words) {
    Rv32GpioIrqConfigure(gpio, 2, 2, 2, 2);

    assert(Rv32GpioPinIrqConfigure(gpio, 0, kRv32GpioIrqBothEdges));
    assert(words[5] == 3);
    assert(words[6] == 3);
    assert(words[7] == 3);
    assert(words[10] == 2);

    assert(Rv32GpioPinIrqConfigure(gpio, 0, kRv32GpioIrqHighLevel));
    assert(words[6] == 3);
    assert(words[7] == 2);
    assert(words[10] == 3);

    assert(Rv32GpioPinIrqConfigure(gpio, 0, kRv32GpioIrqLowLevel));
    assert(words[6] == 2);
    assert(words[7] == 3);

    assert(Rv32GpioPinIrqConfigure(gpio, 0, kRv32GpioIrqDisabled));
    assert(words[5] == 2);
    assert(words[6] == 2);
    assert(words[7] == 2);
    assert(words[10] == 2);

    assert(!Rv32GpioPinIrqConfigure(gpio, 0, (Rv32GpioIrqMode)99));
}

// Roda os testes do driver GPIO sobre RAM; qualquer falha aborta por assert.
int main(void) {
    volatile uint32_t words[11] = {0};
    Rv32Gpio gpio = Rv32GpioNew((uintptr_t)words, 32);
    Rv32Gpio narrow = Rv32GpioNew((uintptr_t)words, 4);
    Rv32Gpio invalid = Rv32GpioNew(0, 4);

    // Os valores de reserva da árvore de fontes nunca dereferenciam o endereço
    // zero.
    assert(!Rv32GpioValid(Rv32GpioPlatformNew(kRv32GpioDefaultInstance)));
    assert(!Rv32GpioValid(Rv32GpioPlatformNew(kRv32GpioSwitchesInstance)));
    assert(!Rv32GpioValid(Rv32GpioPlatformNew(kRv32GpioKeysInstance)));
    assert(!Rv32GpioValid(Rv32GpioPlatformNew((Rv32GpioInstance)99)));

    assert(Rv32GpioValid(gpio));
    assert(!Rv32GpioValid(invalid));
    assert(Rv32GpioGetDirection(invalid) == 0);
    assert(Rv32GpioReadOutput(invalid) == 0);
    assert(!Rv32GpioPinWrite(narrow, 4, true));
    assert(!Rv32GpioPinWrite(invalid, 0, true));
    assert(!Rv32GpioValid(Rv32GpioNew((uintptr_t)words + 1, 4)));
    assert(!Rv32GpioValid(Rv32GpioNew((uintptr_t)words, 0)));
    assert(!Rv32GpioValid(Rv32GpioNew((uintptr_t)words, 33)));
    assert(!Rv32GpioValid(Rv32GpioNew(UINTPTR_MAX - 3, 4)));

    {
        volatile uint32_t block[32] = {0};
        Rv32Gpio group1 = Rv32GpioGroupNew((uintptr_t)block, 1, 4);

        assert(Rv32GpioValid(group1));
        assert(Rv32GpioPinDirection(group1, 2, kRv32GpioOutputPin));
        assert(block[16] == 4);
        assert(block[0] == 0);
        assert(!Rv32GpioValid(Rv32GpioGroupNew(0, 1, 4)));
        assert(!Rv32GpioValid(Rv32GpioGroupNew(UINTPTR_MAX - 64, 2, 4)));
    }

    TestRegisterCompatibility(gpio, words);
    TestPinAccess(gpio, words);
    TestPinInterrupts(gpio, words);

    return 0;
}
