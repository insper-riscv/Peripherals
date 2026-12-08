//! ADC selecionado pela plataforma; a aplicação não precisa de endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_adc_sys as sys;

/// Erros devolvidos pelo driver do ADC.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe na plataforma selecionada.
    Unavailable,
    /// A operação não é suportada por esta variante de hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar a operação.
    WouldBlock,
    /// O orçamento limitado de polling expirou.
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

/// Handle de um conversor analógico-digital da plataforma.
#[derive(Debug)]
pub struct Adc {
    /// Handle C validado pelo construtor, com a base MMIO, o backend e o número de canais.
    inner: sys::Rv32Adc,
    /// Marca o tipo como não `Send` nem `Sync`, pois o hardware é compartilhado.
    _single_thread: PhantomData<*mut ()>,
}

impl Adc {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando a plataforma não tem nenhum ADC.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _device = Adc::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma pelo índice, que começa em zero; nunca um endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando `index` não existe no mapa da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _device = Adc::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função C só consulta o mapa de plataforma gerado e devolve um handle por
        // valor; um índice inexistente produz um handle inválido, sem acessar o hardware.
        let inner = unsafe { sys::rv32_adc_new(index) };

        // SAFETY: `inner` acabou de ser produzido por `rv32_adc_new`, que é o handle que
        // `rv32_adc_valid` espera inspecionar.
        if !unsafe { sys::rv32_adc_valid(inner) } {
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
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _count = Adc::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve uma constante do mapa de plataforma gerado e não
        // acessa o hardware.
        unsafe { sys::rv32_adc_instance_count() }
    }

    /// Número de canais do backend deste conversor.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _count = device.channel_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn channel_count(&self) -> usize {
        self.inner.channels as usize
    }

    /// Indica se uma varredura de conversão está ativa.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _busy = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado, com a base MMIO do conversor, e
        // `&mut self` serializa a leitura do registrador de status feita por este handle.
        unsafe { sys::rv32_adc_busy(self.inner) }
    }

    /// Indica se uma varredura terminou desde o último reconhecimento.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _done = device.done();
    /// # Ok(())
    /// # }
    /// ```
    pub fn done(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado, com a base MMIO do conversor, e
        // `&mut self` serializa a leitura do registrador de status feita por este handle.
        unsafe { sys::rv32_adc_done(self.inner) }
    }

    /// Habilita ou interrompe as varreduras contínuas; uma conversão ativa termina normalmente.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// device.continuous(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn continuous(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_adc_continuous(self.inner, enabled) };
    }

    /// Habilita a interrupção de fim de varredura, que depende do backend.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// device.enable_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_adc_enable_interrupt(self.inner, enabled) };
    }

    /// Inicia uma varredura sem esperar; hardware ocupado pode bloquear o pedido.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] quando o hardware não aceita o início da varredura.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _result = device.start();
    /// # Ok(())
    /// # }
    /// ```
    pub fn start(&mut self) -> Result<(), Error> {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // no registrador de controle feita por este handle.
        if unsafe { sys::rv32_adc_start(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Reconhece apenas as flags de conclusão e de erro W1C definidas pelo backend.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // no registrador de status feita por este handle.
        unsafe { sys::rv32_adc_clear_events(self.inner) };
    }

    /// Valida um canal lógico uma única vez e empresta o conversor de origem.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando `index` não é menor que [`Adc::channel_count`].
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let mut channel = device.channel(0)?;
    /// let sample = channel.read();
    /// let _value = sample.value();
    /// # Ok(())
    /// # }
    /// ```
    pub fn channel(&mut self, index: usize) -> Result<Channel<'_>, Error> {
        Channel::new(self, index)
    }

    /// Seleciona os canais de varredura do MAX10 enquanto ocioso; conversores externos
    /// sempre varrem os oito.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] quando o backend não é o MAX10 e [`Error::WouldBlock`]
    /// quando o hardware não está ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let mask = insper_riscv_adc::ChannelMask::new(1)?;
    /// let _result = device.set_mask(mask);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_mask(&mut self, mask: ChannelMask) -> Result<(), Error> {
        if self.inner.backend != 1 {
            return Err(Error::Unsupported);
        }

        // SAFETY: `self.inner` veio do construtor validado, o backend é o MAX10 (verificado
        // acima) e `mask` foi validada por `ChannelMask::new` dentro da faixa de 18 bits.
        if unsafe { sys::rv32_adc_set_mask(self.inner, mask.value()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Define o período da varredura contínua do MAX10 enquanto ocioso.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] quando o backend não é o MAX10 e [`Error::WouldBlock`]
    /// quando o hardware não está ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let cycles = core::num::NonZeroU32::new(50_000).ok_or(Error::OutOfRange)?;
    /// let _result = device.set_period(cycles);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_period(&mut self, cycles: core::num::NonZeroU32) -> Result<(), Error> {
        if self.inner.backend != 1 {
            return Err(Error::Unsupported);
        }

        // SAFETY: `self.inner` veio do construtor validado, o backend é o MAX10 (verificado
        // acima) e `NonZeroU32` garante que o período passado ao C nunca é zero.
        if unsafe { sys::rv32_adc_set_period(self.inner, cycles.get()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Define o divisor serial do ADC externo enquanto ocioso; indisponível no MAX10.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] quando o backend é o MAX10 e [`Error::WouldBlock`]
    /// quando o hardware não está ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Adc::new()?;
    /// let _result = device.set_serial_divider(49);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_serial_divider(&mut self, divider: u16) -> Result<(), Error> {
        if self.inner.backend != 0 {
            return Err(Error::Unsupported);
        }

        // SAFETY: `self.inner` veio do construtor validado e o backend é o conversor serial
        // externo (verificado acima), o único que possui o registrador de divisor.
        if unsafe { sys::rv32_adc_set_serial_divider(self.inner, divider) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Um canal validado, preso ao seu conversor.
pub struct Channel<'a> {
    /// Conversor emprestado de forma exclusiva enquanto o canal existir.
    device: &'a mut Adc,
    /// Índice do canal, já validado contra o número de canais do conversor.
    index: usize,
}

impl<'a> Channel<'a> {
    /// Valida um canal do conversor, com índice que começa em zero.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando `index` não é menor que [`Adc::channel_count`].
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Channel, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut adc = Adc::new()?;
    /// let mut channel = Channel::new(&mut adc, 0)?;
    /// let _sample = channel.read();
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Adc, index: usize) -> Result<Self, Error> {
        if index >= device.channel_count() {
            return Err(Error::OutOfRange);
        }

        Ok(Self { device, index })
    }

    /// Lê uma amostra, consumindo exatamente uma vez as flags de frescor do MAX10.
    ///
    /// ```no_run
    /// use insper_riscv_adc::{Adc, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut adc = Adc::new()?;
    /// let mut channel = adc.channel(0)?;
    /// let sample = channel.read();
    /// let _raw = sample.value();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read(&mut self) -> Sample {
        // SAFETY: o handle do conversor veio do construtor validado, `self.index` foi
        // validado em `Channel::new` contra o número de canais e o empréstimo exclusivo de
        // `self.device` serializa a leitura, que consome as flags de frescor.
        Sample::new(unsafe { sys::rv32_adc_read_channel(self.device.inner, self.index) })
    }
}

/// Uma amostra bruta do ADC com as flags de frescor devolvidas junto com ela.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Sample(u32);

impl Sample {
    /// Envolve a palavra bruta devolvida pelo driver em C.
    fn new(raw: u32) -> Self {
        Self(raw)
    }

    /// O valor de conversão de 12 bits; converter para tensão exige calibração da placa.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_adc::Error> {
    /// let mut adc = insper_riscv_adc::Adc::new()?;
    /// let sample = adc.channel(0)?.read();
    /// let _value = sample.value();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn value(self) -> u16 {
        (self.0 & 4095) as u16
    }

    /// Indica se o backend reportou uma amostra válida.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_adc::Error> {
    /// let mut adc = insper_riscv_adc::Adc::new()?;
    /// let _valid = adc.channel(0)?.read().valid();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn valid(self) -> bool {
        self.0 & 4096 != 0
    }

    /// Indica se o MAX10 substituiu um resultado ainda não lido.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_adc::Error> {
    /// let mut adc = insper_riscv_adc::Adc::new()?;
    /// let _overrun = adc.channel(0)?.read().overrun();
    /// # Ok(())
    /// # }
    /// ```
    pub const fn overrun(self) -> bool {
        self.0 & 8192 != 0
    }
}

/// Um valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_adc::ChannelMask(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ChannelMask(u32);

impl ChannelMask {
    /// Valida a faixa inclusiva suportada.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando `value` excede 262143, o maior valor de 18 bits.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_adc::Error> {
    /// let value = insper_riscv_adc::ChannelMask::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn new(value: u32) -> Result<Self, Error> {
        if value <= 262143 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico já validado.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_adc::Error> {
    /// let value = insper_riscv_adc::ChannelMask::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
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
        let count = Adc::instance_count();

        if count == 0 {
            assert!(matches!(Adc::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Adc::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Adc::instance(usize::MAX), Err(Error::Unavailable)));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: `usize::MAX` não existe no mapa de plataforma, então a função C só devolve
        // um handle inválido, sem acessar o hardware; a base é ajustada logo abaixo.
        let mut inner = unsafe { sys::rv32_adc_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;
        inner.backend = 0;
        inner.channels = 8;
        // SAFETY: `inner` é um handle por valor com a base apontando para `registers`, que
        // vive até o fim do teste.
        assert!(unsafe { sys::rv32_adc_valid(inner) });
        let mut device = Adc {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.busy());
        // SAFETY: o índice 9 está dentro dos 64 registradores de `registers`, que é uma
        // matriz alinhada de `u32` válida para escrita.
        unsafe { registers.as_mut_ptr().add(9).write_volatile(u32::MAX) };
        assert!(device.busy());
        // SAFETY: mesmo índice 9, ainda dentro de `registers`.
        unsafe { registers.as_mut_ptr().add(9).write_volatile(0) };
        assert!(!device.busy());
    }
}
