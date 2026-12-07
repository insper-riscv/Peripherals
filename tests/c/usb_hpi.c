// SPDX-License-Identifier: Apache-2.0
// Teste do driver USB no computador, contra um MODELO escrito junto com o
// driver.
//
// SUPOSICAO: o modelo do CY7C67200 abaixo (portas HPI, ponteiro com
// autoincremento, mailbox, flag de mailbox no bit 0 do status, comandos do
// BIOS) reflete o que o autor lembra do chip, sem datasheet. Passar neste teste
// prova que o driver e coerente com o modelo e com a ponte do RTL
// (usb_regs.vhd), NAO que o chip real se comporta assim. O modelo da ponte
// segue o RTL (secao 2 do doc da ponte): leitura de porta so pede o acesso e o
// dado fica em RDATA; pedido com BUSY ligado e descartado e liga ERROR.
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "rv32_usb.h"

// Endereço base da ponte USB no modelo de teste.
static constexpr uint32_t kBase = 0x40000000u;
// Tamanho da memória do chip modelado, em palavras de 16 bits.
static constexpr int kMemWords = 0x8000;

// Perfil que o modelo implementa (os mesmos valores de rv32_usb_unverified.c).
static constexpr Rv32UsbProfile kModelProfile = {
    .mailbox_in_flag = 0x0001,
    .param_address = 0x0144,
    .ack = 0x0FED,
    .nak = 0xDEAD,
    .cmd_jump_to_code = 0xCE00,
    .cmd_exec_interrupt = 0xCE01,
    .cmd_read_ctrl_reg = 0xCE02,
    .cmd_write_ctrl_reg = 0xCE03,
    .cmd_call_code = 0xCE04,
};

// Estado do modelo: registradores da ponte e memória, ponteiro, mailbox e
// BIOS do chip, com chaves para injetar falhas.
static struct {
    // ponte
    uint32_t ctrl, irq_mask, timing, rdata;
    bool error;
    unsigned busy_left;
    unsigned busy_per_access;
    bool force_error_next;
    unsigned accesses;
    unsigned discarded;
    // chip
    uint16_t mem[kMemWords];
    uint16_t ctrl_regs[16];
    uint16_t ptr;
    bool mbx_full;
    uint16_t mbx_reply;
    unsigned mbx_delay_left;
    unsigned mbx_delay;
    bool bios_silent;
    bool bios_nak;
    bool corrupt_writes;
    uint16_t jump_target;
    uint16_t call_target;
    unsigned last_status_flags;
} m;

// Zera o modelo e fixa o estado inicial: reset do chip ligado e 2 leituras de
// BUSY por acesso.
static void ModelReset(void) {
    memset(&m, 0, sizeof(m));
    m.ctrl = 1;
    m.busy_per_access = 2;
}

// Executa um comando LCP do BIOS modelado: prepara a resposta no mailbox e
// aplica o efeito do comando sobre os parâmetros.
static void BiosCommand(uint16_t cmd) {
    const uint16_t* p = &m.mem[kModelProfile.param_address / 2];

    if (m.bios_silent) {
        return;
    }

    m.mbx_reply = m.bios_nak ? kModelProfile.nak : kModelProfile.ack;
    m.mbx_full = true;
    m.mbx_delay_left = m.mbx_delay;

    if (m.bios_nak) {
        return;
    }

    if (cmd == kModelProfile.cmd_jump_to_code) {
        m.jump_target = p[0];
    } else if (cmd == kModelProfile.cmd_call_code) {
        m.call_target = p[0];
    } else if (cmd == kModelProfile.cmd_write_ctrl_reg) {
        m.ctrl_regs[p[0] & 15u] = p[1];
    } else if (cmd == kModelProfile.cmd_read_ctrl_reg) {
        m.mem[kModelProfile.param_address / 2] = m.ctrl_regs[p[0] & 15u];
    }
}

// Lê uma porta HPI do chip modelado, com auto-incremento na porta DATA.
static uint16_t ChipRead(unsigned port) {
    switch (port) {
        case kRv32UsbPortData: {
            uint16_t v = m.mem[(m.ptr / 2u) % kMemWords];

            m.ptr = (uint16_t)(m.ptr + 2u);

            return v;
        }
        case kRv32UsbPortMailbox: {
            uint16_t v = m.mbx_reply;

            m.mbx_full = false;

            return v;
        }
        case kRv32UsbPortAddress:
            return m.ptr;
        default:
            return (m.mbx_full && m.mbx_delay_left == 0) ? 0x0001u : 0u;
    }
}

// Escreve uma porta HPI do chip modelado, com auto-incremento na porta DATA.
static void ChipWrite(unsigned port, uint16_t value) {
    switch (port) {
        case kRv32UsbPortData:
            m.mem[(m.ptr / 2u) % kMemWords] =
                m.corrupt_writes ? (uint16_t)(value ^ 1u) : value;
            m.ptr = (uint16_t)(m.ptr + 2u);
            break;
        case kRv32UsbPortMailbox:
            BiosCommand(value);
            break;
        case kRv32UsbPortAddress:
            m.ptr = value;
            break;
        default:
            break;
    }
}

// Gancho de leitura de MMIO do driver: modela a ponte, que descarta acessos
// com BUSY ligado e guarda o dado lido em RDATA.
uint32_t Rv32UsbHookRead(uintptr_t address) {
    unsigned word = (unsigned)((address - kBase) / 4u);

    if (word <= 3) {
        if (m.busy_left > 0) {
            m.error = true;
            m.discarded++;

            return 0;
        }

        m.accesses++;
        m.rdata = ChipRead(word);
        m.busy_left = m.busy_per_access;

        return 0;
    }

    switch (word) {
        case 4:
            return m.busy_left > 0 ? 0xBAD0u : m.rdata;
        case 5:
            return m.ctrl;
        case 6: {
            uint32_t status = (m.busy_left > 0 ? kRv32UsbBridgeBusy : 0u) |
                              (m.error ? kRv32UsbBridgeError : 0u);

            if (m.busy_left > 0) {
                m.busy_left--;
            }

            if (m.mbx_delay_left > 0) {
                m.mbx_delay_left--;
            }

            return status;
        }
        case 7:
            return m.irq_mask;
        default:
            return m.timing;
    }
}

// Gancho de escrita de MMIO do driver: modela os registradores da ponte e as
// portas do chip.
void Rv32UsbHookWrite(uintptr_t address, uint32_t value) {
    unsigned word = (unsigned)((address - kBase) / 4u);

    if (word <= 3) {
        if (m.busy_left > 0) {
            m.error = true;
            m.discarded++;

            return;
        }

        m.accesses++;
        ChipWrite(word, (uint16_t)value);
        m.busy_left = m.busy_per_access;

        if (m.force_error_next) {
            m.force_error_next = false;
            m.error = true;
        }

        return;
    }

    if (word == 5) {
        m.ctrl = value & 3u;
    } else if (word == 6) {
        if ((value & kRv32UsbBridgeError) != 0) {
            m.error = false;
        }
    } else if (word == 7) {
        m.irq_mask = value & 3u;
    } else if (word == 8) {
        m.timing = value & 0xffffffu;
    }
}

// Registro de cada atraso pedido por ChipReset: estado do CTRL e duração.
static unsigned reset_log[4];
// Quantidade de atrasos pedidos por ChipReset.
static unsigned reset_calls;

// Atraso falso que só registra o estado do CTRL e a duração pedida.
static void FakeDelay(void* context, uint32_t microseconds) {
    (void)context;
    assert(reset_calls < 4);
    reset_log[reset_calls++] = (unsigned)(m.ctrl | (microseconds << 4));
}

// Reinicia o modelo e devolve uma alça válida para ele.
static Rv32Usb Make(void) {
    ModelReset();

    Rv32Usb usb = Rv32UsbNew(kBase, 64);

    assert(Rv32UsbValid(usb));

    return usb;
}

// Confere a validação da alça e que alças inválidas são recusadas.
static void TestHandle(void) {
    assert(!Rv32UsbValid(Rv32UsbNew(0, 8)));
    assert(!Rv32UsbValid(Rv32UsbNew(3, 8)));
    assert(!Rv32UsbValid(Rv32UsbNew(kBase, 0)));
    assert(!Rv32UsbValid(Rv32UsbNew(UINTPTR_MAX - 3, 8)));
    assert(!Rv32UsbValid(Rv32UsbPlatformNew(kRv32UsbDefaultInstance)));

    uint16_t v;

    assert(Rv32UsbPortRead(Rv32UsbNew(0, 8), kRv32UsbPortData, &v) ==
           kRv32UsbEInvalid);
}

// Confere o teste de fumaça: status da HPI e leitura de uma palavra.
static void TestSmoke(void) {
    Rv32Usb usb = Make();
    uint16_t status = 0xffff;
    uint16_t word = 0;

    m.mem[0x10] = 0x1234;
    assert(Rv32UsbSmoke(usb, 0x20, &status, &word) == kRv32UsbOk);
    assert(word == 0x1234);
    assert(status == 0);
    assert(m.discarded == 0);
    assert(Rv32UsbSmoke(usb, 0x21, &status, &word) == kRv32UsbEInvalid);
}

// Confere leitura e escrita de palavras com auto-incremento do ponteiro.
static void TestWordsAutoincrement(void) {
    Rv32Usb usb = Make();
    const uint16_t src[5] = {0xA001, 0xA002, 0xA003, 0xA004, 0xA005};
    uint16_t dst[5] = {0};

    assert(Rv32UsbHpiWriteWords(usb, 0x0200, src, 5) == kRv32UsbOk);

    for (unsigned i = 0; i < 5; i++) {
        assert(m.mem[0x100 + i] == src[i]);
    }

    assert(m.ptr == 0x0200 + 10);
    assert(Rv32UsbHpiReadWords(usb, 0x0200, dst, 5) == kRv32UsbOk);
    assert(memcmp(src, dst, sizeof(src)) == 0);
    assert(Rv32UsbHpiReadWords(usb, 0x0200, dst, 0) == kRv32UsbEInvalid);
    assert(Rv32UsbHpiReadWords(usb, 0x0200, nullptr, 1) == kRv32UsbEInvalid);
    assert(m.discarded == 0);
}

// Confere o tempo esgotado do BUSY e o tratamento do bit ERROR da ponte.
static void TestBridgeErrors(void) {
    Rv32Usb usb = Make();
    uint16_t v = 0;

    // BUSY dura mais que o orcamento: tempo esgotado, sem pedido descartado.
    m.busy_per_access = 1000;
    assert(Rv32UsbPortWrite(usb, kRv32UsbPortAddress, 0) ==
           kRv32UsbEBusyTimeout);
    assert(Rv32UsbPortRead(usb, kRv32UsbPortData, &v) == kRv32UsbEBusyTimeout);

    // ERROR depois do acesso vira E_BRIDGE e e limpo.
    usb = Make();
    m.force_error_next = true;
    assert(Rv32UsbPortWrite(usb, kRv32UsbPortAddress, 0) == kRv32UsbEBridge);
    assert(!m.error);
    assert(Rv32UsbPortWrite(usb, kRv32UsbPortAddress, 0) == kRv32UsbOk);

    // ERROR antigo e limpo na entrada e nao contamina o acesso seguinte.
    m.error = true;
    assert(Rv32UsbPortRead(usb, kRv32UsbPortStatus, &v) == kRv32UsbOk);
}

// Confere os registradores da ponte: tempos, máscara de IRQ e reset do chip.
static void TestRegisters(void) {
    Rv32Usb usb = Make();

    assert(Rv32UsbSetTiming(usb, 2, 6, 4));
    assert(m.timing == (2u | (6u << 8) | (4u << 16)));
    Rv32UsbIrqMask(usb, 0xff);
    assert(m.irq_mask == 3);
    assert(m.ctrl == 1);
    Rv32UsbChipHoldReset(usb, false);
    assert(m.ctrl == 0);
    Rv32UsbChipHoldReset(usb, true);
    assert(m.ctrl == 1);

    reset_calls = 0;
    assert(Rv32UsbChipReset(usb, FakeDelay, nullptr, 10, 20) == kRv32UsbOk);
    assert(reset_calls == 2);
    assert(reset_log[0] == (1u | (10u << 4)));
    assert(reset_log[1] == (0u | (20u << 4)));
    assert(Rv32UsbChipReset(usb, nullptr, nullptr, 1, 1) == kRv32UsbEInvalid);
}

// Confere a carga de código, os comandos LCP, ACK e NAK, BIOS mudo e perfil
// vazio.
static void TestLoadAndLcp(void) {
    Rv32Usb usb = Make();
    const Rv32UsbProfile p = Rv32UsbProfileUnverified();
    const uint16_t code[3] = {0x1111, 0x2222, 0x3333};
    uint16_t v = 0;

    assert(memcmp(&p, &kModelProfile, sizeof(p)) == 0);
    assert(Rv32UsbLoadCode(usb, 0x0400, code, 3) == kRv32UsbOk);
    assert(m.mem[0x200] == 0x1111 && m.mem[0x202] == 0x3333);

    m.corrupt_writes = true;
    assert(Rv32UsbLoadCode(usb, 0x0400, code, 3) == kRv32UsbEVerify);
    m.corrupt_writes = false;

    m.mbx_delay = 3;
    assert(Rv32UsbRunCode(usb, &p, 0x0400, true) == kRv32UsbOk);
    assert(m.jump_target == 0x0400);
    assert(Rv32UsbCallCode(usb, &p, 0x0500, true) == kRv32UsbOk);
    assert(m.call_target == 0x0500);
    assert(Rv32UsbWriteCtrlReg(usb, &p, 5, 0xBEEF) == kRv32UsbOk);
    assert(m.ctrl_regs[5] == 0xBEEF);
    assert(Rv32UsbReadCtrlReg(usb, &p, 5, &v) == kRv32UsbOk);
    assert(v == 0xBEEF);

    // Sem esperar o ACK, a resposta fica no mailbox.
    m.mbx_full = false;
    assert(Rv32UsbRunCode(usb, &p, 0x0600, false) == kRv32UsbOk);
    assert(m.mbx_full);
    assert(Rv32UsbHpiMailboxReceive(usb, &p, &v) == kRv32UsbOk);
    assert(v == p.ack);

    m.bios_nak = true;
    assert(Rv32UsbRunCode(usb, &p, 0x0400, true) == kRv32UsbENak);
    m.bios_nak = false;
    m.bios_silent = true;
    assert(Rv32UsbRunCode(usb, &p, 0x0400, true) == kRv32UsbEMailboxTimeout);
    m.bios_silent = false;

    // Perfil vazio: nada e inventado, tudo recusa.
    const Rv32UsbProfile empty = {0};

    assert(Rv32UsbRunCode(usb, &empty, 0x0400, true) == kRv32UsbEInvalid);
    assert(Rv32UsbHpiMailboxReceive(usb, &empty, &v) == kRv32UsbEInvalid);
    assert(Rv32UsbRunCode(usb, nullptr, 0x0400, true) == kRv32UsbEInvalid);
    assert(m.discarded == 0);
}

// Roda os testes do driver USB contra o modelo; qualquer falha aborta por
// assert.
int main(void) {
    TestHandle();
    TestSmoke();
    TestWordsAutoincrement();
    TestBridgeErrors();
    TestRegisters();
    TestLoadAndLcp();
    puts("usb_hpi: PASS");

    return 0;
}
