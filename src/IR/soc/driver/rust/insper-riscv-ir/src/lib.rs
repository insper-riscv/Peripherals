//! Periférico selecionado pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e os outros usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_ir_sys as sys;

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

/// Uma instância do receptor infravermelho NEC selecionada pela plataforma.
/// Não é Send nem Sync: a configuração exige serialização com as interrupções.
#[derive(Debug)]
pub struct Ir {
    inner: sys::Rv32Ir,
    _single_thread: PhantomData<*mut ()>,
}

impl Ir {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o periférico.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _device = Ir::new()?;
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
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _device = Ir::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: o construtor C só valida o índice contra o mapa de plataforma e nunca
        // acessa o MMIO; um índice inválido resulta num handle inválido, rejeitado abaixo.
        let inner = unsafe { sys::rv32_ir_new(index) };

        // SAFETY: `inner` acabou de sair do construtor C e a função apenas inspeciona
        // os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_ir_valid(inner) } {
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
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _count = Ir::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve a quantidade de instâncias do mapa de
        // plataforma, sem argumentos e sem acessar o MMIO.
        unsafe { sys::rv32_ir_instance_count() }
    }

    /// Habilita ou desabilita a recepção sem descartar os quadros pendentes.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_enable` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_enable(self.inner, enabled) };
    }

    /// Habilita as interrupções de quadro disponível.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.frame_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_frame_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_frame_interrupt(self.inner, enabled) };
    }

    /// Habilita as interrupções de quadro malformado e de estouro.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_error_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_error_interrupt(self.inner, enabled) };
    }

    /// Aceita os endereços NEC estendidos de 16 bits.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.extended_addresses(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn extended_addresses(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_extended_addresses` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_extended_addresses(self.inner, enabled) };
    }

    /// Habilita as interrupções de medição bruta de tempo.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.raw_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn raw_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_raw_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_raw_interrupt(self.inner, enabled) };
    }

    /// Descarta os quadros enfileirados sem alterar as habilitações.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.flush();
    /// # Ok(())
    /// # }
    /// ```
    pub fn flush(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_flush` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_flush(self.inner) };
    }

    /// Indica se há um quadro NEC completo na fila.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _state = device.ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn ready(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_ready` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_ready(self.inner) }
    }

    /// Flag FRAME_ERR do STATUS: quadro malformado descartado.
    pub const EVENT_FRAME_ERROR: u32 = 1 << 2;
    /// Flag OVERFLOW do STATUS: quadro válido perdido com a FIFO cheia.
    pub const EVENT_OVERFLOW: u32 = 1 << 3;
    /// Flag RAW_NEW do STATUS: medida bruta nova.
    pub const EVENT_RAW_NEW: u32 = 1 << 5;

    /// Limpa só as flags W1C pedidas em `events` (`EVENT_*` combinados com OU).
    ///
    /// Bits fora das três flags são ignorados, e as flags não pedidas continuam marcadas.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// device.clear_events(Ir::EVENT_FRAME_ERROR | Ir::EVENT_OVERFLOW);
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self, events: u32) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_clear_events` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_clear_events(self.inner, events) };
    }

    /// Retira um quadro NEC empacotado; `None` significa que a FIFO está vazia.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// if let Some(value) = device.try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<Frame> {
        let mut value = 0;

        // SAFETY: `&mut value` é um ponteiro de saída válido e exclusivo durante a chamada; o handle
        // `self.inner` foi validado em `instance`.
        if unsafe { sys::rv32_ir_try_read(self.inner, &mut value) } {
            Some(Frame::new(value))
        } else {
            None
        }
    }

    /// Duração da marca infravermelha mais recente.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _value = device.raw_mark_cycles();
    /// # Ok(())
    /// # }
    /// ```
    pub fn raw_mark_cycles(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_raw_mark_cycles` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_raw_mark_cycles(self.inner) }
    }

    /// Duração do espaço infravermelho mais recente.
    ///
    /// ```no_run
    /// use insper_riscv_ir::{Ir, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ir::new()?;
    /// let _value = device.raw_space_cycles();
    /// # Ok(())
    /// # }
    /// ```
    pub fn raw_space_cycles(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_ir_raw_space_cycles` só acessa o MMIO desse handle.
        unsafe { sys::rv32_ir_raw_space_cycles(self.inner) }
    }
}

/// Um quadro NEC decodificado, devolvido somente quando um registro completo estava na fila.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Frame(u32);

impl Frame {
    fn new(value: u32) -> Self {
        Self(value)
    }

    /// Lê o campo de endereço decodificado sem consumir outro quadro do hardware.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_ir::Error> {
    /// let mut ir = insper_riscv_ir::Ir::new()?;
    /// if let Some(frame) = ir.try_read() {
    ///     let _value = frame.address();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub const fn address(self) -> u16 {
        self.0 as u16
    }

    /// Lê o campo de comando decodificado sem consumir outro quadro do hardware.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_ir::Error> {
    /// let mut ir = insper_riscv_ir::Ir::new()?;
    /// if let Some(frame) = ir.try_read() {
    ///     let _value = frame.command();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub const fn command(self) -> u8 {
        (self.0 >> 16) as u8
    }

    /// Lê o campo de repetição decodificado sem consumir outro quadro do hardware.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_ir::Error> {
    /// let mut ir = insper_riscv_ir::Ir::new()?;
    /// if let Some(frame) = ir.try_read() {
    ///     let _value = frame.repeated();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub const fn repeated(self) -> bool {
        self.0 & (1 << 24) != 0
    }

    /// Lê o campo estendido decodificado sem consumir outro quadro do hardware.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_ir::Error> {
    /// let mut ir = insper_riscv_ir::Ir::new()?;
    /// if let Some(frame) = ir.try_read() {
    ///     let _value = frame.extended();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub const fn extended(self) -> bool {
        self.0 & (1 << 25) != 0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Ir::instance_count();

        if count == 0 {
            assert!(matches!(Ir::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Ir::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Ir::instance(usize::MAX), Err(Error::Unavailable)));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: o construtor C só valida o índice e nunca acessa o MMIO; `usize::MAX`
        // é inválido de propósito e a base é trocada abaixo pelo vetor local.
        let mut inner = unsafe { sys::rv32_ir_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `inner` é um handle local cuja base aponta para o vetor `registers`,
        // vivo durante todo o teste; a função apenas inspeciona os campos do handle.
        assert!(unsafe { sys::rv32_ir_valid(inner) });
        let mut device = Ir {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.ready());
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.ready());
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.ready());
    }
}
