//! Captura de TV selecionada pela plataforma; a aplicação não precisa
//! conhecer endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com
//! os demais usuários do periférico.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_tv_sys as sys;

/// Erros que as operações da captura de TV podem devolver.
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

/// Alça de uma instância da captura de TV.
///
/// Não é `Send` nem `Sync`: o acesso aos registradores é de uma única linha de
/// execução.
#[derive(Debug)]
pub struct Tv {
    inner: sys::Rv32Tv,
    _single_thread: PhantomData<*mut ()>,
}

impl Tv {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tem instância 0.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _device = Tv::new()?;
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
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _device = Tv::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: `rv32_tv_new` só consulta a tabela de bases da plataforma e não
        // acessa MMIO; um índice inexistente produz uma alça inválida, que a
        // validação logo abaixo rejeita.
        let inner = unsafe { sys::rv32_tv_new(index) };

        // SAFETY: `inner` é um valor devolvido por `rv32_tv_new` nesta mesma
        // função; `rv32_tv_valid` só inspeciona a base da alça e não acessa MMIO.
        if !unsafe { sys::rv32_tv_valid(inner) } {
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
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _count = Tv::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função só devolve o tamanho da tabela constante da
        // plataforma, sem argumentos e sem acesso a MMIO.
        unsafe { sys::rv32_tv_instance_count() }
    }

    /// Libera o reset do receptor externo e habilita o seu domínio de clock.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio de `instance`, que validou a alça, e
        // `&mut self` garante que nenhuma outra referência a usa agora.
        unsafe { sys::rv32_tv_enable(self.inner, enabled) };
    }

    /// Habilita as interrupções de quadro pronto.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// device.frame_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_tv_frame_interrupt(self.inner, enabled) };
    }

    /// Habilita as interrupções de erro do receptor.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_tv_error_interrupt(self.inner, enabled) };
    }

    /// Informa se há uma captura em andamento.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de controle.
        unsafe { sys::rv32_tv_busy(self.inner) }
    }

    /// Informa se há um quadro completo disponível.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _state = device.ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn ready(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_tv_ready(self.inner) }
    }

    /// Informa se há um erro de captura pendente.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _state = device.has_error();
    /// # Ok(())
    /// # }
    /// ```
    pub fn has_error(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_tv_has_error(self.inner) }
    }

    /// Reconhece as bandeiras de quadro pronto e de erro com escritas W1C.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_tv_clear_events(self.inner) };
    }

    /// Número de quadros completos.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _value = device.frame_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_count(&mut self) -> u32 {
        // SAFETY: alça validada em `instance`; a função apenas lê o contador de
        // quadros.
        unsafe { sys::rv32_tv_frame_count(self.inner) }
    }

    /// Largura do quadro em pixels de TV.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _value = device.width();
    /// # Ok(())
    /// # }
    /// ```
    pub fn width(&mut self) -> u16 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de geometria.
        unsafe { sys::rv32_tv_width(self.inner) }
    }

    /// Altura do quadro em linhas.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _value = device.height();
    /// # Ok(())
    /// # }
    /// ```
    pub fn height(&mut self) -> u16 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de geometria.
        unsafe { sys::rv32_tv_height(self.inner) }
    }

    /// Pede uma captura; receptor desabilitado ou ocupado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o receptor está desabilitado ou
    /// ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _result = device.start();
    /// # Ok(())
    /// # }
    /// ```
    pub fn start(&mut self) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        if unsafe { sys::rv32_tv_start(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Lê a capacidade imutável da memória de quadro, em palavras de 32 bits.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let _words = device.word_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn word_count(&mut self) -> usize {
        // SAFETY: alça validada em `instance`; a função só calcula a capacidade
        // a partir dos registradores de geometria.
        unsafe { sys::rv32_tv_word_count(self.inner) }
    }

    /// Lê um intervalo limitado do quadro com a captura parada, sem inventar
    /// tempo de acomodação.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o intervalo ultrapassa a capacidade do
    /// quadro e [`Error::WouldBlock`] se há captura em andamento.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let mut words = [0; 4];
    /// let _result = device.read_words(0, &mut words);
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_words(&mut self, first: usize, words: &mut [u32]) -> Result<(), Error> {
        let capacity = self.word_count();

        if first > capacity || words.len() > capacity - first {
            return Err(Error::OutOfRange);
        }

        // SAFETY: alça validada em `instance`; `words` é uma fatia exclusiva,
        // então o ponteiro é válido para escrita de `words.len()` palavras, e o
        // intervalo já foi verificado contra a capacidade do quadro.
        if unsafe { sys::rv32_tv_read_words(self.inner, first, words.as_mut_ptr(), words.len()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Define os fatores de decimação em X e em Y, ambos diferentes de zero,
    /// com a captura parada.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o receptor está ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_tv::{Tv, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Tv::new()?;
    /// let one = core::num::NonZeroU8::new(1).ok_or(Error::OutOfRange)?;
    /// device.set_decimation(one, one)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_decimation(
        &mut self,
        x: core::num::NonZeroU8,
        y: core::num::NonZeroU8,
    ) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; `NonZeroU8` garante os fatores
        // diferentes de zero que o driver C exige.
        if unsafe { sys::rv32_tv_set_decimation(self.inner, x.get(), y.get()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Tv::instance_count();

        if count == 0 {
            assert!(matches!(Tv::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Tv::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Tv::instance(usize::MAX), Err(Error::Unavailable)));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: `rv32_tv_new` só consulta a tabela da plataforma e não acessa
        // MMIO; a base é trocada logo abaixo por um vetor local.
        let mut inner = unsafe { sys::rv32_tv_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `rv32_tv_valid` só inspeciona a base da alça, que aponta para o
        // vetor local alinhado.
        assert!(unsafe { sys::rv32_tv_valid(inner) });
        let mut device = Tv {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.busy());
        // SAFETY: o índice 1 está dentro do vetor de 64 palavras, que vive até o
        // fim do teste e não é referenciado por outra referência mutável.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.busy());
        // SAFETY: mesmo vetor e mesmo índice válido da escrita anterior.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.busy());
    }
}
