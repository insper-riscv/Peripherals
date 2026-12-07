// SPDX-License-Identifier: Apache-2.0
// Driver C23 da ponte USB (usb_bridge) e da camada HPI do Cypress CY7C67200
// (DE2-115, manual secao 4.17).
//
// Camadas:
//   1. ponte: as nove palavras do periferico (confirmadas pelo RTL do PR #55);
//   2. HPI: quatro portas do chip, memoria por ADDRESS+DATA, mailbox, status;
//   3. LCP/BIOS: carga e execucao de codigo no chip, SEM valores embutidos.
//
// Nivel de confianca de cada afirmacao (ver docs/pt-br/USB/usb_driver.md):
//   [C0] confirmado pelo manual da DE2-115 ou pelo RTL do periferico;
//   [C1] protocolo HPI conhecido, sem fonte em Docs (datasheet ausente);
//   [C2] valor de memoria, NAO CONFIRMADO: nunca e usado sem o chamador
//        fornece-lo (Rv32UsbProfile) ou chamar Rv32UsbProfileUnverified().
// Sem alocacao dinamica, sem esperas ocultas: toda espera e limitada por um
// orcamento de leituras do STATUS, e atrasos em tempo vem de callback do
// chamador.
#ifndef RV32_USB_H
#define RV32_USB_H

#include <stddef.h>
#include <stdint.h>

// [C0] Portas do chip = endereco de palavra das quatro primeiras janelas.
typedef enum {
    kRv32UsbPortData = 0,     // HPI_DATA    (HC_DATA na ponte)
    kRv32UsbPortMailbox = 1,  // HPI_MAILBOX (HC_CMD)
    kRv32UsbPortAddress = 2,  // HPI_ADDRESS (DC_DATA)
    kRv32UsbPortStatus = 3    // HPI_STATUS  (DC_CMD)
} Rv32UsbPort;

// [C0] Bits do registrador STATUS da ponte: interrupção 0 do chip.
static constexpr uint32_t kRv32UsbBridgeInt0 = (1u << 0);
// Interrupção 1 do chip.
static constexpr uint32_t kRv32UsbBridgeInt1 = (1u << 1);
// Pedido de DMA do chip.
static constexpr uint32_t kRv32UsbBridgeDreq = (1u << 2);
// Ponte ocupada com um acesso em andamento.
static constexpr uint32_t kRv32UsbBridgeBusy = (1u << 3);
// Acesso descartado por ter chegado com a ponte ocupada.
static constexpr uint32_t kRv32UsbBridgeError = (1u << 4);

// Códigos de erro do driver.
typedef enum {
    kRv32UsbOk = 0,
    kRv32UsbEInvalid,         // handle, argumento ou perfil invalido
    kRv32UsbEBusyTimeout,     // BUSY nao caiu dentro do orcamento
    kRv32UsbEBridge,          // bit ERROR da ponte (acesso descartado)
    kRv32UsbEMailboxTimeout,  // nenhuma mensagem do chip no orcamento
    kRv32UsbENak,             // o BIOS respondeu algo diferente de ACK
    kRv32UsbEVerify           // leitura de volta difere do escrito
} Rv32UsbErr;

// Alça da ponte: endereço base e orçamento de leituras do STATUS por espera.
typedef struct {
    uintptr_t base;
    size_t poll_budget;
} Rv32Usb;

// Nao aloca nem escreve no hardware. base precisa ser nao nula, alinhada a 4 e
// caber a janela; poll_budget precisa ser > 0. Invalido gera handle invalido.
Rv32Usb Rv32UsbNew(uintptr_t base, size_t poll_budget);
// Indica se a alça tem base e orçamento válidos.
bool Rv32UsbValid(Rv32Usb usb);
// Seleciona a instância da plataforma: nenhum endereço de MMIO na aplicação.
Rv32Usb Rv32UsbInstanceNew(size_t instance);
// Número de instâncias da ponte USB que a plataforma declara.
size_t Rv32UsbInstanceCount(void);

// ---- Camada 1: ponte [C0] ------------------------------------------------

// Escreve 16 bits numa porta e espera a ponte ficar livre.
Rv32UsbErr Rv32UsbPortWrite(Rv32Usb usb, Rv32UsbPort port, uint16_t value);
// Pede a leitura, espera BUSY cair e devolve RDATA.
Rv32UsbErr Rv32UsbPortRead(Rv32Usb usb, Rv32UsbPort port, uint16_t* value);
// Lê o registrador STATUS da ponte (bits kRv32UsbBridge*).
uint32_t Rv32UsbBridgeStatus(Rv32Usb usb);
// Limpa o bit ERROR da ponte escrevendo-o no STATUS.
void Rv32UsbBridgeClearError(Rv32Usb usb);
// CTRL.CHIP_RESET: true mantem OTG_RST_N em nivel baixo.
void Rv32UsbChipHoldReset(Rv32Usb usb, bool hold);
// Preparacao, pulso e recuperacao em ciclos de clock (cada campo 0..255).
bool Rv32UsbSetTiming(Rv32Usb usb, uint8_t setup, uint8_t pulse,
                      uint8_t recovery);
// Bit 0 habilita INT0, bit 1 habilita INT1 em o_irq.
void Rv32UsbIrqMask(Rv32Usb usb, uint8_t mask);

// Atraso em microssegundos fornecido pelo chamador (o driver nao conhece o
// clock).
typedef void (*Rv32UsbDelayFn)(void* context, uint32_t microseconds);

// Pulso de reset: segura, espera hold_us, solta, espera boot_us. Os dois tempos
// dependem do chip e NAO ESTAO CONFIRMADOS: sem valor padrao, o chamador os
// escolhe a partir do datasheet.
Rv32UsbErr Rv32UsbChipReset(Rv32Usb usb, Rv32UsbDelayFn delay, void* context,
                            uint32_t hold_us, uint32_t boot_us);

// ---- Camada 2: HPI [C1] --------------------------------------------------

// Palavras de 16 bits do chip, por endereco de BYTE do chip (par). Escreve em
// ADDRESS e acessa DATA em sequencia: o ponteiro do chip avanca sozinho a cada
// acesso a DATA [C1]. Nao ha ordem de bytes: o dado e a palavra de 16 bits.
// Este grupo posiciona o ponteiro do chip no endereço dado.
Rv32UsbErr Rv32UsbHpiSetAddress(Rv32Usb usb, uint16_t address);
// Lê `count` palavras do chip a partir do endereço, com auto-incremento.
Rv32UsbErr Rv32UsbHpiReadWords(Rv32Usb usb, uint16_t address, uint16_t* dst,
                               size_t count);
// Escreve `count` palavras no chip a partir do endereço, com auto-incremento.
Rv32UsbErr Rv32UsbHpiWriteWords(Rv32Usb usb, uint16_t address,
                                const uint16_t* src, size_t count);
// Lê a porta HPI_STATUS do chip.
Rv32UsbErr Rv32UsbHpiStatus(Rv32Usb usb, uint16_t* status);
// Escreve uma mensagem na porta HPI_MAILBOX do chip.
Rv32UsbErr Rv32UsbHpiMailboxSend(Rv32Usb usb, uint16_t message);

// Perfil dos valores [C2]: tudo o que o driver precisa saber do chip e do BIOS
// e que o datasheet nao confirmou aqui. Campo zero em codigo de comando
// significa "comando nao configurado" (as funcoes devolvem kRv32UsbEInvalid).
typedef struct {
    uint16_t mailbox_in_flag;  // bit do HPI_STATUS: ha mensagem do chip para o
                               // host
    uint16_t param_address;    // endereco dos parametros do LCP no chip
    uint16_t ack;              // resposta de aceite do BIOS
    uint16_t nak;              // resposta de recusa do BIOS
    uint16_t cmd_jump_to_code;
    uint16_t cmd_call_code;
    uint16_t cmd_exec_interrupt;
    uint16_t cmd_read_ctrl_reg;
    uint16_t cmd_write_ctrl_reg;
} Rv32UsbProfile;

// Começa um perfil de BIOS configurado explicitamente, sem valores padrão não
// verificados.
Rv32UsbProfile Rv32UsbProfileNew(void);

// Valores lembrados de memoria, NAO CONFIRMADOS (ver rv32_usb_unverified.c).
Rv32UsbProfile Rv32UsbProfileUnverified(void);

// Espera mensagem do chip no mailbox e le. Precisa de profile->mailbox_in_flag.
Rv32UsbErr Rv32UsbHpiMailboxReceive(Rv32Usb usb, const Rv32UsbProfile* profile,
                                    uint16_t* message);

// ---- Camada 3: carga e execucao de codigo --------------------------------

// Escreve a imagem na RAM do chip pela HPI e le de volta para conferir.
Rv32UsbErr Rv32UsbLoadCode(Rv32Usb usb, uint16_t address, const uint16_t* words,
                           size_t count);

// Comando LCP generico: escreve params em param_address, envia o codigo no
// mailbox, espera a resposta e compara com ack/nak; se results != nullptr le
// nresults palavras a partir de param_address depois do ACK (posicao NAO
// CONFIRMADA). wait_ack false envia e retorna sem esperar.
Rv32UsbErr Rv32UsbLcpRun(Rv32Usb usb, const Rv32UsbProfile* profile,
                         uint16_t command, const uint16_t* params,
                         size_t nparams, uint16_t* results, size_t nresults,
                         bool wait_ack);
// Comandos nomeados; a disposicao dos parametros e [C2]. Este salta para o
// codigo no endereço dado.
Rv32UsbErr Rv32UsbRunCode(Rv32Usb usb, const Rv32UsbProfile* profile,
                          uint16_t address, bool wait_ack);
// Chama o codigo no endereço dado e retorna ao BIOS.
Rv32UsbErr Rv32UsbCallCode(Rv32Usb usb, const Rv32UsbProfile* profile,
                           uint16_t address, bool wait_ack);
// Lê um registrador de controle do chip pelo BIOS.
Rv32UsbErr Rv32UsbReadCtrlReg(Rv32Usb usb, const Rv32UsbProfile* profile,
                              uint16_t reg, uint16_t* value);
// Escreve um registrador de controle do chip pelo BIOS.
Rv32UsbErr Rv32UsbWriteCtrlReg(Rv32Usb usb, const Rv32UsbProfile* profile,
                               uint16_t reg, uint16_t value);

// Teste de fumaca: le o STATUS da HPI e uma palavra do chip no endereco dado.
Rv32UsbErr Rv32UsbSmoke(Rv32Usb usb, uint16_t address, uint16_t* hpi_status,
                        uint16_t* word);

// Instâncias de ponte USB que a plataforma pode declarar.
typedef enum { kRv32UsbDefaultInstance } Rv32UsbInstance;

// Construtor gerado pela plataforma: sem enderecos na aplicacao.
Rv32Usb Rv32UsbPlatformNew(Rv32UsbInstance instance);

#endif
