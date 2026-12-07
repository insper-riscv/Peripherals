// SPDX-License-Identifier: Apache-2.0
// Valores seguros de reserva; o SDK gera este cabeçalho a partir do mapa.
#ifndef RV32_UART_PLATFORM_H
#define RV32_UART_PLATFORM_H

// Base, backend e capacidade da fila de TX da instância padrão.
#define RV32_UART_DEFAULT_BASE 0
#define RV32_UART_DEFAULT_BACKEND kRv32UartSerial
#define RV32_UART_DEFAULT_TX_CAPACITY 0
// Base, backend e capacidade da fila de TX da instância serial.
#define RV32_UART_SERIAL_BASE 0
#define RV32_UART_SERIAL_BACKEND kRv32UartSerial
#define RV32_UART_SERIAL_TX_CAPACITY 0
// Base, backend e capacidade da fila de TX da instância JTAG.
#define RV32_UART_JTAG_BASE 0
#define RV32_UART_JTAG_BACKEND kRv32UartSerial
#define RV32_UART_JTAG_TX_CAPACITY 0

#endif
