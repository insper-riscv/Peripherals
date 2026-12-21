// SPDX-License-Identifier: Apache-2.0
// Driver C23 do MAC Ethernet.
#ifndef RV32_ETH_H
#define RV32_ETH_H

#include <stddef.h>
#include <stdint.h>

// Identificador de uma instância do MAC Ethernet. Construa com Rv32EthNew; os
// campos são estado interno do driver.
typedef struct {
    uintptr_t base;
    uint32_t tx_words;
    uint32_t rx_words;
} Rv32Eth;

// Cria o identificador da instância de plataforma `instance` (índice a partir
// de zero, nunca um endereço MMIO). Não acessa MMIO nem reinicia ou habilita o
// hardware; instância inválida devolve identificador inválido.
Rv32Eth Rv32EthNew(size_t instance);
// Informa se o identificador tem base alinhada e tamanhos de fila coerentes.
bool Rv32EthValid(Rv32Eth device);
// Número de instâncias de MAC Ethernet da plataforma.
size_t Rv32EthInstanceCount(void);

// Liga ou desliga a recepção de quadros. Serialize as mudanças de
// configuração, pois usa leitura, modificação e escrita.
void Rv32EthEnableReceive(Rv32Eth device, bool enabled);

// Liga ou desliga o modo promíscuo, que aceita quadros de qualquer destino.
// Serialize as mudanças de configuração.
void Rv32EthPromiscuous(Rv32Eth device, bool enabled);

// Liga ou desliga a aceitação de quadros de difusão. Serialize as mudanças de
// configuração.
void Rv32EthBroadcast(Rv32Eth device, bool enabled);

// Liga ou desliga a aceitação de quadros multicast. Serialize as mudanças de
// configuração.
void Rv32EthMulticast(Rv32Eth device, bool enabled);

// Liga ou desliga a entrega de quadros com erro à fila de recepção. Serialize
// as mudanças de configuração.
void Rv32EthAcceptErrors(Rv32Eth device, bool enabled);

// Segura ou solta o reset da PHY externa. Serialize as mudanças de
// configuração.
void Rv32EthHoldPhyReset(Rv32Eth device, bool enabled);

// Pede o reset do MAC; o hardware limpa registradores e filas. Preserva os
// bits de configuração do registrador de controle.
void Rv32EthReset(Rv32Eth device);

// Lê o estado atual: a transmissão está ocupada. Não limpa eventos.
bool Rv32EthTxBusy(Rv32Eth device);

// Lê o estado atual: há quadro pronto na recepção. Não limpa eventos.
bool Rv32EthRxReady(Rv32Eth device);

// Lê o estado atual: uma transação MDIO está em andamento. Não limpa eventos.
bool Rv32EthMdioBusy(Rv32Eth device);

// Lê o nível atual da interrupção da PHY. Não limpa eventos.
bool Rv32EthPhyInterrupt(Rv32Eth device);

// Lê o estado atual: a última transação MDIO não foi reconhecida. Não limpa
// eventos.
bool Rv32EthMdioNoAck(Rv32Eth device);

// Eventos do IRQ_STATUS que a escrita de 1 limpa (W1C), combináveis com OU em
// Rv32EthClearEvents. O nível da PHY (bit 4) não é W1C e fica fora do conjunto.
enum : uint32_t {
    kRv32EthEventRxFrame = UINT32_C(1) << 0,
    kRv32EthEventTxDone = UINT32_C(1) << 1,
    kRv32EthEventError = UINT32_C(1) << 2,
    kRv32EthEventMdioDone = UINT32_C(1) << 3,
    kRv32EthEventAll = kRv32EthEventRxFrame | kRv32EthEventTxDone |
                       kRv32EthEventError | kRv32EthEventMdioDone
};

// Reconhece só os eventos pedidos em `events` (kRv32EthEvent*). Bits fora dos
// quatro eventos W1C são ignorados e os não pedidos continuam marcados, então
// um evento que chega entre a leitura do status e a limpeza não se perde.
void Rv32EthClearEvents(Rv32Eth device, uint32_t events);

// Habilita ou desabilita a interrupção de recepção.
void Rv32EthReceiveInterrupt(Rv32Eth device, bool enabled);

// Habilita ou desabilita a interrupção de transmissão.
void Rv32EthTransmitInterrupt(Rv32Eth device, bool enabled);

// Habilita ou desabilita a interrupção de erro.
void Rv32EthErrorInterrupt(Rv32Eth device, bool enabled);

// Habilita ou desabilita a interrupção de fim de transação MDIO.
void Rv32EthMdioInterrupt(Rv32Eth device, bool enabled);

// Habilita ou desabilita a interrupção vinda da PHY.
void Rv32EthPhyIrqEnable(Rv32Eth device, bool enabled);

// Lê o contador de quadros transmitidos, sem zerá-lo.
uint32_t Rv32EthTransmittedFrames(Rv32Eth device);

// Lê o contador de quadros recebidos, sem zerá-lo.
uint32_t Rv32EthReceivedFrames(Rv32Eth device);

// Lê o contador de quadros com erro de CRC, sem zerá-lo.
uint32_t Rv32EthCrcErrors(Rv32Eth device);

// Lê o contador de erros da PHY, sem zerá-lo.
uint32_t Rv32EthPhyErrors(Rv32Eth device);

// Lê o contador de quadros descartados, sem zerá-lo.
uint32_t Rv32EthDroppedFrames(Rv32Eth device);

// Lê o contador de quadros barrados pelo filtro, sem zerá-lo.
uint32_t Rv32EthFilteredFrames(Rv32Eth device);

// Tamanho em bytes do quadro pronto, sem o FCS.
uint32_t Rv32EthReceiveLength(Rv32Eth device);

// Resultado da última leitura MDIO concluída.
uint16_t Rv32EthMdioData(Rv32Eth device);

// Grava os seis octetos do endereço MAC na ordem do fio, sem conversões
// dependentes da ordem de bytes do processador. Endereço nulo é ignorado.
void Rv32EthSetMac(Rv32Eth device, const uint8_t address[6]);

// Enfileira um quadro; o hardware completa o preenchimento e o FCS e a função
// não espera o término. Devolve falso se os argumentos são inválidos, o quadro
// não cabe ou o transmissor está ocupado.
bool Rv32EthSend(Rv32Eth device, const uint8_t* frame, size_t length);

// Copia e libera o quadro pronto para `frame`, gravando o tamanho em `length`.
// Se o destino for pequeno demais o quadro continua pendente e a função
// devolve falso.
bool Rv32EthReceive(Rv32Eth device, uint8_t* frame, size_t capacity,
                    size_t* length);

// Inicia uma transação MDIO da cláusula 22 sem esperar indefinidamente;
// devolve falso se algum argumento é inválido ou o MDIO está ocupado.
bool Rv32EthMdioStart(Rv32Eth device, uint8_t phy, uint8_t reg, bool writing,
                      uint16_t value);

#endif
