//! Módulo Wi-Fi NINA selecionado pela plataforma; a aplicação não precisa
//! conhecer endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com
//! os demais usuários do periférico.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_wifi_sys as sys;

/// Erros que as operações do Wi-Fi podem devolver.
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

/// Alça de uma instância do módulo Wi-Fi.
///
/// Não é `Send` nem `Sync`: o acesso aos registradores é de uma única linha de
/// execução.
#[derive(Debug)]
pub struct Wifi {
    inner: sys::Rv32Wifi,
    _single_thread: PhantomData<*mut ()>,
}

impl Wifi {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tem instância 0.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _device = Wifi::new()?;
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
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _device = Wifi::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: `rv32_wifi_new` só consulta a tabela de bases da plataforma e
        // não acessa MMIO; um índice inexistente produz uma alça inválida, que
        // a validação logo abaixo rejeita.
        let inner = unsafe { sys::rv32_wifi_new(index) };

        // SAFETY: `inner` é um valor devolvido por `rv32_wifi_new` nesta mesma
        // função; `rv32_wifi_valid` só inspeciona a base da alça e não acessa MMIO.
        if !unsafe { sys::rv32_wifi_valid(inner) } {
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
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _count = Wifi::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função só devolve o tamanho da tabela constante da
        // plataforma, sem argumentos e sem acesso a MMIO.
        unsafe { sys::rv32_wifi_instance_count() }
    }

    /// Libera ou mantém o reset do módulo; a partida do firmware é assíncrona.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.run(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn run(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio de `instance`, que validou a alça, e
        // `&mut self` garante que nenhuma outra referência a usa agora.
        unsafe { sys::rv32_wifi_run(self.inner, enabled) };
    }

    /// Mantém o GPIO0 em nível baixo para o bootloader externo do firmware.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.bootloader_mode(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn bootloader_mode(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_bootloader_mode(self.inner, enabled) };
    }

    /// Habilita as interrupções de borda de subida do sinal ACK.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.rise_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn rise_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_rise_interrupt(self.inner, enabled) };
    }

    /// Habilita as interrupções de borda de descida do sinal ACK.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.fall_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn fall_interrupt(&mut self, enabled: bool) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_fall_interrupt(self.inner, enabled) };
    }

    /// Lê a linha ACK do módulo, já sincronizada.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _state = device.acknowledge();
    /// # Ok(())
    /// # }
    /// ```
    pub fn acknowledge(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_wifi_acknowledge(self.inner) }
    }

    /// Informa se um pulso temporizado de reset do módulo está ativo.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _state = device.resetting();
    /// # Ok(())
    /// # }
    /// ```
    pub fn resetting(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_wifi_resetting(self.inner) }
    }

    /// Limpa as bandeiras de borda de subida e de descida do ACK com escritas
    /// W1C.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_clear_events(self.inner) };
    }

    /// Pede o pulso de reset temporizado pelo hardware; nenhum atraso é
    /// inventado em software.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.reset_pulse();
    /// # Ok(())
    /// # }
    /// ```
    pub fn reset_pulse(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_reset_pulse(self.inner) };
    }

    /// Informa se o transporte SPI ainda tem trabalho pendente.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _state = device.spi_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_busy(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado do SPI.
        unsafe { sys::rv32_wifi_spi_busy(self.inner) }
    }

    /// Retira um byte do transporte SPI; `None` indica que não há byte
    /// disponível.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// if let Some(value) = device.spi_try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_try_read(&mut self) -> Option<u8> {
        let mut value = 0;

        // SAFETY: alça validada em `instance`; `&mut value` é um ponteiro
        // válido e exclusivo para um `u8` local, vivo durante a chamada.
        if unsafe { sys::rv32_wifi_spi_try_read(self.inner, &mut value) } {
            Some(value)
        } else {
            None
        }
    }

    /// Enfileira um byte no transporte SPI.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila de transmissão não aceita o
    /// byte agora.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _result = device.spi_try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_try_write(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        if unsafe { sys::rv32_wifi_spi_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Define o divisor de meio ciclo do clock do SPI.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.spi_set_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_set_divider(&mut self, value: u16) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_spi_set_divider(self.inner, value) };
    }

    /// Altera o chip select somente com o transporte SPI ocioso.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o transporte SPI está ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _result = device.spi_select(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_select(&mut self, selected: bool) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        if unsafe { sys::rv32_wifi_spi_select(self.inner, selected) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Retira um byte do transporte UART; `None` indica que não há byte
    /// disponível.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// if let Some(value) = device.uart_try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn uart_try_read(&mut self) -> Option<u8> {
        let mut value = 0;

        // SAFETY: alça validada em `instance`; `&mut value` é um ponteiro
        // válido e exclusivo para um `u8` local, vivo durante a chamada.
        if unsafe { sys::rv32_wifi_uart_try_read(self.inner, &mut value) } {
            Some(value)
        } else {
            None
        }
    }

    /// Enfileira um byte no transporte UART.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila de transmissão não aceita o
    /// byte agora.
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// let _result = device.uart_try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn uart_try_write(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        if unsafe { sys::rv32_wifi_uart_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Limpa os eventos persistentes do transporte SPI (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.spi_clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn spi_clear_events(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_spi_clear_events(self.inner) };
    }

    /// Limpa as bandeiras de estouro de recepção e de descarte de transmissão
    /// da UART (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_wifi::{Wifi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Wifi::new()?;
    /// device.uart_clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn uart_clear_errors(&mut self) {
        // SAFETY: alça validada em `instance`; o acesso exclusivo vem de
        // `&mut self`.
        unsafe { sys::rv32_wifi_uart_clear_errors(self.inner) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Wifi::instance_count();

        if count == 0 {
            assert!(matches!(Wifi::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Wifi::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Wifi::instance(usize::MAX),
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
        // SAFETY: `rv32_wifi_new` só consulta a tabela da plataforma e não acessa
        // MMIO; a base é trocada logo abaixo por um vetor local.
        let mut inner = unsafe { sys::rv32_wifi_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `rv32_wifi_valid` só inspeciona a base da alça, que aponta para
        // o vetor local alinhado.
        assert!(unsafe { sys::rv32_wifi_valid(inner) });
        let mut device = Wifi {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.acknowledge());
        // SAFETY: o índice 1 está dentro do vetor de 64 palavras, que vive até o
        // fim do teste e não é referenciado por outra referência mutável.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.acknowledge());
        // SAFETY: mesmo vetor e mesmo índice válido da escrita anterior.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.acknowledge());
    }
}
