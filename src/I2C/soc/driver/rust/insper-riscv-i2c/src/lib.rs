//! I2C escolhido pela plataforma; nenhum endereço MMIO é necessário na aplicação.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_i2c_sys as sys;

/// Erro das operações do I2C.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// A plataforma não possui a instância pedida.
    Unavailable,
    /// A operação não é suportada por esta variante do hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar a operação.
    WouldBlock,
    /// O orçamento limitado de consultas se esgotou.
    Timeout,
    /// O hardware reportou erro na operação.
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

/// Handle de uma instância do I2C da plataforma.
#[derive(Debug)]
pub struct I2c {
    /// Descritor validado pelo construtor, usado em toda chamada ao driver em C.
    inner: sys::Rv32I2c,
    /// Marcador que torna o handle `!Send` e `!Sync`.
    _single_thread: PhantomData<*mut ()>,
}

impl I2c {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o I2C.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _device = I2c::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma pelo índice a partir de zero, nunca por endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se o índice não existir na plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _device = I2c::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C só consulta a tabela da plataforma com o índice e devolve um
        // descritor por valor; um índice inexistente produz um descritor inválido, sem acesso MMIO.
        let inner = unsafe { sys::rv32_i2c_new(index) };

        // SAFETY: `inner` acabou de ser produzido por `rv32_i2c_new` e é só lido.
        if !unsafe { sys::rv32_i2c_valid(inner) } {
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
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _count = I2c::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C não recebe argumentos e só lê a tabela constante da plataforma.
        unsafe { sys::rv32_i2c_instance_count() }
    }

    /// Habilita o controlador I2C.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_enable(self.inner, enabled) };
    }

    /// Habilita as interrupções de conclusão de comando.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.done_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn done_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_done_interrupt(self.inner, enabled) };
    }

    /// Habilita as interrupções de NACK, perda de arbitragem e rejeição.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_error_interrupt(self.inner, enabled) };
    }

    /// Aborta e libera o barramento, preservando as habilitações de interrupção.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.abort();
    /// # Ok(())
    /// # }
    /// ```
    pub fn abort(&mut self) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_abort(self.inner) };
    }

    /// Informa se um comando está em execução.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_busy(self.inner) }
    }

    /// Informa se uma transação continua aberta.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.bus_active();
    /// # Ok(())
    /// # }
    /// ```
    pub fn bus_active(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_bus_active(self.inner) }
    }

    /// Informa se o último comando foi concluído.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.done();
    /// # Ok(())
    /// # }
    /// ```
    pub fn done(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_done(self.inner) }
    }

    /// Informa se o escravo deixou de confirmar (NACK).
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.nack();
    /// # Ok(())
    /// # }
    /// ```
    pub fn nack(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_nack(self.inner) }
    }

    /// Informa se a arbitragem foi perdida.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.arbitration_lost();
    /// # Ok(())
    /// # }
    /// ```
    pub fn arbitration_lost(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_arbitration_lost(self.inner) }
    }

    /// Informa se o hardware rejeitou um comando.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _state = device.rejected();
    /// # Ok(())
    /// # }
    /// ```
    pub fn rejected(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_rejected(self.inner) }
    }

    /// Limpa apenas os sinalizadores persistentes de conclusão e de erro (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_clear_events(self.inner) };
    }

    /// Configura um divisor de clock do I2C já validado.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// device.set_divider(insper_riscv_i2c::Divider::new(99)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, divider: Divider) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e `divider.value()`
        // já foi conferido em `Divider::new`; o `&mut self` serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_set_divider(self.inner, divider.value()) };
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.start_write(0xA0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn start_write(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_start_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.write_byte(0xA0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write_byte(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_write_byte(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.write_stop(0xA0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write_stop(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_write_stop(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.read_ack();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_ack(&mut self) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_read_ack(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.read_stop();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_stop(&mut self) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_read_stop(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira esta ação no barramento I2C; o estado desabilitado, ocupado ou de barramento
    /// fechado pode bloqueá-la.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o hardware não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _result = device.stop();
    /// # Ok(())
    /// # }
    /// ```
    pub fn stop(&mut self) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_i2c_stop(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Lê o byte do último comando de leitura concluído.
    ///
    /// ```no_run
    /// use insper_riscv_i2c::{I2c, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = I2c::new()?;
    /// let _value = device.received_byte();
    /// # Ok(())
    /// # }
    /// ```
    pub fn received_byte(&mut self) -> u8 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_i2c_received_byte(self.inner) }
    }
}

/// Valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_i2c::Divider(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Divider(u16);

impl Divider {
    /// Valida a faixa suportada, com limites inclusivos.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor for menor que 2.
    ///
    /// ```
    /// # fn example() -> Result<(), insper_riscv_i2c::Error> {
    /// let value = insper_riscv_i2c::Divider::new(2)?;
    /// assert_eq!(value.value(), 2);
    /// # Ok(())
    /// # }
    /// # example().unwrap();
    /// ```
    pub const fn new(value: u16) -> Result<Self, Error> {
        if value >= 2 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico já validado.
    ///
    /// ```
    /// # fn example() -> Result<(), insper_riscv_i2c::Error> {
    /// let value = insper_riscv_i2c::Divider::new(2)?;
    /// assert_eq!(value.value(), 2);
    /// # Ok(())
    /// # }
    /// # example().unwrap();
    /// ```
    pub const fn value(self) -> u16 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = I2c::instance_count();

        if count == 0 {
            assert!(matches!(I2c::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(I2c::instance(count), Err(Error::Unavailable)));
        assert!(matches!(I2c::instance(usize::MAX), Err(Error::Unavailable)));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: o índice máximo não existe na plataforma; a função em C devolve um descritor
        // por valor, sem acesso MMIO, e a base é redirecionada logo abaixo.
        let mut inner = unsafe { sys::rv32_i2c_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `inner` é só lido e sua base aponta para `registers`, que vive até o fim do teste.
        assert!(unsafe { sys::rv32_i2c_valid(inner) });
        let mut device = I2c {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.busy());
        // SAFETY: o deslocamento 5 está dentro das 64 palavras de `registers`, alinhado e válido
        // para escrita.
        unsafe { registers.as_mut_ptr().add(5).write_volatile(u32::MAX) };
        assert!(device.busy());
        // SAFETY: mesmo ponteiro e mesma justificativa da escrita anterior.
        unsafe { registers.as_mut_ptr().add(5).write_volatile(0) };
        assert!(!device.busy());
    }
}
