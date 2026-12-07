// SPDX-License-Identifier: Apache-2.0
#ifndef RV32_FLASH_H
#define RV32_FLASH_H

#include <stddef.h>
#include <stdint.h>

// Alça do controlador de FLASH: endereço base e tamanho da página em bytes.
typedef struct {
    uintptr_t base;
    size_t page_bytes;
} Rv32Flash;

// Comandos que o controlador aceita, com o código escrito no registrador.
typedef enum {
    kRv32FlashEraseSector = 2,
    kRv32FlashProgramPage = 3,
    kRv32FlashProtectSector = 4,
    kRv32FlashUnprotectSector = 5
} Rv32FlashCommand;

// Cria a alça. O tamanho da página deve ser potência de dois de ao menos 8
// bytes; argumentos inválidos produzem uma alça inválida.
Rv32Flash Rv32FlashNew(uintptr_t base, size_t page_bytes);
// Indica se a alça tem base e tamanho de página válidos.
bool Rv32FlashValid(Rv32Flash flash);
// Lê se o controlador está ocupado com um comando.
bool Rv32FlashBusy(Rv32Flash flash);
// Lê se o último comando foi recusado.
bool Rv32FlashRefused(Rv32Flash flash);
// Escreve uma palavra no buffer de página. O índice é uma palavra dentro da
// página, não um endereço em bytes, e escritas com o controlador ocupado são
// rejeitadas. Preencha todas as palavras antes de programar, pois as não
// escritas mantêm o dado antigo do buffer. Use UINT32_MAX nas palavras que
// devem ficar inalteradas em uma página parcial.
bool Rv32FlashBufferWord(Rv32Flash flash, size_t word, uint32_t value);
// Não bloqueante: envia o write-enable e o comando; verdadeiro significa
// submetido, NÃO concluído. O endereço é um endereço em bytes da FLASH. O
// chamador serializa todos os comandos. Sonde busy e refused ou use a IRQ, e
// execute o código de apagar e programar fora dessa FLASH.
bool Rv32FlashSubmit(Rv32Flash flash, Rv32FlashCommand command,
                     uint32_t byte_address);
// Habilita as interrupções de conclusão e de recusa.
void Rv32FlashIrqConfigure(Rv32Flash flash, bool done, bool refused);
// Lê os eventos pendentes: bit 0 para conclusão e bit 1 para recusa.
uint32_t Rv32FlashIrqPending(Rv32Flash flash);
// Reconhece eventos por escrita de um (W1C), ao contrário de GPIO e TIMER.
// Cada booleano escolhe um evento a reconhecer.
void Rv32FlashIrqAcknowledge(Rv32Flash flash, bool done, bool refused);

// Construtor gerado da plataforma: sem endereços nem larguras na aplicação.
Rv32Flash Rv32FlashPlatformNew(void);

#endif
