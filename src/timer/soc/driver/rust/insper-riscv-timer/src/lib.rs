//! TIMER selecionado pela plataforma. Sem heap, endereços brutos nem deslocamentos de registrador.
//!
//! Os handles não são `Send` nem `Sync`. A configuração, incluindo os tratadores de
//! interrupção, deve ser serializada por quem usa o crate.
#![no_std]

use core::{fmt, marker::PhantomData, num::NonZeroU32};
use insper_riscv_timer_sys as sys;

/// Erros devolvidos pelo driver do TIMER.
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

/// Handle do TIMER da plataforma, com contador, modo único e saída PWM.
#[derive(Debug)]
pub struct Timer {
    /// Handle C validado pelo construtor.
    inner: sys::Rv32Timer,
    /// Marca o tipo como não `Send` nem `Sync`, pois o hardware é único.
    _single_thread: PhantomData<*mut ()>,
}

impl Timer {
    /// Constrói o handle com os metadados de plataforma gerados; não reinicia o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando o TIMER não existe na plataforma ou no perfil.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// let available = Timer::new();
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função C só lê os metadados de plataforma gerados em tempo de compilação
        // e devolve um handle por valor, sem ponteiros que o chamador precise manter válidos.
        let inner = unsafe { sys::rv32_timer_platform_new() };
        // SAFETY: `inner` acabou de ser produzido por `rv32_timer_platform_new`, que é o handle
        // que `rv32_timer_valid` espera inspecionar.
        if !unsafe { sys::rv32_timer_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }
    /// Inicia a contagem.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.start();
    /// # Ok(())
    /// # }
    /// ```
    pub fn start(&mut self) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_timer_start(self.inner) };
    }
    /// Para a contagem.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.stop();
    /// # Ok(())
    /// # }
    /// ```
    pub fn stop(&mut self) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_timer_stop(self.inner) };
    }
    /// Seleciona o modo de disparo único.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.one_shot(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn one_shot(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_timer_one_shot(self.inner, enabled) };
    }
    /// Habilita a geração do evento de estouro; o roteamento até a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.enable_interrupt(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_timer_irq_enable(self.inner, enabled) };
    }
    /// Habilita a saída PWM do hardware.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.enable_pwm(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_pwm(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_timer_pwm_enable(self.inner, enabled) };
    }
    /// Define o valor de topo do contador.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.set_top(100);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_top(&mut self, ticks: u32) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // escrita no registrador de topo feita por este handle.
        unsafe { sys::rv32_timer_set_top(self.inner, ticks) };
    }
    /// Define o valor de comparação do ciclo de trabalho do PWM.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.set_duty(25);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_duty(&mut self, ticks: u32) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // escrita no registrador de comparação feita por este handle.
        unsafe { sys::rv32_timer_set_duty(self.inner, ticks) };
    }
    /// Define quantos ciclos de clock formam um tick do temporizador. O tipo exclui o zero.
    ///
    /// ```compile_fail
    /// # fn example() -> Result<(), insper_riscv_timer::Error> {
    /// let mut timer = insper_riscv_timer::Timer::new()?;
    /// timer.set_divider(0);
    /// # Ok(())
    /// # }
    /// ```
    /// ```no_run
    /// use core::num::NonZeroU32;
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// // 1 + 3 = 4, construído sem `unwrap`.
    /// timer.set_divider(NonZeroU32::MIN.saturating_add(3));
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, cycles: NonZeroU32) {
        // SAFETY: `self.inner` veio do construtor validado e `NonZeroU32` garante que o
        // divisor passado ao C nunca é zero; `&mut self` serializa a escrita no registrador.
        unsafe { sys::rv32_timer_set_divider(self.inner, cycles.get()) };
    }
    /// Carrega o contador.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.load(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn load(&mut self, ticks: u32) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // escrita no registrador do contador feita por este handle.
        unsafe { sys::rv32_timer_load(self.inner, ticks) };
    }
    /// Reinicia o estado do contador do temporizador.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// timer.reset();
    /// # Ok(())
    /// # }
    /// ```
    pub fn reset(&mut self) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // escrita no registrador de reinício feita por este handle.
        unsafe { sys::rv32_timer_reset(self.inner) };
    }
    /// Lê a contagem atual.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// let ticks = timer.count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn count(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // leitura do registrador do contador feita por este handle.
        unsafe { sys::rv32_timer_count(self.inner) }
    }
    /// Lê o evento de estouro pendente e o limpa por escrita W1C.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// let overflow = timer.take_overflow();
    /// # Ok(())
    /// # }
    /// ```
    pub fn take_overflow(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // leitura com limpeza do registrador de estouro feita por este handle.
        unsafe { sys::rv32_timer_overflow_read_clear(self.inner) }
    }
    /// Lê o nível da saída PWM.
    ///
    /// ```no_run
    /// use insper_riscv_timer::{Timer, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut timer = Timer::new()?;
    /// let high = timer.pwm_high();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pwm_high(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // leitura do registrador de nível do PWM feita por este handle.
        unsafe { sys::rv32_timer_pwm_read(self.inner) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unconfigured_factory_is_safe() {
        assert!(matches!(Timer::new(), Err(Error::Unavailable)));
    }

    #[test]
    fn ffi_registers_boundaries_and_side_effect_contracts() {
        let mut words = [0_u32; 8];
        let mut timer = Timer {
            // SAFETY: `words` tem os 8 registradores de 32 bits do TIMER, alinhados a 4 bytes,
            // e vive mais que `timer`, que só o acessa até o fim do teste.
            inner: unsafe { sys::rv32_timer_new(words.as_mut_ptr() as usize) },
            _single_thread: PhantomData,
        };
        timer.start();
        timer.one_shot(true);
        timer.enable_pwm(true);
        timer.enable_interrupt(true);
        assert_eq!(words[0], 15);
        timer.stop();
        assert_eq!(words[0], 14);
        assert!(NonZeroU32::new(0).is_none());
        timer.set_divider(NonZeroU32::new(4).unwrap());
        assert_eq!(words[7], 3);
        timer.set_top(100);
        timer.set_duty(25);
        timer.load(7);
        assert_eq!(timer.count(), 7);
        assert_eq!(words[3], 100);
        assert_eq!(words[4], 25);
        words[5] = 1;
        words[6] = 1;
        assert!(timer.take_overflow());
        assert!(timer.pwm_high());
        assert_eq!(words[5], 1);
        assert_eq!(words[6], 1);
        timer.reset();
        assert_eq!(words[2], 0);
    }
}
