//! UART escolhida pela plataforma, sem heap, endereços brutos nem deslocamentos de registradores.
//!
//! Os handles não são `Send` nem `Sync`. A configuração, inclusive dos tratadores de interrupção,
//! deve ser serializada por quem usa o crate.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_uart_sys as sys;

/// Erro ao obter a UART da plataforma.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// A plataforma ou o perfil selecionado não possui a UART pedida.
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

/// Handle de uma UART da plataforma.
#[derive(Debug)]
pub struct Uart {
    /// Descritor validado pelo construtor, usado em toda chamada ao driver em C.
    inner: sys::Rv32Uart,
    /// Marcador que torna o handle `!Send` e `!Sync`.
    _single_thread: PhantomData<*mut ()>,
}

/// Paridade do quadro serial.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Parity {
    /// Sem bit de paridade.
    None,
    /// Paridade par.
    Even,
    /// Paridade ímpar.
    Odd,
}

/// Instância de UART que a plataforma pode oferecer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Instance {
    /// UART padrão da plataforma.
    Default,
    /// UART serial.
    Serial,
    /// UART acessada pelo JTAG.
    Jtag,
}

impl Uart {
    /// Constrói o handle com os metadados gerados da plataforma, sem reiniciar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver a UART padrão.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let available = Uart::new();
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função em C só lê a constante de instância gerada e devolve um descritor
        // por valor, sem acessar ponteiros do chamador.
        let inner = unsafe { sys::rv32_uart_platform_new(sys::RV32_UART_DEFAULT_INSTANCE) };
        // SAFETY: `inner` acabou de ser produzido por `rv32_uart_platform_new` e é só lido.
        if !unsafe { sys::rv32_uart_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }
    /// Seleciona a UART serial ou a JTAG sem informar backend nem endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver a instância pedida.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let serial = Uart::new_for(Instance::Serial)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new_for(instance: Instance) -> Result<Self, Error> {
        let instance = match instance {
            Instance::Default => sys::RV32_UART_DEFAULT_INSTANCE,
            Instance::Serial => sys::RV32_UART_SERIAL_INSTANCE,
            Instance::Jtag => sys::RV32_UART_JTAG_INSTANCE,
        };
        // SAFETY: `instance` é uma das constantes de instância geradas pelo bindgen e a função
        // em C devolve o descritor por valor, sem acessar ponteiros do chamador.
        let inner = unsafe { sys::rv32_uart_platform_new(instance) };
        // SAFETY: `inner` acabou de ser produzido por `rv32_uart_platform_new` e é só lido.
        if !unsafe { sys::rv32_uart_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }
    /// Tenta enviar um byte sem esperar. Falso indica que a fila de transmissão não estava pronta.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let sent = uart.try_write(b'A');
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_write(&mut self, byte: u8) -> bool {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o empréstimo
        // exclusivo (`&mut self`) serializa o acesso aos registradores.
        unsafe { sys::rv32_uart_try_write(self.inner, byte) }
    }
    /// Tenta ler um byte. `None` indica que não há entrada disponível.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let byte = uart.try_read();
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<u8> {
        let mut byte = 0;
        // SAFETY: o descritor em `self.inner` foi validado no construtor e `&mut byte` é um
        // ponteiro de saída válido durante a chamada.
        if unsafe { sys::rv32_uart_try_read(self.inner, &mut byte) } {
            Some(byte)
        } else {
            None
        }
    }
    /// Escreve com um orçamento total de consultas ao status e devolve quantos bytes foram
    /// enviados. O orçamento é contado em consultas, não em tempo.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let sent = uart.write(b"hello", 1000);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, bytes: &[u8], poll_budget: usize) -> usize {
        // SAFETY: o ponteiro e o tamanho vêm do mesmo slice, válido durante o empréstimo, e o
        // descritor em `self.inner` foi validado no construtor.
        unsafe { sys::rv32_uart_write(self.inner, bytes.as_ptr(), bytes.len(), poll_budget) }
    }
    /// Informa se a transmissão terminou. Na serial espera o bit de parada; na JTAG indica fila
    /// vazia no host. A leitura do status confirma os descartes de transmissão da JTAG.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let idle = uart.tx_idle();
    /// # Ok(())
    /// # }
    /// ```
    pub fn tx_idle(&mut self) -> bool {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_uart_tx_idle(self.inner) }
    }
    /// Configura as fontes de evento. A rota de interrupção da CPU é habilitada à parte.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// uart.configure_interrupts(true, false, true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure_interrupts(&mut self, receive: bool, transmit_empty: bool, errors: bool) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // evita configurações concorrentes pelo mesmo handle.
        unsafe { sys::rv32_uart_irq_configure(self.inner, receive, transmit_empty, errors) };
    }
    /// Configura paridade, bits de parada e a interrupção por erro de quadro ou de paridade,
    /// sem alterar as demais interrupções nem o fluxo. Só tem efeito na serial.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Parity};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// uart.configure_line(Parity::Even, true, true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure_line(&mut self, parity: Parity, two_stop_bits: bool, line_errors: bool) {
        let parity = match parity {
            Parity::None => sys::RV32_UART_PARITY_NONE,
            Parity::Even => sys::RV32_UART_PARITY_EVEN,
            Parity::Odd => sys::RV32_UART_PARITY_ODD,
        };
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // evita configurações concorrentes pelo mesmo handle.
        unsafe { sys::rv32_uart_line_configure(self.inner, parity, two_stop_bits, line_errors) };
    }
    /// Liga o controle de fluxo RTS/CTS e fixa o limiar de RTS em bytes, sem alterar o resto da
    /// configuração. Só tem efeito na serial instanciada com controle de fluxo.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// uart.configure_flow(true, 12);
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure_flow(&mut self, enable: bool, rts_threshold: u8) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // evita configurações concorrentes pelo mesmo handle.
        unsafe { sys::rv32_uart_flow_configure(self.inner, enable, rts_threshold) };
    }
    /// Confirma os erros persistentes (W1C na serial; leitura do status na JTAG).
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// uart.clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_errors(&mut self) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_uart_clear_errors(self.inner) };
    }
    /// Lê o status uma vez. Na JTAG, a leitura confirma os eventos de transmissão descartada.
    ///
    /// ```no_run
    /// use insper_riscv_uart::{Uart, Error, Instance};
    /// # fn example() -> Result<(), Error> {
    /// let mut uart = Uart::new()?;
    /// let status = uart.status();
    /// let ready = status.transmit_ready;
    /// # Ok(())
    /// # }
    /// ```
    pub fn status(&mut self) -> Status {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        let bits = unsafe { sys::rv32_uart_status_read(self.inner) };
        Status::new(bits, self.inner.backend)
    }
}

/// Status decodificado da UART. Na JTAG, a leitura confirma as transmissões descartadas.
#[derive(Clone, Copy, Debug)]
pub struct Status {
    /// A fila de transmissão aceita ao menos um byte.
    pub transmit_ready: bool,
    /// Há ao menos um byte disponível para leitura.
    pub receive_ready: bool,
    /// Houve transmissão descartada desde a última confirmação.
    pub transmit_dropped: bool,
    /// Se há host conectado; só é conhecido na JTAG, na serial vale `None`.
    pub host_attached: Option<bool>,
    /// Houve perda de byte recebido por sobrecarga; só existe na serial.
    pub receive_overrun: bool,
    /// O bit de parada de um quadro recebido veio em zero; só existe na serial.
    pub frame_error: bool,
    /// A paridade de um quadro recebido não confere; só existe na serial.
    pub parity_error: bool,
}

impl Status {
    /// Decodifica a palavra de status bruta conforme o backend.
    fn new(bits: u32, backend: sys::Rv32UartBackend) -> Self {
        if backend == sys::RV32_UART_JTAG {
            Self {
                transmit_ready: bits & 0xff != 0,
                receive_ready: bits & 0xff00 != 0,
                transmit_dropped: bits & (1 << 16) != 0,
                host_attached: Some(bits & (1 << 17) != 0),
                receive_overrun: false,
                frame_error: false,
                parity_error: false,
            }
        } else {
            Self {
                transmit_ready: bits & 2 != 0,
                receive_ready: bits & 1 != 0,
                transmit_dropped: bits & 8 != 0,
                host_attached: None,
                receive_overrun: bits & 4 != 0,
                frame_error: bits & (1 << 7) != 0,
                parity_error: bits & (1 << 24) != 0,
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unconfigured_factory_is_safe() {
        assert!(matches!(Uart::new(), Err(Error::Unavailable)));
    }

    #[test]
    fn ffi_registers_boundaries_and_side_effect_contracts() {
        let mut words = [0_u32; 4];
        let mut uart = Uart {
            // SAFETY: `words` tem 4 palavras, igual ao tamanho informado, e vive até o fim do
            // teste, depois de todos os usos do descritor.
            inner: unsafe {
                sys::rv32_uart_new(words.as_mut_ptr() as usize, sys::RV32_UART_SERIAL, 4)
            },
            _single_thread: PhantomData,
        };
        assert!(!uart.try_write(b'A'));
        assert_eq!(uart.write(b"hello", 2), 0);
        words[2] = 2 | 1 | 4 | 8 | 0x40;
        assert!(uart.try_write(b'A'));
        assert_eq!(words[0], 65);
        words[1] = 90;
        assert_eq!(uart.try_read(), Some(90));
        assert!(uart.tx_idle());
        let status = uart.status();
        assert!(status.receive_overrun);
        assert!(status.transmit_dropped);
        assert_eq!(status.host_attached, None);
        uart.clear_errors();
        assert_eq!(words[2], 0x0100_008c);
        words[3] = 0x0a78;
        uart.configure_interrupts(true, false, true);
        assert_eq!(words[3], 0x0a7d);
        words[3] = 0x0107;
        uart.configure_line(Parity::Odd, true, true);
        assert_eq!(words[3], 0x017f);
        uart.configure_flow(true, 12);
        assert_eq!(words[3], 0x0cff);
        uart.configure_line(Parity::None, false, false);
        uart.configure_flow(false, 0);
        assert_eq!(words[3], 0x0007);
        words[2] = (1 << 7) | (1 << 24);
        let status = uart.status();
        assert!(status.frame_error && status.parity_error);
        words[3] = 0;
        uart.configure_interrupts(true, false, true);
        assert_eq!(words[3], 5);
        uart.inner.backend = sys::RV32_UART_JTAG;
        words[2] = 4 | (2 << 8) | (1 << 16) | (1 << 17);
        let status = uart.status();
        assert!(status.transmit_ready);
        assert!(status.receive_ready);
        assert!(status.transmit_dropped);
        assert_eq!(status.host_attached, Some(true));
        words[1] = 0x100 | 66;
        assert_eq!(uart.try_read(), Some(66));
        words[1] = 0;
        assert_eq!(uart.try_read(), None);
        words[2] = 4;
        assert_eq!(uart.write(b"ab", 2), 2);
        assert_eq!(words[0], 98);
        assert!(uart.tx_idle());
    }
}
