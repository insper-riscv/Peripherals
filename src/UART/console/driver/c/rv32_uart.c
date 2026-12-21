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

// Campos do CONTROL (0x0c) e dos erros retidos do STATUS (0x08) da serial.
enum {
    kControlOffset = 0x0c,
    kStatusOffset = 0x08,
    kControlRxIrq = 1u << 0,
    kControlTxIrq = 1u << 1,
    kControlErrorIrq = 1u << 2,
    kControlIrqMask = kControlRxIrq | kControlTxIrq | kControlErrorIrq,
    kControlParityEnable = 1u << 3,
    kControlParityOdd = 1u << 4,
    kControlStopBits2 = 1u << 5,
    kControlLineIrq = 1u << 6,
    kControlLineMask = kControlParityEnable | kControlParityOdd |
                       kControlStopBits2 | kControlLineIrq,
    kControlFlowEnable = 1u << 7,
    kControlThresholdShift = 8,
    kControlFlowMask = kControlFlowEnable | (0xffu << kControlThresholdShift),
    kStatusRxOverrun = 1u << 2,
    kStatusTxDropped = 1u << 3,
    kStatusFrameError = 1u << 7,
    kStatusParityError = 1u << 24,
    kStatusErrorMask = kStatusRxOverrun | kStatusTxDropped | kStatusFrameError |
                       kStatusParityError
};

// Troca só os bits de `mask` do CONTROL por `value`, preservando o resto.
// No JTAG o CONTROL só guarda as interrupções, então se escreve a palavra.
static void UartControlUpdate(Rv32Uart uart, uint32_t mask, uint32_t value) {
    if (!Rv32UartValid(uart)) {
        return;
    }

    volatile uint32_t* control = UartReg(uart, kControlOffset);

    *control = uart.backend == kRv32UartSerial ? (*control & ~mask) | value
                                               : value;
}

// Escreve a máscara de interrupções: recepção, TX vazio e erro.
void Rv32UartIrqConfigure(Rv32Uart uart, bool receive, bool transmit_empty,
                          bool errors) {
    UartControlUpdate(uart, kControlIrqMask,
                      (receive ? kControlRxIrq : 0u) |
                          (transmit_empty ? kControlTxIrq : 0u) |
                          (errors ? kControlErrorIrq : 0u));
}

// Configura paridade, bits de parada e interrupção de erro de linha; só na
// serial, sem efeito no JTAG.
void Rv32UartLineConfigure(Rv32Uart uart, Rv32UartParity parity,
                           bool two_stop_bits, bool line_errors) {
    if (uart.backend != kRv32UartSerial) {
        return;
    }

    UartControlUpdate(
        uart, kControlLineMask,
        (parity != kRv32UartParityNone ? kControlParityEnable : 0u) |
            (parity == kRv32UartParityOdd ? kControlParityOdd : 0u) |
            (two_stop_bits ? kControlStopBits2 : 0u) |
            (line_errors ? kControlLineIrq : 0u));
}

// Liga o controle de fluxo e fixa o limiar de RTS; só na serial. O RTL ignora
// os dois campos quando não foi instanciado com `opt_flow_control`.
void Rv32UartFlowConfigure(Rv32Uart uart, bool enable, uint8_t rts_threshold) {
    if (uart.backend != kRv32UartSerial) {
        return;
    }

    UartControlUpdate(uart, kControlFlowMask,
                      (enable ? kControlFlowEnable : 0u) |
                          ((uint32_t)rts_threshold << kControlThresholdShift));
}

// Na serial escreve 1 nos quatro bits de erro (W1C); no JTAG basta ler o status.
void Rv32UartClearErrors(Rv32Uart uart) {
    if (!Rv32UartValid(uart)) {
        return;
    }

    if (uart.backend == kRv32UartSerial) {
        *UartReg(uart, kStatusOffset) = kStatusErrorMask;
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
