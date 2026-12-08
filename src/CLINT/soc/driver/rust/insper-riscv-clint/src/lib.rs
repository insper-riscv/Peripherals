//! CLINT selecionado pela plataforma. Sem heap, endereços brutos nem deslocamentos de registrador.
//!
//! Os handles não são `Send` nem `Sync`. A configuração, incluindo os tratadores de
//! interrupção, deve ser serializada por quem usa o crate.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_clint_sys as sys;

/// Erros devolvidos pelo driver do CLINT.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe na plataforma ou no perfil selecionado.
    Unavailable,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unavailable => "Peripheral unavailable on this platform/profile.",
        })
    }
}
impl core::error::Error for Error {}

/// Handle do CLINT da plataforma, com o temporizador e a interrupção de software.
#[derive(Debug)]
pub struct Clint {
    /// Handle C validado pelo construtor.
    inner: sys::Rv32Clint,
    /// Marca o tipo como não `Send` nem `Sync`, pois o hardware é único.
    _single_thread: PhantomData<*mut ()>,
}

impl Clint {
    /// Constrói o handle com os metadados de plataforma gerados; não reinicia o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando o CLINT não existe na plataforma ou no perfil.
    ///
    /// ```no_run
    /// use insper_riscv_clint::{Clint, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut clint = Clint::new()?;
    /// let available = Clint::new();
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função C só lê os metadados de plataforma gerados em tempo de compilação
        // e devolve um handle por valor, sem ponteiros que o chamador precise manter válidos.
        let inner = unsafe { sys::rv32_clint_platform_new() };
        // SAFETY: `inner` acabou de ser produzido por `rv32_clint_platform_new`, que é o handle
        // que `rv32_clint_valid` espera inspecionar.
        if !unsafe { sys::rv32_clint_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }
    /// Lê um tempo coerente de 64 bits pela sequência RV32 alto/baixo/alto.
    ///
    /// ```no_run
    /// use insper_riscv_clint::{Clint, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut clint = Clint::new()?;
    /// let ticks = clint.time();
    /// # Ok(())
    /// # }
    /// ```
    pub fn time(&mut self) -> u64 {
        // SAFETY: `self.inner` veio do construtor validado e o empréstimo `&mut self`
        // impede acessos concorrentes aos registradores `mtime` por este handle.
        unsafe { sys::rv32_clint_time(self.inner) }
    }
    /// Atualiza o prazo do temporizador sem gerar interrupções espúrias transitórias no RV32.
    ///
    /// ```no_run
    /// use insper_riscv_clint::{Clint, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut clint = Clint::new()?;
    /// clint.set_deadline(u64::MAX);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_deadline(&mut self, ticks: u64) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // nos registradores `mtimecmp` feita por este handle.
        unsafe { sys::rv32_clint_set_deadline(self.inner, ticks) };
    }
    /// Ativa ou limpa a fonte de interrupção de software.
    ///
    /// ```no_run
    /// use insper_riscv_clint::{Clint, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut clint = Clint::new()?;
    /// clint.set_software_interrupt(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_software_interrupt(&mut self, pending: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // no registrador `msip` feita por este handle.
        unsafe { sys::rv32_clint_software_irq(self.inner, pending) };
    }
    /// Lê o estado da fonte de interrupção de software.
    ///
    /// ```no_run
    /// use insper_riscv_clint::{Clint, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut clint = Clint::new()?;
    /// let pending = clint.software_interrupt_pending();
    /// # Ok(())
    /// # }
    /// ```
    pub fn software_interrupt_pending(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a leitura
        // do registrador `msip` feita por este handle.
        unsafe { sys::rv32_clint_software_irq_pending(self.inner) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unconfigured_factory_is_safe() {
        assert!(matches!(Clint::new(), Err(Error::Unavailable)));
    }

    #[test]
    fn ffi_registers_boundaries_and_side_effect_contracts() {
        extern crate std;
        let mut words = std::vec![0_u32; 0xc000 / 4];
        let mut clint = Clint {
            // SAFETY: `words` cobre os 0xc000 bytes do bloco do CLINT, está alinhado a 4 bytes
            // e vive mais que `clint`, que só o acessa até o fim do teste.
            inner: unsafe { sys::rv32_clint_new(words.as_mut_ptr() as usize) },
            _single_thread: PhantomData,
        };
        words[0xbff8 / 4] = 0x12345678;
        words[0xbffc / 4] = 0xabcdef01;
        assert_eq!(clint.time(), 0xabcdef0112345678);
        clint.set_deadline(0x9876543212345678);
        assert_eq!(words[0x4000 / 4], 0x12345678);
        assert_eq!(words[0x4004 / 4], 0x98765432);
        clint.set_software_interrupt(true);
        assert!(clint.software_interrupt_pending());
        clint.set_software_interrupt(false);
        assert!(!clint.software_interrupt_pending());
    }
}
