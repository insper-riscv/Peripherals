//! SPI escolhido pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_spi_sys as sys;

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

/// Instância do controlador SPI mestre, associada a um endereço MMIO da plataforma.
///
/// O tipo não é `Send` nem `Sync`, pois o acesso aos registradores não é sincronizado.
#[derive(Debug)]
pub struct Spi {
    inner: sys::Rv32Spi,
    _single_thread: PhantomData<*mut ()>,
}

impl Spi {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver nenhuma instância.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _device = Spi::new()?;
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
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _device = Spi::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C apenas consulta a tabela de instâncias da plataforma e
        // devolve um handle com base nula quando o índice não existe; não acessa MMIO.
        let inner = unsafe { sys::rv32_spi_new(index) };

        // SAFETY: `inner` acabou de ser produzido pelo construtor em C e é passado por
        // valor; a validação só inspeciona o handle, sem acessar MMIO.
        if !unsafe { sys::rv32_spi_valid(inner) } {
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
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _count = Spi::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C só devolve o tamanho da tabela constante de instâncias.
        unsafe { sys::rv32_spi_instance_count() }
    }

    /// Informa se ainda há transferências enfileiradas ou ativas.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_spi_busy(self.inner) }
    }

    /// Informa se a fila de transmissão aceita mais uma palavra.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _state = device.tx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn tx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_spi_tx_ready(self.inner) }
    }

    /// Informa se a fila de recepção contém dados.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _state = device.rx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn rx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_spi_rx_ready(self.inner) }
    }

    /// Devolve a ocupação da fila de recepção.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _value = device.receive_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_level(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_spi_receive_level(self.inner) }
    }

    /// Devolve a ocupação da fila de transmissão.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _value = device.transmit_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmit_level(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_spi_transmit_level(self.inner) }
    }

    /// Retira uma palavra recebida, ou devolve `None` se não houver dados.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// if let Some(value) = device.try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<u32> {
        let mut value = 0;

        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // à fila e `&mut value` é um ponteiro válido e alinhado durante toda a chamada.
        if unsafe { sys::rv32_spi_try_read(self.inner, &mut value) } {
            Some(value)
        } else {
            None
        }
    }

    /// Enfileira uma palavra sem esperar.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila de transmissão estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _result = device.try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_write(&mut self, value: u32) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só enfileira se houver espaço.
        if unsafe { sys::rv32_spi_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Gera o relógio de uma palavra enquanto libera a linha MOSI.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila de transmissão estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// let _result = device.try_listen(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_listen(&mut self, value: u32) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só enfileira se houver espaço.
        if unsafe { sys::rv32_spi_try_listen(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Evento DONE do STATUS: uma palavra terminou com a fila de transmissão vazia.
    pub const EVENT_DONE: u32 = 1 << 5;
    /// Evento RX_OVERRUN do STATUS: uma palavra recebida foi descartada.
    pub const EVENT_RX_OVERRUN: u32 = 1 << 6;
    /// Evento TX_DROPPED do STATUS: uma escrita foi descartada com a fila cheia.
    pub const EVENT_TX_DROPPED: u32 = 1 << 7;

    /// Limpa só os eventos W1C pedidos em `events` (`EVENT_*` combinados com OU).
    ///
    /// Bits fora de DONE, RX_OVERRUN e TX_DROPPED são ignorados, e os eventos não
    /// pedidos continuam marcados.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.clear_events(Spi::EVENT_DONE);
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self, events: u32) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede que outra
        // referência escreva no registrador de eventos durante a chamada.
        unsafe { sys::rv32_spi_clear_events(self.inner, events) };
    }

    /// Define o divisor de meio relógio do hardware.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.set_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_spi_set_divider(self.inner, value) };
    }

    /// Habilita a interrupção de recepção; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.receive_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_spi_receive_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de fila vazia; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.empty_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn empty_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_spi_empty_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de transferência concluída; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.done_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn done_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_spi_done_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de erro; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_spi_error_interrupt(self.inner, enabled) };
    }

    /// Configura modo e largura com o controlador ocioso; preserva a seleção de escravo e as máscaras de IRQ.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se a largura exceder a suportada pela instância e
    /// [`Error::WouldBlock`] se o controlador não estiver ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Spi::new()?;
    /// device.configure(insper_riscv_spi::Mode::new(0)?, insper_riscv_spi::WordBits::new(8)?, false)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure(&mut self, mode: Mode, bits: WordBits, lsb_first: bool) -> Result<(), Error> {
        if u32::from(bits.value()) > self.inner.word_bits {
            return Err(Error::OutOfRange);
        }

        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // e `mode` e `bits` já foram validados; a largura foi checada contra a da instância.
        if unsafe { sys::rv32_spi_configure(self.inner, mode.value(), bits.value(), lsb_first) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_spi::WordBits(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct WordBits(u8);

impl WordBits {
    /// Valida a faixa inclusiva suportada (1 a 32).
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for zero ou maior que 32.
    ///
    /// ```
    /// let value = insper_riscv_spi::WordBits::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok::<(), insper_riscv_spi::Error>(())
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value >= 1 && value <= 32 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico validado.
    ///
    /// ```
    /// let value = insper_riscv_spi::WordBits::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok::<(), insper_riscv_spi::Error>(())
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_spi::Mode(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Mode(u8);

impl Mode {
    /// Valida a faixa inclusiva suportada (0 a 3).
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for maior que 3.
    ///
    /// ```
    /// let value = insper_riscv_spi::Mode::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_spi::Error>(())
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
    /// let value = insper_riscv_spi::Mode::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok::<(), insper_riscv_spi::Error>(())
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Índice de seleção de escravo (chip select) amarrado ao controlador de origem.
pub struct ChipSelect<'a> {
    device: &'a mut Spi,
    index: usize,
}

impl<'a> ChipSelect<'a> {
    /// Valida uma única vez o índice de seleção de escravo.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice não existir no controlador.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, ChipSelect, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut spi = Spi::new()?;
    /// let mut cs = ChipSelect::new(&mut spi, 0)?;
    /// cs.set_asserted(false)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Spi, index: usize) -> Result<Self, Error> {
        if index >= device.inner.select_count as usize {
            return Err(Error::OutOfRange);
        }

        Ok(Self { device, index })
    }

    /// Ativa ou libera esta linha; uma transferência em andamento continua sendo um erro real.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o controlador estiver ocupado com uma transferência.
    ///
    /// ```no_run
    /// use insper_riscv_spi::{Spi, ChipSelect, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut spi = Spi::new()?;
    /// let mut cs = ChipSelect::new(&mut spi, 0)?;
    /// cs.set_asserted(true)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_asserted(&mut self, asserted: bool) -> Result<(), Error> {
        // SAFETY: o handle do controlador veio do construtor validado, o empréstimo
        // exclusivo `&'a mut Spi` impede acesso concorrente e `index` foi checado em `new`
        // contra a quantidade de seleções da instância.
        if unsafe { sys::rv32_spi_select(self.device.inner, self.index, asserted) } {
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
        let count = Spi::instance_count();

        if count == 0 {
            assert!(matches!(Spi::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Spi::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Spi::instance(usize::MAX), Err(Error::Unavailable)));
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
        let mut inner = unsafe { sys::rv32_spi_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;
        inner.select_count = 1;
        inner.word_bits = 32;
        // SAFETY: a base aponta para `registers`, alinhada a 4 bytes e viva até o fim do teste.
        assert!(unsafe { sys::rv32_spi_valid(inner) });
        let mut device = Spi {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.busy());
        // SAFETY: o índice 2 está dentro do vetor de 64 palavras e o ponteiro é válido
        // para escrita; a escrita volátil imita o registrador de estado do hardware.
        unsafe { registers.as_mut_ptr().add(2).write_volatile(u32::MAX) };
        assert!(device.busy());
        // SAFETY: mesmo ponteiro e índice da escrita anterior, ainda dentro do vetor.
        unsafe { registers.as_mut_ptr().add(2).write_volatile(0) };
        assert!(!device.busy());
    }
}
