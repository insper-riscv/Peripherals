//! Periférico selecionado pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e os outros usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_usb_sys as sys;

/// Erros devolvidos pela API do periférico.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe nesta plataforma.
    Unavailable,
    /// A operação não é suportada por esta variante de hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar esta operação.
    WouldBlock,
    /// O orçamento limitado de espera por polling esgotou.
    Timeout,
    /// O hardware reportou um erro de operação.
    Hardware,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unavailable => "Peripheral unavailable on this platform.",
            Self::Unsupported => "Operation unsupported by this hardware variant.",
            Self::OutOfRange => "Value outside the supported range.",
            Self::WouldBlock => "Hardware cannot accept this operation yet.",
            Self::Timeout => "The bounded polling budget expired.",
            Self::Hardware => "Hardware reported an operation error.",
        })
    }
}

impl core::error::Error for Error {}

/// Uma instância da ponte USB (HPI) selecionada pela plataforma.
/// Não é Send nem Sync: a configuração exige serialização com as interrupções.
#[derive(Debug)]
pub struct Usb {
    inner: sys::Rv32Usb,
    _single_thread: PhantomData<*mut ()>,
}

impl Usb {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o periférico.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _device = Usb::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma numerada a partir de zero, nunca um endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a instância não existir.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _device = Usb::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: o construtor C só valida o índice contra o mapa de plataforma e nunca
        // acessa o MMIO; um índice inválido resulta num handle inválido, rejeitado abaixo.
        let inner = unsafe { sys::rv32_usb_instance_new(index) };

        // SAFETY: `inner` acabou de sair do construtor C e a função apenas inspeciona
        // os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_usb_valid(inner) } {
            return Err(Error::Unavailable);
        }

        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Conta as instâncias geradas a partir do mapa de plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _count = Usb::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve a quantidade de instâncias do mapa de
        // plataforma, sem argumentos e sem acessar o MMIO.
        unsafe { sys::rv32_usb_instance_count() }
    }

    /// Indica se a ponte está ocupada com uma transferência. Não consome dados do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_status` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_status(self.inner) & 8 != 0 }
    }

    /// Indica se a ponte registrou um erro. Não consome dados do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _state = device.has_error();
    /// # Ok(())
    /// # }
    /// ```
    pub fn has_error(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_status` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_status(self.inner) & 16 != 0 }
    }

    /// Indica se a entrada de interrupção 0 do chip está ativa. Não consome dados do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _state = device.interrupt0();
    /// # Ok(())
    /// # }
    /// ```
    pub fn interrupt0(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_status` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_status(self.inner) & 1 != 0 }
    }

    /// Indica se a entrada de interrupção 1 do chip está ativa. Não consome dados do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _state = device.interrupt1();
    /// # Ok(())
    /// # }
    /// ```
    pub fn interrupt1(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_status` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_status(self.inner) & 2 != 0 }
    }

    /// Indica se o chip está pedindo DMA. Não consome dados do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// let _state = device.dma_requested();
    /// # Ok(())
    /// # }
    /// ```
    pub fn dma_requested(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_status` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_status(self.inner) & 4 != 0 }
    }

    /// Limpa somente o bit de erro da ponte com uma escrita W1C.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// device.clear_error();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_error(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_bridge_clear_error` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_bridge_clear_error(self.inner) };
    }

    /// Mantém ou libera o reset do chip; nenhum atraso de inicialização é presumido.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// device.hold_reset(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn hold_reset(&mut self, held: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_chip_hold_reset` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_chip_hold_reset(self.inner, held) };
    }

    /// Limita as leituras de estado por espera do HPI; não é uma duração em microssegundos.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// device.set_poll_budget(core::num::NonZeroUsize::new(4096).ok_or(Error::OutOfRange)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_poll_budget(&mut self, polls: core::num::NonZeroUsize) {
        self.inner.poll_budget = polls.get();
    }

    /// Habilita qualquer uma das duas entradas de interrupção da ponte por booleanos.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// device.interrupt_mask(false, false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn interrupt_mask(&mut self, interrupt0: bool, interrupt1: bool) {
        let mask = u8::from(interrupt0) | (u8::from(interrupt1) << 1);

        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_irq_mask` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_irq_mask(self.inner, mask) };
    }

    /// Define os campos de preparação, pulso e recuperação em ciclos da FPGA; os valores vêm
    /// dos requisitos de temporização do chip.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// device.set_timing(1, 2, 1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_timing(&mut self, setup: u8, pulse: u8, recovery: u8) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_usb_set_timing` só acessa o MMIO desse handle.
        unsafe { sys::rv32_usb_set_timing(self.inner, setup, pulse, recovery) };
    }

    /// Lê uma porta HPI tipada, com polling de ocupado limitado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Timeout`] se o orçamento de polling esgotar e
    /// [`Error::Hardware`] para qualquer outra falha da ponte.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// use insper_riscv_usb::Port;
    /// let _result = device.port_read(Port::Status);
    /// # Ok(())
    /// # }
    /// ```
    pub fn port_read(&mut self, port: Port) -> Result<u16, Error> {
        let mut value = 0;

        // SAFETY: `&mut value` é um ponteiro de saída válido e exclusivo durante a chamada; o handle
        // `self.inner` foi validado em `instance` e `port.raw()` é uma porta do enum.
        completed(unsafe { sys::rv32_usb_port_read(self.inner, port.raw(), &mut value) })?;

        Ok(value)
    }

    /// Escreve uma porta HPI tipada, com polling de ocupado limitado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Timeout`] se o orçamento de polling esgotar e
    /// [`Error::Hardware`] para qualquer outra falha da ponte.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// use insper_riscv_usb::Port;
    /// let _result = device.port_write(Port::Address, 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn port_write(&mut self, port: Port, value: u16) -> Result<(), Error> {
        // SAFETY: o handle `self.inner` foi validado em `instance`, `port.raw()` é uma porta do enum e o
        // valor é passado por cópia.
        completed(unsafe { sys::rv32_usb_port_write(self.inner, port.raw(), value) })
    }

    /// Acessa as palavras do chip por índice numerado; confere a faixa inteira antes de qualquer
    /// transferência.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// use insper_riscv_usb::{ChipWord, Port};
    /// let mut words = [0; 4];
    /// let _result = device.read_words(ChipWord::new(0)?, &mut words);
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_words(&mut self, first: ChipWord, words: &mut [u16]) -> Result<(), Error> {
        if words.len() > 32768 - first.0 as usize {
            return Err(Error::OutOfRange);
        }

        if words.is_empty() {
            return Ok(());
        }

        // SAFETY: `words` é um empréstimo exclusivo, então `as_mut_ptr` é válido para
        // `words.len()` palavras, e a faixa a partir de `first` foi conferida contra as
        // 32768 palavras do chip; o handle `self.inner` foi validado em `instance`.
        completed(unsafe {
            sys::rv32_usb_hpi_read_words(self.inner, first.0 * 2, words.as_mut_ptr(), words.len())
        })
    }

    /// Acessa as palavras do chip por índice numerado; confere a faixa inteira antes de qualquer
    /// transferência.
    ///
    /// ```no_run
    /// use insper_riscv_usb::{Usb, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Usb::new()?;
    /// use insper_riscv_usb::{ChipWord, Port};
    /// let words = [0; 4];
    /// let _result = device.write_words(ChipWord::new(0)?, &words);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write_words(&mut self, first: ChipWord, words: &[u16]) -> Result<(), Error> {
        if words.len() > 32768 - first.0 as usize {
            return Err(Error::OutOfRange);
        }

        if words.is_empty() {
            return Ok(());
        }

        // SAFETY: `words` é um empréstimo válido, então `as_ptr` é legível por `words.len()`
        // palavras, e a faixa a partir de `first` foi conferida contra as 32768 palavras do
        // chip; o handle `self.inner` foi validado em `instance`.
        completed(unsafe {
            sys::rv32_usb_hpi_write_words(self.inner, first.0 * 2, words.as_ptr(), words.len())
        })
    }
}

/// As quatro portas físicas do HPI, não deslocamentos de registradores do SoC.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Port {
    /// Porta de dados do HPI.
    Data,
    /// Porta de caixa de correio (mailbox) do HPI.
    Mailbox,
    /// Porta de endereço do HPI.
    Address,
    /// Porta de estado do HPI.
    Status,
}

impl Port {
    fn raw(self) -> sys::Rv32UsbPort {
        match self {
            Self::Data => sys::RV32_USB_PORT_DATA,
            Self::Mailbox => sys::RV32_USB_PORT_MAILBOX,
            Self::Address => sys::RV32_USB_PORT_ADDRESS,
            Self::Status => sys::RV32_USB_PORT_STATUS,
        }
    }
}

/// Uma palavra lógica de 16 bits da memória do chip, que esconde a conversão para endereço de
/// byte.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ChipWord(u16);

impl ChipWord {
    /// Valida um número de palavra; um endereço de byte ímpar não pode ser representado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice não couber nas 32768 palavras do chip.
    ///
    /// ```
    /// use insper_riscv_usb::ChipWord;
    /// assert!(ChipWord::new(32767).is_ok());
    /// assert!(ChipWord::new(32768).is_err());
    /// ```
    pub const fn new(index: usize) -> Result<Self, Error> {
        if index < 32768 {
            Ok(Self(index as u16))
        } else {
            Err(Error::OutOfRange)
        }
    }
}

fn completed(result: sys::Rv32UsbErr) -> Result<(), Error> {
    match result {
        sys::RV32_USB_OK => Ok(()),
        sys::RV32_USB_E_BUSY_TIMEOUT | sys::RV32_USB_E_MAILBOX_TIMEOUT => Err(Error::Timeout),
        _ => Err(Error::Hardware),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Usb::instance_count();

        if count == 0 {
            assert!(matches!(Usb::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Usb::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Usb::instance(usize::MAX), Err(Error::Unavailable)));
    }
}
