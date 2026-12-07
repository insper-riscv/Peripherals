/* SPDX-License-Identifier: Apache-2.0 */
#ifndef RV32_FLASH_H
#define RV32_FLASH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uintptr_t base;
    size_t page_bytes;
} Rv32Flash;

typedef enum {
    kRv32FlashEraseSector = 2,
    kRv32FlashProgramPage = 3,
    kRv32FlashProtectSector = 4,
    kRv32FlashUnprotectSector = 5
} Rv32FlashCommand;

Rv32Flash Rv32FlashNew(uintptr_t base, size_t page_bytes);
bool Rv32FlashValid(Rv32Flash flash);
bool Rv32FlashBusy(Rv32Flash flash);
bool Rv32FlashRefused(Rv32Flash flash);
/* Index is a word within a page, not a byte address. Busy writes are rejected.
 * Fill every word before programming; unwritten words retain old buffer data.
 * Use UINT32_MAX for words that must remain unchanged in a partial page.
 */
bool Rv32FlashBufferWord(Rv32Flash flash, size_t word, uint32_t value);
/* Nonblocking: sends write-enable and command; true means submitted, NOT done.
 * ADDR is a FLASH byte address. Caller serializes all flash commands.
 * Poll busy/refused or use IRQ; execute erase/program code outside that FLASH.
 */
bool Rv32FlashSubmit(Rv32Flash flash, Rv32FlashCommand command,
                     uint32_t byte_address);
void Rv32FlashIrqConfigure(Rv32Flash flash, bool done, bool refused);
uint32_t Rv32FlashIrqPending(Rv32Flash flash);
/* W1C, unlike GPIO/TIMER. Each bool selects one event to acknowledge. */
void Rv32FlashIrqAcknowledge(Rv32Flash flash, bool done, bool refused);

/* Generated platform constructor: no application addresses or widths. */
Rv32Flash Rv32FlashPlatformNew(void);

#endif
