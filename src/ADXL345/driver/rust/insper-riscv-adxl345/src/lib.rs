//! Acelerômetro ADXL345 escolhido pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_adxl345_sys as sys;

/// Erros devolvidos pelas operações do driver.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe nesta plataforma.
    Unavailable,
    /// A operação não é suportada por esta variante de hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar a operação.
    WouldBlock,
    /// O orçamento limitado de consultas (polling) se esgotou.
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

/// Instância do acelerômetro ADXL345, associada a um endereço MMIO da plataforma.
///
/// O tipo não é `Send` nem `Sync`, pois o acesso aos registradores não é sincronizado.
#[derive(Debug)]
pub struct Adxl345 {
    inner: sys::Rv32Adxl345,
    _single_thread: PhantomData<*mut ()>,
}

impl Adxl345 {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver nenhuma instância.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _device = Adxl345::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma pelo índice (começando em zero), nunca por endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se o índice não existir na plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _device = Adxl345::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C apenas consulta a tabela de instâncias da plataforma e
        // devolve um handle com base nula quando o índice não existe; não acessa MMIO.
        let inner = unsafe { sys::rv32_adxl345_new(index) };

        // SAFETY: `inner` acabou de ser produzido pelo construtor em C e é passado por
        // valor; a validação só inspeciona o handle, sem acessar MMIO.
        if !unsafe { sys::rv32_adxl345_valid(inner) } {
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
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _count = Adxl345::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C só devolve o tamanho da tabela constante de instâncias.
        unsafe { sys::rv32_adxl345_instance_count() }
    }

    /// Lê a amostra bruta do eixo X, com sinal; a escala depende da faixa e da resolução.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _value = device.x();
    /// # Ok(())
    /// # }
    /// ```
    pub fn x(&mut self) -> i32 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_adxl345_x(self.inner) }
    }

    /// Lê a amostra bruta do eixo Y, com sinal; a escala depende da faixa e da resolução.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _value = device.y();
    /// # Ok(())
    /// # }
    /// ```
    pub fn y(&mut self) -> i32 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_adxl345_y(self.inner) }
    }

    /// Lê a amostra bruta do eixo Z, com sinal; a escala depende da faixa e da resolução.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _value = device.z();
    /// # Ok(())
    /// # }
    /// ```
    pub fn z(&mut self) -> i32 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_adxl345_z(self.inner) }
    }

    /// Informa se há uma transação ativa ou pendente.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_adxl345_busy(self.inner) }
    }

    /// Informa se chegou uma amostra nova desde a última confirmação.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _state = device.sample_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn sample_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_adxl345_sample_ready(self.inner) }
    }

    /// Informa se alguma amostra já chegou desde o reset.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _state = device.valid_sample();
    /// # Ok(())
    /// # }
    /// ```
    pub fn valid_sample(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_adxl345_valid_sample(self.inner) }
    }

    /// Informa se a configuração do dispositivo terminou.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _state = device.configured();
    /// # Ok(())
    /// # }
    /// ```
    pub fn configured(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_adxl345_configured(self.inner) }
    }

    /// Limpa os sinalizadores SAMPLE e de NACK/arbitragem do I2C, sem ler-modificar-escrever.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede que outra
        // referência escreva no mesmo registrador durante a chamada.
        unsafe { sys::rv32_adxl345_clear_events(self.inner) };
    }

    /// Habilita a configuração e a amostragem automáticas do dispositivo.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_adxl345_enable(self.inner, enabled) };
    }

    /// Habilita as interrupções de amostra disponível.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.enable_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_adxl345_enable_interrupt(self.inner, enabled) };
    }

    /// Seleciona a operação em resolução total na próxima configuração.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.full_resolution(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn full_resolution(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_adxl345_full_resolution(self.inner, enabled) };
    }

    /// Usa a linha externa de dado pronto em vez da amostragem periódica.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.interrupt_triggered(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn interrupt_triggered(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_adxl345_interrupt_triggered(self.inner, enabled) };
    }

    /// Lê o identificador devolvido pelo chip.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// let _value = device.device_id();
    /// # Ok(())
    /// # }
    /// ```
    pub fn device_id(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_adxl345_device_id(self.inner) }
    }

    /// Define o divisor do relógio serial; o hardware I2C limita valores abaixo de dois.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.set_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_adxl345_set_divider(self.inner, value) };
    }

    /// Aplica um valor de configuração do acelerômetro já validado.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.set_range(insper_riscv_adxl345::Range::new(0)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_range(&mut self, value: Range) {
        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso
        // concorrente e `value` já foi validado dentro da faixa aceita pelo hardware.
        unsafe { sys::rv32_adxl345_set_range(self.inner, value.value()) };
    }

    /// Aplica um valor de configuração do acelerômetro já validado.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.set_rate(insper_riscv_adxl345::Rate::new(0)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_rate(&mut self, value: Rate) {
        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso
        // concorrente e `value` já foi validado dentro da faixa aceita pelo hardware.
        unsafe { sys::rv32_adxl345_set_rate(self.inner, value.value()) };
    }

    /// Aplica um valor de configuração do acelerômetro já validado.
    ///
    /// ```no_run
    /// use insper_riscv_adxl345::{Adxl345, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adxl345::new()?;
    /// device.set_period(insper_riscv_adxl345::Period::new(1)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_period(&mut self, value: Period) {
        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso
        // concorrente e `value` já foi validado dentro da faixa aceita pelo hardware.
        unsafe { sys::rv32_adxl345_set_period(self.inner, value.value()) };
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_adxl345::Range(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Range(u8);

impl Range {
    /// Valida a faixa inclusiva suportada (0 a 3).
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for maior que 3.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Range::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value <= 3 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico validado.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Range::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_adxl345::Rate(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rate(u8);

impl Rate {
    /// Valida a faixa inclusiva suportada (0 a 15).
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for maior que 15.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Rate::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value <= 15 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico validado.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Rate::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_adxl345::Period(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Period(u32);

impl Period {
    /// Valida a faixa inclusiva suportada (1 a 16777215).
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for zero ou maior que 16777215.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Period::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn new(value: u32) -> Result<Self, Error> {
        if value >= 1 && value <= 16777215 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico validado.
    ///
    /// ```
    /// let value = insper_riscv_adxl345::Period::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok::<(), insper_riscv_adxl345::Error>(())
    /// ```
    pub const fn value(self) -> u32 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Adxl345::instance_count();

        if count == 0 {
            assert!(matches!(Adxl345::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Adxl345::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Adxl345::instance(usize::MAX),
            Err(Error::Unavailable)
        ));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        // Substitui o MMIO por um vetor em memória para observar o registrador lido.
        let mut registers = [0u32; 64];
        // SAFETY: o construtor em C só consulta a tabela da plataforma; com `usize::MAX`
        // devolve um handle nulo, e a base é redirecionada logo abaixo para o vetor.
        let mut inner = unsafe { sys::rv32_adxl345_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: a base aponta para `registers`, alinhada a 4 bytes e viva até o fim do teste.
        assert!(unsafe { sys::rv32_adxl345_valid(inner) });
        let mut device = Adxl345 {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.busy());
        // SAFETY: o índice 3 está dentro do vetor de 64 palavras e o ponteiro é válido
        // para escrita; a escrita volátil imita o registrador de estado do hardware.
        unsafe { registers.as_mut_ptr().add(3).write_volatile(u32::MAX) };
        assert!(device.busy());
        // SAFETY: mesmo ponteiro e índice da escrita anterior, ainda dentro do vetor.
        unsafe { registers.as_mut_ptr().add(3).write_volatile(0) };
        assert!(!device.busy());
    }
}
