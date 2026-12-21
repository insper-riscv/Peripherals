// SPDX-License-Identifier: Apache-2.0
// Testes de MMIO sobre RAM. Os efeitos colaterais dos dispositivos exigem os
// testes de RTL separados.
#include <assert.h>

#include "rv32_clint.h"
#include "rv32_display.h"
#include "rv32_flash.h"
#include "rv32_plic.h"
#include "rv32_timer.h"
#include "rv32_uart.h"

// Confere o TIMER: controle, topo, razão cíclica, divisor, carga e overflow.
static void TestTimer(void) {
    volatile uint32_t words[8] = {0};
    Rv32Timer timer = Rv32TimerNew((uintptr_t)words);

    assert(Rv32TimerValid(timer));
    assert(!Rv32TimerValid(Rv32TimerNew(3)));
    assert(!Rv32TimerValid(Rv32TimerNew(UINTPTR_MAX - 3)));
    Rv32TimerOneShot(timer, true);
    Rv32TimerIrqEnable(timer, true);
    Rv32TimerPwmEnable(timer, true);
    Rv32TimerStart(timer);
    assert(words[0] == 15);
    Rv32TimerStop(timer);
    assert(words[0] == 14);

    Rv32TimerSetTop(timer, 100);
    Rv32TimerSetDuty(timer, 25);
    assert(Rv32TimerSetDivider(timer, 10));
    assert(words[3] == 100);
    assert(words[4] == 25);
    assert(words[7] == 9);
    assert(!Rv32TimerSetDivider(timer, 0));

    Rv32TimerLoad(timer, 7);
    assert(Rv32TimerCount(timer) == 7);
    Rv32TimerReset(timer);
    assert(words[2] == 0);
    words[5] = 1;
    words[6] = 1;
    assert(Rv32TimerOverflowReadClear(timer));
    assert(words[5] == 1);
    assert(Rv32TimerPwmRead(timer));
}

// Confere o CLINT: leitura coerente do tempo, prazo e interrupção de software.
static void TestClint(void) {
    static volatile uint32_t words[0xc000 / 4];
    Rv32Clint clint = Rv32ClintNew((uintptr_t)words);

    assert(Rv32ClintValid(clint));
    assert(!Rv32ClintValid(Rv32ClintNew(0)));
    words[0xbff8 / 4] = 0x12345678;
    words[0xbffc / 4] = 0xabcdef01;
    assert(Rv32ClintTime(clint) == UINT64_C(0xabcdef0112345678));

    Rv32ClintSetDeadline(clint, UINT64_C(0x12345678abcdef01));
    assert(words[0x4000 / 4] == 0xabcdef01);
    assert(words[0x4004 / 4] == 0x12345678);

    Rv32ClintSoftwareIrq(clint, true);
    assert(Rv32ClintSoftwareIrqPending(clint));
    Rv32ClintSoftwareIrq(clint, false);
    assert(!Rv32ClintSoftwareIrqPending(clint));
}

// Confere o PLIC: limites de fonte e prioridade, habilitação, pendência,
// claim e complete.
static void TestPlic(void) {
    static volatile uint32_t words[0x200008 / 4];
    Rv32Plic plic = Rv32PlicNew((uintptr_t)words, 1023, 32);
    Rv32Plic narrow = Rv32PlicNew((uintptr_t)words, 6, 3);

    assert(Rv32PlicValid(plic));
    assert(!Rv32PlicValid(Rv32PlicNew((uintptr_t)words, 1024, 3)));
    assert(!Rv32PlicValid(Rv32PlicNew((uintptr_t)words, 6, 0)));
    assert(!Rv32PlicValid(Rv32PlicNew((uintptr_t)words, 6, 33)));
    assert(!Rv32PlicSetPriority(narrow, 0, 1));
    assert(!Rv32PlicSetPriority(narrow, 7, 1));
    assert(!Rv32PlicSetPriority(narrow, 1, 8));
    assert(!Rv32PlicSetThreshold(narrow, 8));
    assert(Rv32PlicSetPriority(plic, 1023, UINT32_MAX));
    assert(words[1023] == UINT32_MAX);
    assert(Rv32PlicSetThreshold(plic, 7));
    assert(words[0x200000 / 4] == 7);

    assert(Rv32PlicEnable(plic, 31, true));
    assert(Rv32PlicEnable(plic, 32, true));
    assert(Rv32PlicEnable(plic, 1023, true));
    assert(words[0x2000 / 4] == 0x80000000);
    assert(words[0x2000 / 4 + 1] == 1);
    assert(words[0x2000 / 4 + 31] == 0x80000000);
    assert(Rv32PlicEnable(plic, 32, false));
    assert(words[0x2000 / 4 + 1] == 0);

    words[0x1000 / 4 + 31] = 0x80000000;
    assert(Rv32PlicPending(plic, 1023));
    words[0x200004 / 4] = 6;
    assert(Rv32PlicClaim(plic) == 6);
    assert(Rv32PlicComplete(plic, 6));
    assert(words[0x200004 / 4] == 6);
    assert(!Rv32PlicComplete(plic, 0));
}

// Confere a UART nos backends serial e JTAG: escrita, leitura, ociosidade,
// erros e interrupções.
static void TestUart(void) {
    volatile uint32_t words[4] = {0};
    Rv32Uart serial = Rv32UartNew((uintptr_t)words, kRv32UartSerial, 16);
    Rv32Uart jtag = Rv32UartNew((uintptr_t)words, kRv32UartJtag, 8);
    uint8_t byte = 0;
    const uint8_t message[] = {'A', 'B', 'C'};

    assert(Rv32UartValid(serial));
    assert(!Rv32UartValid(Rv32UartNew(0, kRv32UartJtag, 64)));
    assert(!Rv32UartValid(Rv32UartNew((uintptr_t)words, kRv32UartJtag, 0)));
    assert(
        !Rv32UartValid(Rv32UartNew((uintptr_t)words, (Rv32UartBackend)9, 8)));
    assert(!Rv32UartTryWrite(serial, 'A'));
    assert(words[0] == 0);
    assert(!Rv32UartTryRead(serial, &byte));

    words[2] = 3;
    words[1] = 'Z';
    assert(Rv32UartTryWrite(serial, 'A'));
    assert(words[0] == 'A');
    assert(Rv32UartTryRead(serial, &byte));
    assert(byte == 'Z');
    assert(!Rv32UartTryRead(serial, nullptr));
    assert(Rv32UartWrite(serial, message, 3, 2) == 2);
    assert(words[0] == 'B');

    words[2] = 0;
    assert(Rv32UartWrite(serial, message, 3, 5) == 0);
    assert(Rv32UartWrite(serial, message, 3, 0) == 0);
    words[2] = 0x40;
    assert(Rv32UartTxIdle(serial));
    Rv32UartClearErrors(serial);
    // Os quatro erros retidos (bits 2, 3, 7 e 24) são limpos por W1C.
    assert(words[2] == 0x0100008c);

    // Configurar interrupções preserva paridade, parada, fluxo e limiar.
    words[3] = 0x0a78;
    Rv32UartIrqConfigure(serial, true, false, true);
    assert(words[3] == 0x0a7d);

    // Linha e fluxo mudam só os próprios campos.
    words[3] = 0x0107;
    Rv32UartLineConfigure(serial, kRv32UartParityOdd, true, true);
    assert(words[3] == 0x017f);
    Rv32UartLineConfigure(serial, kRv32UartParityEven, false, false);
    assert(words[3] == 0x010f);
    Rv32UartLineConfigure(serial, kRv32UartParityNone, false, false);
    assert(words[3] == 0x0107);
    Rv32UartFlowConfigure(serial, true, 12);
    assert(words[3] == 0x0c87);
    Rv32UartFlowConfigure(serial, false, 0);
    assert(words[3] == 0x0007);

    words[2] = 1;
    assert(Rv32UartTryWrite(jtag, 'J'));
    words[1] = 0x15a;
    assert(Rv32UartTryRead(jtag, &byte));
    assert(byte == 'Z');
    words[1] = 0x5a;
    assert(!Rv32UartTryRead(jtag, &byte));
    words[2] = 8;
    assert(Rv32UartTxIdle(jtag));
    words[2] = 7;
    assert(!Rv32UartTxIdle(jtag));
    Rv32UartIrqConfigure(jtag, true, false, true);
    assert(words[3] == 5);
}

// Confere o display de sete segmentos: grupos, dígitos e largura estreita.
static void TestDisplay(void) {
    volatile uint32_t word = 0;
    Rv32Display display = Rv32DisplayNew((uintptr_t)&word, 8);
    Rv32Display narrow = Rv32DisplayNew((uintptr_t)&word, 3);
    uint8_t digit = 0;

    assert(!Rv32DisplayValid(Rv32DisplayNew((uintptr_t)&word, 9)));
    assert(!Rv32DisplayValid(Rv32DisplayNew((uintptr_t)&word, 0)));
    {
        volatile uint32_t block[32] = {0};
        Rv32Display group1 = Rv32DisplayGroupNew((uintptr_t)block, 1, 4);

        assert(Rv32DisplayValid(group1));
        Rv32DisplayWrite(group1, 0xabcd);
        assert(block[16] == 0xabcd);
        assert(block[0] == 0);
        assert(!Rv32DisplayValid(Rv32DisplayGroupNew(0, 1, 4)));
        assert(!Rv32DisplayValid(Rv32DisplayGroupNew(UINTPTR_MAX - 64, 2, 4)));
    }
    Rv32DisplayWrite(display, 0x12345678);
    assert(Rv32DisplayWriteDigit(display, 7, 15));
    assert(word == 0xf2345678);
    assert(Rv32DisplayReadDigit(display, 0, &digit));
    assert(digit == 8);
    assert(!Rv32DisplayWriteDigit(display, 8, 1));
    assert(!Rv32DisplayWriteDigit(display, 0, 16));
    assert(!Rv32DisplayReadDigit(display, 0, nullptr));
    Rv32DisplayWrite(narrow, UINT32_MAX);
    assert(word == 0xfff);
}

// Confere o controlador de FLASH: buffer, submissão, status e interrupções.
static void TestFlash(void) {
    volatile uint32_t words[7] = {0};
    Rv32Flash flash = Rv32FlashNew((uintptr_t)words, 256);

    assert(Rv32FlashValid(flash));
    assert(!Rv32FlashValid(Rv32FlashNew((uintptr_t)words, 4)));
    assert(!Rv32FlashValid(Rv32FlashNew((uintptr_t)words, 12)));
    assert(Rv32FlashBufferWord(flash, 63, UINT32_MAX));
    assert(words[3] == 63);
    assert(words[4] == UINT32_MAX);
    assert(!Rv32FlashBufferWord(flash, 64, 0));
    assert(!Rv32FlashBufferWord(flash, SIZE_MAX, 0));

    words[2] = 1;
    assert(Rv32FlashBusy(flash));
    assert(!Rv32FlashBufferWord(flash, 0, 0));
    assert(!Rv32FlashSubmit(flash, kRv32FlashEraseSector, 0));
    words[2] = 0;
    assert(!Rv32FlashSubmit(flash, (Rv32FlashCommand)1, 0));
    assert(Rv32FlashSubmit(flash, kRv32FlashProgramPage, 0x1234));
    assert(words[0] == 3);
    assert(words[1] == 0x1234);

    words[2] = 4;
    assert(Rv32FlashRefused(flash));
    Rv32FlashIrqConfigure(flash, true, true);
    assert(words[5] == 3);
    words[6] = 3;
    assert(Rv32FlashIrqPending(flash) == 3);
    assert(words[6] == 3);
    Rv32FlashIrqAcknowledge(flash, true, false);
    assert(words[6] == 1);
}

// Roda os testes dos periféricos sobre RAM; qualquer falha aborta por assert.
int main(void) {
    TestTimer();
    TestClint();
    TestPlic();
    TestUart();
    TestDisplay();
    TestFlash();

    return 0;
}
