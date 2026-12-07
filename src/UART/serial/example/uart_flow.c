// SPDX-License-Identifier: Apache-2.0
// Exemplo da UART serial com paridade e controle de fluxo por hardware.
//
// Configura 8E1 (paridade par, um bit de parada), liga o controle de fluxo
// com o limiar de RTS em 8 bytes, envia uma linha e ecoa o que recebe,
// contando os erros de linha. Serve a uma UART instanciada com
// has_flow_control = true; sem o generic, kUartControlFlowEnable e o
// limiar não existem (escritas ignoradas, leituras em zero) e o resto do
// programa funciona igual.
//
// O endereço base vem da plataforma e é passado na compilação:
//   riscv32-unknown-elf-gcc -std=gnu23 -O2 -DUART_BASE=0x... uart_flow.c
//
// Os registradores são de 32 bits, em endereços de palavra: TX_DATA 0,
// RX_DATA 1, STATUS 2 e CONTROL 3.

#include <stddef.h>
#include <stdint.h>

// UART_BASE é o endereço base da UART, passado na compilação (-DUART_BASE=...).
// Sem ele o exemplo não compila.
#ifndef UART_BASE
#error "UART_BASE: endereço base da UART na plataforma (-DUART_BASE=0x...)"
#endif

// Palavras de registrador.
enum : uint32_t {
    kUartTxData = 0,
    kUartRxData = 1,
    kUartStatus = 2,
    kUartControl = 3,
};

// Bits de STATUS.
enum : uint32_t {
    kUartStatusRxValid = 1U << 0,
    kUartStatusTxReady = 1U << 1,
    kUartStatusRxOverrun = 1U << 2,
    kUartStatusTxDropped = 1U << 3,
    kUartStatusTxIdle = 1U << 6,
    kUartStatusFrameError = 1U << 7,
    kUartStatusParityError = 1U << 24,
    kUartStatusCtsActive = 1U << 25,
    kUartStatusRtsActive = 1U << 26,
};

// Bits de CONTROL.
enum : uint32_t {
    kUartControlParityEnable = 1U << 3,
    kUartControlParityOdd = 1U << 4,
    kUartControlStopBits2 = 1U << 5,
    kUartControlFlowEnable = 1U << 7,
    kUartControlRtsThresholdShift = 8,
};

// Bits de erro de linha que o software limpa escrevendo um em STATUS.
static constexpr uint32_t kUartLineErrors =
    kUartStatusFrameError | kUartStatusParityError;

// Limiar de RTS: RTS fica inativo com este número de bytes na fila de RX.
static constexpr uint32_t kRtsThresholdBytes = 8;

// Ponteiro fixo para os registradores da UART no endereço da plataforma.
static volatile uint32_t* const kUart = (volatile uint32_t*)UART_BASE;

// Contagem de erros de quadro vistos desde o início.
static uint32_t frame_errors;
// Contagem de erros de paridade vistos desde o início.
static uint32_t parity_errors;

// Configura 8E1 com controle de fluxo e limpa as flags de erro.
static void UartInit(void) {
    kUart[kUartControl] = kUartControlParityEnable | kUartControlFlowEnable |
                          (kRtsThresholdBytes << kUartControlRtsThresholdShift);
    kUart[kUartStatus] = kUartLineErrors;
}

// Enfileira um byte; com CTS inativo ele espera na fila de TX.
static void UartPut(uint8_t byte) {
    while ((kUart[kUartStatus] & kUartStatusTxReady) == 0) {
    }
    kUart[kUartTxData] = byte;
}

// Envia uma cadeia e espera o último bit sair pelo pino.
static void UartWrite(const char* text) {
    for (const char* p = text; *p != '\0'; ++p) {
        UartPut((uint8_t)*p);
    }
    while ((kUart[kUartStatus] & kUartStatusTxIdle) == 0) {
    }
}

// Lê um byte da fila de RX; devolve falso se ela está vazia.
static bool UartGet(uint8_t* byte) {
    uint32_t status = kUart[kUartStatus];

    if ((status & kUartStatusRxValid) == 0) {
        return false;
    }
    *byte = (uint8_t)kUart[kUartRxData];

    // As flags são persistentes: conta e limpa.
    if ((status & kUartStatusFrameError) != 0) {
        ++frame_errors;
    }
    if ((status & kUartStatusParityError) != 0) {
        ++parity_errors;
    }
    kUart[kUartStatus] = status & kUartLineErrors;
    return true;
}

// Configura a UART e ecoa para sempre os bytes recebidos.
int main(void) {
    uint8_t byte;

    UartInit();
    UartWrite("uart 8E1 com RTS e CTS\r\n");

    for (;;) {
        if (UartGet(&byte)) {
            UartPut(byte);
        }
    }
}
