// SPDX-License-Identifier: Apache-2.0
#include "rv32_usb.h"

#include <rv32_usb_platform.h>

// Deslocamentos dos registradores da ponte, em palavras [C0] (usb_consts.vhd).
enum : uint32_t {
    kRegRdata = 4,
    kRegCtrl = 5,
    kRegStatus = 6,
    kRegIrqMask = 7,
    kRegTiming = 8,
    kWordCount = 9
};

// Bit CHIP_RESET do registrador CTRL: mantém OTG_RST_N em nível baixo.
static constexpr uint32_t kCtrlChipReset = 1u;

// Acesso ao MMIO da ponte. Em teste no host (tests/c/usb_hpi.c), o MMIO é
// substituído por um modelo; sem o gancho, é um registrador volátil de 32 bits.
#ifdef RV32_USB_MMIO_HOOK
// Lê um registrador do modelo de teste no endereço dado.
uint32_t Rv32UsbHookRead(uintptr_t address);
// Escreve um registrador do modelo de teste no endereço dado.
void Rv32UsbHookWrite(uintptr_t address, uint32_t value);
// Leitura de um registrador da ponte, desviada para o modelo de teste.
#define RV32_USB_MMIO_READ(address) Rv32UsbHookRead(address)
// Escrita em um registrador da ponte, desviada para o modelo de teste.
#define RV32_USB_MMIO_WRITE(address, value) Rv32UsbHookWrite((address), (value))
#else
// Leitura volátil de um registrador de 32 bits da ponte.
#define RV32_USB_MMIO_READ(address) (*(volatile uint32_t*)(address))
// Escrita volátil em um registrador de 32 bits da ponte.
#define RV32_USB_MMIO_WRITE(address, value) \
    (*(volatile uint32_t*)(address) = (value))
#endif

// Endereço do registrador de índice `word` da ponte.
static uintptr_t RegAddress(Rv32Usb usb, unsigned word) {
    return usb.base + 4u * word;
}

// Valida base, alinhamento, janela e orçamento; inválido dá alça zerada.
Rv32Usb Rv32UsbNew(uintptr_t base, size_t poll_budget) {
    Rv32Usb usb = {0};

    if (base != 0 && base % 4 == 0 && base <= UINTPTR_MAX - 4u * kWordCount &&
        poll_budget > 0) {
        usb.base = base;
        usb.poll_budget = poll_budget;
    }

    return usb;
}

// Revalida a alça: base alinhada, janela que cabe e orçamento positivo.
bool Rv32UsbValid(Rv32Usb usb) {
    return usb.base != 0 && usb.base % 4 == 0 && usb.poll_budget > 0 &&
           usb.base <= UINTPTR_MAX - 4u * kWordCount;
}

// Devolve o número de instâncias declaradas pela plataforma.
size_t Rv32UsbInstanceCount(void) { return RV32_USB_INSTANCE_COUNT; }

// Cria a alça da instância pelas tabelas da plataforma; índice inválido dá
// alça zerada.
Rv32Usb Rv32UsbInstanceNew(size_t instance) {
    static constexpr uintptr_t kBases[] = RV32_USB_BASES;
    static constexpr size_t kBudgets[] = RV32_USB_POLL_BUDGET;

    if (instance >= Rv32UsbInstanceCount()) {
        return Rv32UsbNew(0, 0);
    }

    return Rv32UsbNew(kBases[instance], kBudgets[instance]);
}

// Devolve um perfil zerado, sem nenhum valor assumido.
Rv32UsbProfile Rv32UsbProfileNew(void) {
    Rv32UsbProfile profile = {0};

    return profile;
}

// Lê o STATUS da ponte, ou zero se a alça for inválida.
uint32_t Rv32UsbBridgeStatus(Rv32Usb usb) {
    return Rv32UsbValid(usb) ? RV32_USB_MMIO_READ(RegAddress(usb, kRegStatus))
                             : 0;
}

// Escreve o bit ERROR no STATUS para limpá-lo.
void Rv32UsbBridgeClearError(Rv32Usb usb) {
    if (Rv32UsbValid(usb)) {
        RV32_USB_MMIO_WRITE(RegAddress(usb, kRegStatus), kRv32UsbBridgeError);
    }
}

// Espera BUSY cair. Na entrada de um acesso (clear_stale), um ERROR antigo (de
// outro usuario da ponte) e limpo; depois do acesso ele e preservado para
// check_error.
static Rv32UsbErr WaitIdleFor(Rv32Usb usb, bool clear_stale) {
    for (size_t i = 0; i < usb.poll_budget; i++) {
        uint32_t status = Rv32UsbBridgeStatus(usb);

        if ((status & kRv32UsbBridgeBusy) == 0) {
            if (clear_stale && (status & kRv32UsbBridgeError) != 0) {
                Rv32UsbBridgeClearError(usb);
            }

            return kRv32UsbOk;
        }
    }

    return kRv32UsbEBusyTimeout;
}

// Espera a ponte ficar livre antes de um acesso, limpando um ERROR antigo.
static Rv32UsbErr WaitIdle(Rv32Usb usb) { return WaitIdleFor(usb, true); }

// Espera a ponte ficar livre depois de um acesso, preservando o ERROR.
static Rv32UsbErr WaitDone(Rv32Usb usb) { return WaitIdleFor(usb, false); }

// Depois de um acesso: ERROR ligado significa que o pedido foi descartado.
static Rv32UsbErr CheckError(Rv32Usb usb) {
    if ((Rv32UsbBridgeStatus(usb) & kRv32UsbBridgeError) != 0) {
        Rv32UsbBridgeClearError(usb);

        return kRv32UsbEBridge;
    }

    return kRv32UsbOk;
}

// Confere se a porta é uma das quatro portas do chip.
static bool PortValid(Rv32UsbPort port) {
    return port >= kRv32UsbPortData && port <= kRv32UsbPortStatus;
}

// Espera a ponte, escreve a palavra na porta e confere o bit ERROR.
Rv32UsbErr Rv32UsbPortWrite(Rv32Usb usb, Rv32UsbPort port, uint16_t value) {
    if (!Rv32UsbValid(usb) || !PortValid(port)) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = WaitIdle(usb);

    if (err != kRv32UsbOk) {
        return err;
    }

    RV32_USB_MMIO_WRITE(RegAddress(usb, (unsigned)port), value);
    err = WaitDone(usb);

    return err != kRv32UsbOk ? err : CheckError(usb);
}

// Espera a ponte, pede a leitura da porta, espera o fim e lê RDATA.
Rv32UsbErr Rv32UsbPortRead(Rv32Usb usb, Rv32UsbPort port, uint16_t* value) {
    if (!Rv32UsbValid(usb) || !PortValid(port) || value == nullptr) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = WaitIdle(usb);

    if (err != kRv32UsbOk) {
        return err;
    }

    // A leitura da porta so PEDE o acesso; o dado fica em RDATA [C0].
    (void)RV32_USB_MMIO_READ(RegAddress(usb, (unsigned)port));
    err = WaitDone(usb);

    if (err != kRv32UsbOk) {
        return err;
    }

    err = CheckError(usb);

    if (err == kRv32UsbOk) {
        *value = (uint16_t)(RV32_USB_MMIO_READ(RegAddress(usb, kRegRdata)) &
                            0xffffu);
    }

    return err;
}

// Segura ou solta o reset do chip pelo bit CHIP_RESET do CTRL.
void Rv32UsbChipHoldReset(Rv32Usb usb, bool hold) {
    if (Rv32UsbValid(usb)) {
        RV32_USB_MMIO_WRITE(RegAddress(usb, kRegCtrl),
                            hold ? kCtrlChipReset : 0u);
    }
}

// Empacota preparação, pulso e recuperação nos bytes 0, 1 e 2 do TIMING.
bool Rv32UsbSetTiming(Rv32Usb usb, uint8_t setup, uint8_t pulse,
                      uint8_t recovery) {
    if (!Rv32UsbValid(usb)) {
        return false;
    }

    RV32_USB_MMIO_WRITE(
        RegAddress(usb, kRegTiming),
        (uint32_t)setup | ((uint32_t)pulse << 8) | ((uint32_t)recovery << 16));

    return true;
}

// Escreve a máscara de INT0 e INT1, limitada aos dois bits baixos.
void Rv32UsbIrqMask(Rv32Usb usb, uint8_t mask) {
    if (Rv32UsbValid(usb)) {
        RV32_USB_MMIO_WRITE(RegAddress(usb, kRegIrqMask), mask & 3u);
    }
}

// Segura o reset, espera hold_us, solta e espera boot_us pelo atraso do
// chamador.
Rv32UsbErr Rv32UsbChipReset(Rv32Usb usb, Rv32UsbDelayFn delay, void* context,
                            uint32_t hold_us, uint32_t boot_us) {
    if (!Rv32UsbValid(usb) || delay == nullptr) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbChipHoldReset(usb, true);
    delay(context, hold_us);
    Rv32UsbChipHoldReset(usb, false);
    delay(context, boot_us);

    return kRv32UsbOk;
}

// Escreve o endereço de byte (par) do chip na porta ADDRESS.
Rv32UsbErr Rv32UsbHpiSetAddress(Rv32Usb usb, uint16_t address) {
    if ((address & 1u) != 0) {
        return kRv32UsbEInvalid;
    }

    return Rv32UsbPortWrite(usb, kRv32UsbPortAddress, address);
}

// Posiciona o ponteiro e lê `count` palavras da porta DATA em sequência.
Rv32UsbErr Rv32UsbHpiReadWords(Rv32Usb usb, uint16_t address, uint16_t* dst,
                               size_t count) {
    if (dst == nullptr || count == 0 || (address & 1u) != 0 ||
        count > ((size_t)UINT16_MAX - address + 1u) / 2u) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = Rv32UsbHpiSetAddress(usb, address);

    for (size_t i = 0; err == kRv32UsbOk && i < count; i++) {
        err = Rv32UsbPortRead(usb, kRv32UsbPortData, &dst[i]);
    }

    return err;
}

// Posiciona o ponteiro e escreve `count` palavras na porta DATA em sequência.
Rv32UsbErr Rv32UsbHpiWriteWords(Rv32Usb usb, uint16_t address,
                                const uint16_t* src, size_t count) {
    if (src == nullptr || count == 0 || (address & 1u) != 0 ||
        count > ((size_t)UINT16_MAX - address + 1u) / 2u) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = Rv32UsbHpiSetAddress(usb, address);

    for (size_t i = 0; err == kRv32UsbOk && i < count; i++) {
        err = Rv32UsbPortWrite(usb, kRv32UsbPortData, src[i]);
    }

    return err;
}

// Lê a porta HPI_STATUS.
Rv32UsbErr Rv32UsbHpiStatus(Rv32Usb usb, uint16_t* status) {
    return Rv32UsbPortRead(usb, kRv32UsbPortStatus, status);
}

// Escreve a mensagem na porta HPI_MAILBOX.
Rv32UsbErr Rv32UsbHpiMailboxSend(Rv32Usb usb, uint16_t message) {
    return Rv32UsbPortWrite(usb, kRv32UsbPortMailbox, message);
}

// Sonda o HPI_STATUS até o flag do mailbox e então lê a mensagem.
Rv32UsbErr Rv32UsbHpiMailboxReceive(Rv32Usb usb, const Rv32UsbProfile* profile,
                                    uint16_t* message) {
    if (!Rv32UsbValid(usb) || profile == nullptr ||
        profile->mailbox_in_flag == 0 || message == nullptr) {
        return kRv32UsbEInvalid;
    }

    for (size_t i = 0; i < usb.poll_budget; i++) {
        uint16_t status = 0;
        Rv32UsbErr err = Rv32UsbHpiStatus(usb, &status);

        if (err != kRv32UsbOk) {
            return err;
        }

        if ((status & profile->mailbox_in_flag) != 0) {
            return Rv32UsbPortRead(usb, kRv32UsbPortMailbox, message);
        }
    }

    return kRv32UsbEMailboxTimeout;
}

// Escreve as palavras no chip e relê para conferir cada uma.
Rv32UsbErr Rv32UsbLoadCode(Rv32Usb usb, uint16_t address, const uint16_t* words,
                           size_t count) {
    Rv32UsbErr err = Rv32UsbHpiWriteWords(usb, address, words, count);

    if (err != kRv32UsbOk) {
        return err;
    }

    // Releitura palavra a palavra, com o ponteiro do chip em sequencia.
    err = Rv32UsbHpiSetAddress(usb, address);

    for (size_t i = 0; err == kRv32UsbOk && i < count; i++) {
        uint16_t word = 0;

        err = Rv32UsbPortRead(usb, kRv32UsbPortData, &word);

        if (err == kRv32UsbOk && word != words[i]) {
            err = kRv32UsbEVerify;
        }
    }

    return err;
}

// Escreve os parâmetros, envia o comando, espera ACK e lê os resultados.
Rv32UsbErr Rv32UsbLcpRun(Rv32Usb usb, const Rv32UsbProfile* profile,
                         uint16_t command, const uint16_t* params,
                         size_t nparams, uint16_t* results, size_t nresults,
                         bool wait_ack) {
    if (!Rv32UsbValid(usb) || profile == nullptr || command == 0 ||
        profile->param_address == 0 || (nparams > 0 && params == nullptr) ||
        (nresults > 0 && (results == nullptr || !wait_ack))) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = kRv32UsbOk;

    if (nparams > 0) {
        err =
            Rv32UsbHpiWriteWords(usb, profile->param_address, params, nparams);
    }

    if (err == kRv32UsbOk) {
        err = Rv32UsbHpiMailboxSend(usb, command);
    }

    if (err != kRv32UsbOk || !wait_ack) {
        return err;
    }

    uint16_t reply = 0;

    err = Rv32UsbHpiMailboxReceive(usb, profile, &reply);

    if (err != kRv32UsbOk) {
        return err;
    }

    if (reply != profile->ack) {
        return kRv32UsbENak;
    }

    return nresults > 0 ? Rv32UsbHpiReadWords(usb, profile->param_address,
                                              results, nresults)
                        : kRv32UsbOk;
}

// Comando LCP que salta para o código no endereço dado.
Rv32UsbErr Rv32UsbRunCode(Rv32Usb usb, const Rv32UsbProfile* profile,
                          uint16_t address, bool wait_ack) {
    return profile == nullptr
               ? kRv32UsbEInvalid
               : Rv32UsbLcpRun(usb, profile, profile->cmd_jump_to_code,
                               &address, 1, nullptr, 0, wait_ack);
}

// Comando LCP que chama o código no endereço dado.
Rv32UsbErr Rv32UsbCallCode(Rv32Usb usb, const Rv32UsbProfile* profile,
                           uint16_t address, bool wait_ack) {
    return profile == nullptr
               ? kRv32UsbEInvalid
               : Rv32UsbLcpRun(usb, profile, profile->cmd_call_code, &address,
                               1, nullptr, 0, wait_ack);
}

// Comando LCP que lê um registrador de controle do chip.
Rv32UsbErr Rv32UsbReadCtrlReg(Rv32Usb usb, const Rv32UsbProfile* profile,
                              uint16_t reg, uint16_t* value) {
    return profile == nullptr
               ? kRv32UsbEInvalid
               : Rv32UsbLcpRun(usb, profile, profile->cmd_read_ctrl_reg, &reg,
                               1, value, 1, true);
}

// Comando LCP que escreve um registrador de controle do chip.
Rv32UsbErr Rv32UsbWriteCtrlReg(Rv32Usb usb, const Rv32UsbProfile* profile,
                               uint16_t reg, uint16_t value) {
    const uint16_t params[2] = {reg, value};

    return profile == nullptr
               ? kRv32UsbEInvalid
               : Rv32UsbLcpRun(usb, profile, profile->cmd_write_ctrl_reg,
                               params, 2, nullptr, 0, true);
}

// Lê o HPI_STATUS e uma palavra do chip, para um teste de fumaça.
Rv32UsbErr Rv32UsbSmoke(Rv32Usb usb, uint16_t address, uint16_t* hpi_status,
                        uint16_t* word) {
    if (hpi_status == nullptr || word == nullptr) {
        return kRv32UsbEInvalid;
    }

    Rv32UsbErr err = Rv32UsbHpiStatus(usb, hpi_status);

    return err != kRv32UsbOk ? err : Rv32UsbHpiReadWords(usb, address, word, 1);
}

// Constrói a alça da instância pedida com os valores padrão da plataforma.
Rv32Usb Rv32UsbPlatformNew(Rv32UsbInstance instance) {
    switch (instance) {
        case kRv32UsbDefaultInstance:
            return Rv32UsbNew(RV32_USB_DEFAULT_BASE,
                              RV32_USB_DEFAULT_POLL_BUDGET);
        default:
            return Rv32UsbNew(0, 0);
    }
}
