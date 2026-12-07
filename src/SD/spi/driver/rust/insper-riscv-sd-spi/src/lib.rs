//! Cartão SD sobre SPI escolhido pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_sd_spi_sys as sys;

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

/// Instância do controlador de cartão SD sobre SPI, associada a um endereço MMIO da plataforma.
///
/// O tipo não é `Send` nem `Sync`, pois o acesso aos registradores não é sincronizado.
#[derive(Debug)]
pub struct SdSpi {
    inner: sys::Rv32SdSpi,
    _single_thread: PhantomData<*mut ()>,
}

impl SdSpi {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver nenhuma instância.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _device = SdSpi::new()?;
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
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _device = SdSpi::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C apenas consulta a tabela de instâncias da plataforma e
        // devolve um handle com base nula quando o índice não existe; não acessa MMIO.
        let inner = unsafe { sys::rv32_sd_spi_new(index) };

        // SAFETY: `inner` acabou de ser produzido pelo construtor em C e é passado por
        // valor; a validação só inspeciona o handle, sem acessar MMIO.
        if !unsafe { sys::rv32_sd_spi_valid(inner) } {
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
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _count = SdSpi::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C só devolve o tamanho da tabela constante de instâncias.
        unsafe { sys::rv32_sd_spi_instance_count() }
    }

    /// Informa se ainda há transferências enfileiradas ou ativas.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_sd_spi_busy(self.inner) }
    }

    /// Informa se a fila de transmissão aceita mais uma palavra.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _state = device.tx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn tx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_sd_spi_tx_ready(self.inner) }
    }

    /// Informa se a fila de recepção contém dados.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _state = device.rx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn rx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_sd_spi_rx_ready(self.inner) }
    }

    /// Devolve a ocupação da fila de recepção.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _value = device.receive_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_level(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_sd_spi_receive_level(self.inner) }
    }

    /// Devolve a ocupação da fila de transmissão.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _value = device.transmit_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmit_level(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_sd_spi_transmit_level(self.inner) }
    }

    /// Retira uma palavra recebida, ou devolve `None` se não houver dados.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// if let Some(value) = device.try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<u8> {
        let mut value = 0;

        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // à fila e `&mut value` é um ponteiro válido e alinhado durante toda a chamada.
        if unsafe { sys::rv32_sd_spi_try_read(self.inner, &mut value) } {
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
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _result = device.try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_write(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só enfileira se houver espaço.
        if unsafe { sys::rv32_sd_spi_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Limpa apenas DONE, RX_OVERRUN e TX_DROPPED (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede que outra
        // referência escreva no registrador de eventos durante a chamada.
        unsafe { sys::rv32_sd_spi_clear_events(self.inner) };
    }

    /// Define o divisor de meio relógio do hardware.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.set_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_sd_spi_set_divider(self.inner, value) };
    }

    /// Habilita a interrupção de recepção; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.receive_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_sd_spi_receive_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de fila vazia; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.empty_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn empty_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_sd_spi_empty_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de transferência concluída; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.done_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn done_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_sd_spi_done_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de erro; o roteamento para a CPU é separado.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_sd_spi_error_interrupt(self.inner, enabled) };
    }

    /// Ativa a linha de seleção (chip select) do SD; espere o estado ocioso antes de alterá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o controlador estiver ocupado com uma transferência.
    ///
    /// ```no_run
    /// use insper_riscv_sd_spi::{SdSpi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = SdSpi::new()?;
    /// let _result = device.select(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn select(&mut self, enabled: bool) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de seleção; a função em C recusa a troca se ocupado.
        if unsafe { sys::rv32_sd_spi_select(self.inner, enabled) } {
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
        let count = SdSpi::instance_count();

        if count == 0 {
            assert!(matches!(SdSpi::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(SdSpi::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            SdSpi::instance(usize::MAX),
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
        let mut inner = unsafe { sys::rv32_sd_spi_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: a base aponta para `registers`, alinhada a 4 bytes e viva até o fim do teste.
        assert!(unsafe { sys::rv32_sd_spi_valid(inner) });
        let mut device = SdSpi {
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
