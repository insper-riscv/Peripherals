// SPDX-License-Identifier: Apache-2.0
#include "rv32_uart.h"

#include <rv32_uart_platform.h>

// Devolve o ponteiro volátil do registrador no deslocamento dado em bytes.
static volatile uint32_t* UartReg(Rv32Uart uart, uintptr_t offset) {
    return (volatile uint32_t*)(uart.base + offset);
}

// Valida base, backend e capacidade; argumento inválido dá alça zerada.
Rv32Uart Rv32UartNew(uintptr_t base, Rv32UartBackend backend,
                     size_t tx_capacity) {
    Rv32Uart uart = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 12 &&
        (backend == kRv32UartSerial || backend == kRv32UartJtag) &&
        tx_capacity > 0 && tx_capacity <= 255) {
        uart.base = base;
        uart.backend = backend;
        uart.tx_capacity = tx_capacity;
    }

    return uart;
}

// Uma alça é válida quando a base não é nula.
bool Rv32UartValid(Rv32Uart uart) { return uart.base != 0; }

// Lê o registrador de status, ou zero se a alça for inválida.
uint32_t Rv32UartStatusRead(Rv32Uart uart) {
    return Rv32UartValid(uart) ? *UartReg(uart, 0x08) : 0;
}

// Escreve se houver espaço: no JTAG o byte baixo do status conta as vagas e
// na serial o bit 1 indica TX pronto.
bool Rv32UartTryWrite(Rv32Uart uart, uint8_t byte) {
    if (!Rv32UartValid(uart)) {
        return false;
    }

    uint32_t status = Rv32UartStatusRead(uart);
    bool ready = uart.backend == kRv32UartJtag ? (status & 0xff) != 0
                                               : (status & 2) != 0;

    if (!ready) {
        return false;
    }

    *UartReg(uart, 0x00) = byte;

    return true;
}

// Lê um byte: na serial o bit 0 do status indica dado e no JTAG o bit 8 do
// valor lido indica validade.
bool Rv32UartTryRead(Rv32Uart uart, uint8_t* byte) {
    if (!Rv32UartValid(uart) || byte == nullptr) {
        return false;
    }

    if (uart.backend == kRv32UartSerial &&
        (Rv32UartStatusRead(uart) & 1) == 0) {
        return false;
    }

    uint32_t value = *UartReg(uart, 0x04);

    if (uart.backend == kRv32UartJtag && (value & 0x100) == 0) {
        return false;
    }

    *byte = (uint8_t)value;

    return true;
}

// Repete TryWrite até esgotar o orçamento de sondagens ou enviar tudo.
size_t Rv32UartWrite(Rv32Uart uart, const uint8_t* data, size_t length,
                     size_t poll_budget) {
    if (!Rv32UartValid(uart) || data == nullptr) {
        return 0;
    }

    size_t sent = 0;

    for (size_t poll = 0; poll < poll_budget && sent < length; ++poll) {
        if (Rv32UartTryWrite(uart, data[sent])) {
            ++sent;
        }
    }

    return sent;
}

// No JTAG a fila livre iguala a capacidade; na serial o bit 6 indica ocioso.
bool Rv32UartTxIdle(Rv32Uart uart) {
    if (!Rv32UartValid(uart)) {
        return false;
    }

    uint32_t status = Rv32UartStatusRead(uart);

    return uart.backend == kRv32UartJtag ? (status & 0xff) == uart.tx_capacity
                                         : (status & 0x40) != 0;
}

// Escreve a máscara de interrupções: recepção, TX vazio e erro.
void Rv32UartIrqConfigure(Rv32Uart uart, bool receive, bool transmit_empty,
                          bool errors) {
    if (Rv32UartValid(uart)) {
        *UartReg(uart, 0x0c) = (receive ? 1u : 0u) |
                               (transmit_empty ? 2u : 0u) | (errors ? 4u : 0u);
    }
}

// Na serial escreve 1 nos bits de erro (W1C); no JTAG basta ler o status.
void Rv32UartClearErrors(Rv32Uart uart) {
    if (!Rv32UartValid(uart)) {
        return;
    }

    if (uart.backend == kRv32UartSerial) {
        *UartReg(uart, 0x08) = 0x0c;
    } else {
        (void)Rv32UartStatusRead(uart);
    }
}

// Escolhe base, backend e capacidade da instância pelo mapa da plataforma.
Rv32Uart Rv32UartPlatformNew(Rv32UartInstance instance) {
    switch (instance) {
        case kRv32UartDefaultInstance:
            return Rv32UartNew(RV32_UART_DEFAULT_BASE,
                               RV32_UART_DEFAULT_BACKEND,
                               RV32_UART_DEFAULT_TX_CAPACITY);
        case kRv32UartSerialInstance:
            return Rv32UartNew(RV32_UART_SERIAL_BASE, RV32_UART_SERIAL_BACKEND,
                               RV32_UART_SERIAL_TX_CAPACITY);
        case kRv32UartJtagInstance:
            return Rv32UartNew(RV32_UART_JTAG_BASE, RV32_UART_JTAG_BACKEND,
                               RV32_UART_JTAG_TX_CAPACITY);
        default:
            return Rv32UartNew(0, kRv32UartSerial, 0);
    }
}
