// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_UART_H
#define RV32_UART_H

#include <stddef.h>
#include <stdint.h>

// Implementação de hardware da UART de console: serial real ou fila JTAG.
typedef enum { kRv32UartSerial, kRv32UartJtag } Rv32UartBackend;

// Alça de uma UART: base, backend e capacidade da fila de transmissão.
typedef struct {
    uintptr_t base;
    Rv32UartBackend backend;
    size_t tx_capacity;
} Rv32Uart;

// Cria a alça. O backend e a capacidade da fila de TX têm de coincidir com o
// hardware instanciado; nenhum dos dois se deduz do tamanho da janela de MMIO
// nem do nome do slot.
Rv32Uart Rv32UartNew(uintptr_t base, Rv32UartBackend backend,
                     size_t tx_capacity);
// Indica se a alça tem base não nula.
bool Rv32UartValid(Rv32Uart uart);
// Escreve um byte se houver espaço, sem bloquear. As operações não bloqueantes
// admitem um produtor e um consumidor serializados por instância. A sondagem
// lê o STATUS, e no JTAG isso também RECONHECE a perda de TX. Os erros da
// serial ficam retidos até ClearErrors. Não há esperas escondidas.
bool Rv32UartTryWrite(Rv32Uart uart, uint8_t byte);
// Lê um byte se houver dado, sem bloquear; falso se não houver ou se `byte`
// for nulo.
bool Rv32UartTryRead(Rv32Uart uart, uint8_t* byte);
// Envia até `length` bytes e devolve quantos saíram, com um orçamento total de
// sondagens do status (não de microssegundos).
size_t Rv32UartWrite(Rv32Uart uart, const uint8_t* data, size_t length,
                     size_t poll_budget);
// No JTAG, a fila do hospedeiro está vazia. Na serial, a fila está vazia E o
// último bit de parada já saiu.
bool Rv32UartTxIdle(Rv32Uart uart);
// Habilita as interrupções de recepção, de transmissão vazia e de erro,
// preservando a configuração de linha e de fluxo do CONTROL.
void Rv32UartIrqConfigure(Rv32Uart uart, bool receive, bool transmit_empty,
                          bool errors);
// Paridade do quadro serial.
typedef enum {
    kRv32UartParityNone,
    kRv32UartParityEven,
    kRv32UartParityOdd
} Rv32UartParity;

// Configura paridade, dois bits de parada na transmissão e a interrupção por
// erro de quadro ou de paridade, sem alterar interrupções nem fluxo. Só tem
// efeito na serial.
void Rv32UartLineConfigure(Rv32Uart uart, Rv32UartParity parity,
                           bool two_stop_bits, bool line_errors);
// Liga o controle de fluxo RTS/CTS e fixa o limiar de RTS em bytes, sem
// alterar o resto do CONTROL. Só tem efeito na serial com `opt_flow_control`.
void Rv32UartFlowConfigure(Rv32Uart uart, bool enable, uint8_t rts_threshold);
// Lê o STATUS. No JTAG, a leitura limpa a flag de perda; na serial não há esse
// efeito colateral.
uint32_t Rv32UartStatusRead(Rv32Uart uart);
// Na serial, limpa os quatro erros retidos (W1C): sobrecarga de RX, descarte
// de TX, erro de quadro e erro de paridade; no JTAG, o reconhecimento se
// faz pela leitura do status.
void Rv32UartClearErrors(Rv32Uart uart);

// Instâncias de UART que a plataforma pode declarar.
typedef enum {
    kRv32UartDefaultInstance,
    kRv32UartSerialInstance,
    kRv32UartJtagInstance
} Rv32UartInstance;

// Construtor gerado da plataforma: sem endereços nem larguras na aplicação.
Rv32Uart Rv32UartPlatformNew(Rv32UartInstance instance);

#endif
