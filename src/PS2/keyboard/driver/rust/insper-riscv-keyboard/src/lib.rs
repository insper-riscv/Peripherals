//! Teclado PS/2 selecionado pela plataforma; a aplicação não precisa conhecer
//! endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com
//! os demais usuários do periférico.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_keyboard_sys as sys;

/// Erros que as operações do teclado podem devolver.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe nesta plataforma.
    Unavailable,
    /// A variante de hardware não suporta a operação.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar a operação.
    WouldBlock,
    /// O orçamento limitado de consultas esgotou.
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

/// Alça de uma instância do teclado PS/2.
///
/// Não é `Send` nem `Sync`: o acesso aos registradores é de uma única linha de
/// execução.
#[derive(Debug)]
pub struct Keyboard {
    inner: sys::Rv32Keyboard,
    _single_thread: PhantomData<*mut ()>,
}

impl Keyboard {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tem instância 0.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _device = Keyboard::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma pelo índice a partir de zero,
    /// nunca por endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se o índice não existe no mapa da
    /// plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _device = Keyboard::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: `rv32_keyboard_new` só consulta a tabela de bases da plataforma
        // e não acessa MMIO; um índice inexistente produz uma alça inválida,
        // que a validação logo abaixo rejeita.
        let inner = unsafe { sys::rv32_keyboard_new(index) };

        // SAFETY: `inner` é um valor devolvido por `rv32_keyboard_new` nesta
        // mesma função; `rv32_keyboard_valid` só inspeciona a base da alça e não
        // acessa MMIO.
        if !unsafe { sys::rv32_keyboard_valid(inner) } {
            return Err(Error::Unavailable);
        }

        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Conta as instâncias geradas a partir do mapa da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _count = Keyboard::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função só devolve o tamanho da tabela constante da
        // plataforma, sem argumentos e sem acesso a MMIO.
        unsafe { sys::rv32_keyboard_instance_count() }
    }

    /// Retira um byte de código de varredura do conjunto 2; `None` indica que
    /// não há byte na fila.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// if let Some(value) = device.try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<u8> {
        let mut value = 0;

        // SAFETY: alça validada em `instance`; `&mut value` é um ponteiro
        // válido e exclusivo para um `u8` local, vivo durante a chamada.
        if unsafe { sys::rv32_keyboard_try_read(self.inner, &mut value) } {
            Some(value)
        } else {
            None
        }
    }

    /// Envia um comando ao teclado somente quando o transmissor está pronto.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o transmissor não está pronto.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _result = device.try_command(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_command(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        if unsafe { sys::rv32_keyboard_try_command(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Bytes de código de varredura na fila.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _value = device.queue_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn queue_level(&mut self) -> u8 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado da fila.
        unsafe { sys::rv32_keyboard_queue_level(self.inner) }
    }

    /// Informa se há um byte de código de varredura disponível.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// let _state = device.ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn ready(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_keyboard_ready(self.inner) }
    }

    /// Habilita as interrupções de recepção de código de varredura.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// device.receive_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_keyboard_receive_interrupt(self.inner, enabled) };
    }

    /// Habilita as interrupções de erro de enquadramento e de estouro.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_keyboard_error_interrupt(self.inner, enabled) };
    }

    /// Limpa somente o estouro de recepção, o erro de recepção e o comando
    /// descartado.
    ///
    /// ```no_run
    /// use insper_riscv_keyboard::{Keyboard, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Keyboard::new()?;
    /// device.clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_errors(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_keyboard_clear_errors(self.inner) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Keyboard::instance_count();

        if count == 0 {
            assert!(matches!(Keyboard::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Keyboard::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Keyboard::instance(usize::MAX),
            Err(Error::Unavailable)
        ));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: `rv32_keyboard_new` só consulta a tabela da plataforma e não
        // acessa MMIO; a base é trocada logo abaixo por um vetor local.
        let mut inner = unsafe { sys::rv32_keyboard_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `rv32_keyboard_valid` só inspeciona a base da alça, que aponta
        // para o vetor local alinhado.
        assert!(unsafe { sys::rv32_keyboard_valid(inner) });
        let mut device = Keyboard {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.ready());
        // SAFETY: o índice 1 está dentro do vetor de 64 palavras, que vive até o
        // fim do teste e não é referenciado por outra referência mutável.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.ready());
        // SAFETY: mesmo vetor e mesmo índice válido da escrita anterior.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.ready());
    }
}
