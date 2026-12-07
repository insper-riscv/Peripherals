/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_UART_H
#define RV32_UART_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum { kRv32UartSerial, kRv32UartJtag } Rv32UartBackend;

typedef struct {
    uintptr_t base;
    Rv32UartBackend backend;
    size_t tx_capacity;
} Rv32Uart;

/* Backend and TX queue capacity must match the instantiated hardware.
 * Neither can be inferred from the MMIO window size or the slot name.
 */
Rv32Uart Rv32UartNew(uintptr_t base, Rv32UartBackend backend,
                     size_t tx_capacity);
bool Rv32UartValid(Rv32Uart uart);
/* Nonblocking operations, one serialized producer/consumer per instance.
 * Readiness polling reads STATUS: on JTAG this also ACKNOWLEDGES dropped TX.
 * Serial error bits are sticky until clear_errors. No hidden waits/delays.
 */
bool Rv32UartTryWrite(Rv32Uart uart, uint8_t byte);
bool Rv32UartTryRead(Rv32Uart uart, uint8_t* byte);
/* Returns bytes sent, using a total status-poll budget (not microseconds). */
size_t Rv32UartWrite(Rv32Uart uart, const uint8_t* data, size_t length,
                     size_t poll_budget);
/* JTAG: empty host queue. Serial: queue empty AND last stop bit sent. */
bool Rv32UartTxIdle(Rv32Uart uart);
void Rv32UartIrqConfigure(Rv32Uart uart, bool receive, bool transmit_empty,
                          bool errors);
/* JTAG read clears the dropped flag. Serial read has no such side effect. */
uint32_t Rv32UartStatusRead(Rv32Uart uart);
/* Serial clears both sticky errors (W1C); JTAG acknowledges by status read. */
void Rv32UartClearErrors(Rv32Uart uart);

typedef enum {
    kRv32UartDefaultInstance,
    kRv32UartSerialInstance,
    kRv32UartJtagInstance
} Rv32UartInstance;

/* Generated platform constructor: no application addresses or widths. */
Rv32Uart Rv32UartPlatformNew(Rv32UartInstance instance);

#endif
