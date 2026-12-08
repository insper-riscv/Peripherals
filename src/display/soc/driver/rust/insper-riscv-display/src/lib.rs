//! Dígitos do display validados. Índices de hardware e valores hexadecimais são conferidos uma
//! única vez.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_display_sys as sys;

/// Erro das operações do display.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// A plataforma não possui o display.
    Unavailable,
    /// O índice do dígito está fora dos limites do display.
    InvalidDigit,
    /// O valor não é um dígito hexadecimal, isto é, não está entre 0 e 15.
    InvalidValue,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unavailable => "Display unavailable on this platform.",
            Self::InvalidDigit => "Digit index out of bounds.",
            Self::InvalidValue => "Hexadecimal digits are between 0 and 15.",
        })
    }
}

impl core::error::Error for Error {}

/// Valor hexadecimal cuja representação privada está sempre em 0..=15.
///
/// ```compile_fail
/// let invalid = insper_riscv_display::HexDigit(16);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct HexDigit(u8);

impl HexDigit {
    /// Valida um valor externo antes de usá-lo na escrita de um dígito.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidValue`] se o valor for maior que 15.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let value = HexDigit::new(10)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(value: u8) -> Result<Self, Error> {
        if value > 15 {
            return Err(Error::InvalidValue);
        }
        Ok(Self(value))
    }

    /// Devolve o valor hexadecimal já validado.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let value = HexDigit::new(10)?;
    /// assert_eq!(value.value(), 10);
    /// # Ok(())
    /// # }
    /// ```
    pub fn value(self) -> u8 {
        self.0
    }
}

/// Display escolhido pelos metadados gerados da plataforma. Não é `Send` nem `Sync`.
#[derive(Debug)]
pub struct Display {
    /// Descritor validado pelo construtor, usado em toda chamada ao driver em C.
    inner: sys::Rv32Display,
    /// Marcador que torna o handle `!Send` e `!Sync`.
    _single_thread: PhantomData<*mut ()>,
}

impl Display {
    /// Valida os metadados gerados da plataforma sem acessar o MMIO.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o display.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let display = Display::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função em C só lê os metadados constantes da plataforma e devolve um
        // descritor por valor, sem acessar ponteiros do chamador nem o MMIO.
        let inner = unsafe { sys::rv32_display_platform_new() };
        // SAFETY: `inner` acabou de ser produzido por `rv32_display_platform_new` e é só lido.
        if !unsafe { sys::rv32_display_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Devolve a largura do hardware, em dígitos, vinda dos metadados gerados.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let display = Display::new()?;
    /// let count = display.digit_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn digit_count(&self) -> usize {
        self.inner.digit_count
    }

    /// Valida um índice e empresta o display de forma exclusiva até o dígito ser liberado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidDigit`] se o índice não existir no display.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// let mut digit = display.digit(0)?;
    /// digit.write(HexDigit::new(10)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn digit(&mut self, index: usize) -> Result<Digit<'_>, Error> {
        Digit::new(self, index)
    }

    /// Escreve a palavra lógica completa do display.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// display.write(0x123456);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, value: u32) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso ao registrador do display.
        unsafe { sys::rv32_display_write(self.inner, value) };
    }

    /// Lê a palavra lógica completa do display.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// let word = display.read();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read(&self) -> u32 {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor, e a leitura do
        // registrador não altera o estado do hardware.
        unsafe { sys::rv32_display_read(self.inner) }
    }
}

/// Dígito válido atrelado ao display que validou seu índice.
///
/// ```compile_fail
/// use insper_riscv_display::Display;
/// # fn example() -> Result<(), insper_riscv_display::Error> {
/// let digit = {
///     let mut display = Display::new()?;
///     display.digit(0)?
/// };
/// let value = digit.read();
/// # Ok(())
/// # }
/// ```
#[derive(Debug)]
pub struct Digit<'a> {
    /// Display emprestado de forma exclusiva enquanto o dígito existir.
    display: &'a mut Display,
    /// Índice já conferido contra a largura do display.
    index: usize,
}

impl<'a> Digit<'a> {
    /// Constrói um dígito validado. Zero é o dígito menos significativo.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidDigit`] se o índice não existir no display.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// let digit = insper_riscv_display::Digit::new(&mut display, 0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(display: &'a mut Display, index: usize) -> Result<Self, Error> {
        if index >= display.digit_count() {
            return Err(Error::InvalidDigit);
        }
        Ok(Self { display, index })
    }

    /// Devolve o índice já validado.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// assert_eq!(display.digit(0)?.index(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn index(&self) -> usize {
        self.index
    }

    /// Escreve um dígito válido; nem o índice nem o valor podem ser inválidos.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// let mut digit = display.digit(0)?;
    /// digit.write(HexDigit::new(10)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, value: HexDigit) {
        // SAFETY: o descritor em `self.display.inner` foi validado no construtor, `self.index`
        // foi conferido contra `digit_count` em `new` e `value.0` está em 0..=15 por `HexDigit`.
        unsafe { sys::rv32_display_write_digit(self.display.inner, self.index, value.0) };
    }

    /// Lê um valor hexadecimal; o campo do hardware tem exatamente quatro bits.
    ///
    /// ```no_run
    /// use insper_riscv_display::{Display, Error, HexDigit};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Display::new()?;
    /// let value = display.digit(0)?.read();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read(&self) -> HexDigit {
        let mut value = 0;
        // SAFETY: o descritor em `self.display.inner` foi validado no construtor, `self.index`
        // foi conferido em `new` e `&mut value` é um ponteiro de saída válido durante a chamada.
        unsafe { sys::rv32_display_read_digit(self.display.inner, self.index, &mut value) };
        HexDigit(value)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn constructor_rejects_absent_hardware_and_invalid_values() {
        assert!(matches!(Display::new(), Err(Error::Unavailable)));
        assert_eq!(HexDigit::new(16), Err(Error::InvalidValue));
        assert_eq!(HexDigit::new(u8::MAX), Err(Error::InvalidValue));
    }

    #[test]
    fn validated_digit_access_preserves_other_digits() {
        let mut words = [0_u32; 1];
        let mut display = Display {
            // SAFETY: `words` tem uma palavra, suficiente para o registrador do display, e vive
            // até o fim do teste, depois de todos os usos do descritor.
            inner: unsafe { sys::rv32_display_new(words.as_mut_ptr() as usize, 6) },
            _single_thread: PhantomData,
        };
        display.write(0xff123456);
        assert_eq!(display.read(), 0x123456);
        assert_eq!(display.digit_count(), 6);
        assert!(matches!(display.digit(6), Err(Error::InvalidDigit)));
        assert!(matches!(
            display.digit(usize::MAX),
            Err(Error::InvalidDigit)
        ));
        {
            let mut digit = display.digit(0).unwrap();
            assert_eq!(digit.index(), 0);
            digit.write(HexDigit::new(10).unwrap());
            assert_eq!(digit.read().value(), 10);
            digit.write(HexDigit::new(15).unwrap());
            assert_eq!(digit.read().value(), 15);
        }
        assert_eq!(words[0], 0x12345f);
    }
}
