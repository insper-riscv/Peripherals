//! Periférico selecionado pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e os outros usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_mouse_sys as sys;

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

/// Uma instância do mouse PS/2 selecionada pela plataforma.
/// Não é Send nem Sync: a configuração exige serialização com as interrupções.
#[derive(Debug)]
pub struct Mouse {
    inner: sys::Rv32Mouse,
    _single_thread: PhantomData<*mut ()>,
}

impl Mouse {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o periférico.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _device = Mouse::new()?;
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
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _device = Mouse::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: o construtor C só valida o índice contra o mapa de plataforma e nunca
        // acessa o MMIO; um índice inválido resulta num handle inválido, rejeitado abaixo.
        let inner = unsafe { sys::rv32_mouse_new(index) };

        // SAFETY: `inner` acabou de sair do construtor C e a função apenas inspeciona
        // os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_mouse_valid(inner) } {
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
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _count = Mouse::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve a quantidade de instâncias do mapa de
        // plataforma, sem argumentos e sem acessar o MMIO.
        unsafe { sys::rv32_mouse_instance_count() }
    }

    /// Lê o estado do mouse uma vez; limpa as flags NEW, OVERFLOW e ERROR.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _value = device.read_status_clear();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_status_clear(&mut self) -> Status {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_read_status_clear` só acessa o MMIO desse handle.
        Status::new(unsafe { sys::rv32_mouse_read_status_clear(self.inner) })
    }

    /// Consome o deslocamento X acumulado, com sinal.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _value = device.take_dx();
    /// # Ok(())
    /// # }
    /// ```
    pub fn take_dx(&mut self) -> i32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_take_dx` só acessa o MMIO desse handle.
        unsafe { sys::rv32_mouse_take_dx(self.inner) }
    }

    /// Consome o deslocamento Y acumulado, com sinal.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _value = device.take_dy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn take_dy(&mut self) -> i32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_take_dy` só acessa o MMIO desse handle.
        unsafe { sys::rv32_mouse_take_dy(self.inner) }
    }

    /// Lê os bits dos botões esquerdo, direito e do meio sem limpar o movimento.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// let _value = device.buttons();
    /// # Ok(())
    /// # }
    /// ```
    pub fn buttons(&mut self) -> u8 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_buttons` só acessa o MMIO desse handle.
        unsafe { sys::rv32_mouse_buttons(self.inner) }
    }

    /// Habilita ou desabilita as interrupções de novo pacote; ler o estado limpa a causa.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// device.enable_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_enable_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_mouse_enable_interrupt(self.inner, enabled) };
    }

    /// Reinicia a inicialização preservando a habilitação de interrupção.
    ///
    /// ```no_run
    /// use insper_riscv_mouse::{Mouse, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Mouse::new()?;
    /// device.reinitialize();
    /// # Ok(())
    /// # }
    /// ```
    pub fn reinitialize(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_mouse_reinitialize` só acessa o MMIO desse handle.
        unsafe { sys::rv32_mouse_reinitialize(self.inner) };
    }
}

/// Um instantâneo dos eventos do mouse; lê-lo nunca limpa o hardware uma segunda vez.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Status(u32);

impl Status {
    fn new(value: u32) -> Self {
        Self(value)
    }

    /// Consulta a flag new_packet capturada por uma leitura do registrador de estado.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_mouse::Error> {
    /// let mut mouse = insper_riscv_mouse::Mouse::new()?;
    /// let _flag = mouse.read_status_clear().new_packet();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn new_packet(self) -> bool {
        self.0 & (1 << 0) != 0
    }

    /// Consulta a flag overflowed capturada por uma leitura do registrador de estado.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_mouse::Error> {
    /// let mut mouse = insper_riscv_mouse::Mouse::new()?;
    /// let _flag = mouse.read_status_clear().overflowed();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn overflowed(self) -> bool {
        self.0 & (1 << 1) != 0
    }

    /// Consulta a flag de erro capturada por uma leitura do registrador de estado.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_mouse::Error> {
    /// let mut mouse = insper_riscv_mouse::Mouse::new()?;
    /// let _flag = mouse.read_status_clear().error();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn error(self) -> bool {
        self.0 & (1 << 2) != 0
    }

    /// Consulta a flag streaming capturada por uma leitura do registrador de estado.
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_mouse::Error> {
    /// let mut mouse = insper_riscv_mouse::Mouse::new()?;
    /// let _flag = mouse.read_status_clear().streaming();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn streaming(self) -> bool {
        self.0 & (1 << 3) != 0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Mouse::instance_count();

        if count == 0 {
            assert!(matches!(Mouse::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Mouse::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Mouse::instance(usize::MAX),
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
        // SAFETY: o construtor C só valida o índice e nunca acessa o MMIO; `usize::MAX`
        // é inválido de propósito e a base é trocada abaixo pelo vetor local.
        let mut inner = unsafe { sys::rv32_mouse_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `inner` é um handle local cuja base aponta para o vetor `registers`,
        // vivo durante todo o teste; a função apenas inspeciona os campos do handle.
        assert!(unsafe { sys::rv32_mouse_valid(inner) });
        let mut device = Mouse {
            inner,
            _single_thread: PhantomData,
        };
        assert_eq!(device.buttons(), 0);
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(3).write_volatile(u32::MAX) };
        assert_eq!(device.buttons(), 7);
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(3).write_volatile(0) };
        assert_eq!(device.buttons(), 0);
    }
}
