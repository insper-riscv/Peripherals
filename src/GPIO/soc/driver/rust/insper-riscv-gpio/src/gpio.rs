use core::marker::PhantomData;
use insper_riscv_gpio_sys as sys;

use crate::{error::GPIOError, pin::Pin};

/// Uma instância da plataforma, nunca um endereço físico.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Instance {
    /// O primeiro GPIO do mapa da plataforma (normalmente as chaves).
    Default,
    /// O GPIO das chaves deslizantes (switches).
    Switches,
    /// O GPIO dos botões (keys).
    Keys,
}

/// Um identificador com posse e sem alocação. Não é Send nem Sync: a configuração
/// usa leitura, modificação e escrita. Não acesse a mesma instância a partir de um
/// tratador de interrupção enquanto ela é configurada.
#[derive(Debug)]
pub struct GPIO {
    pub(crate) inner: sys::Rv32Gpio,
    pin_count: usize,
    _single_thread: PhantomData<*mut ()>,
}

impl GPIO {
    /// Seleciona um grupo lógico de GPIO do mapa de plataforma gerado.
    /// Os pinos dentro do grupo são sempre numerados a partir de zero.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidBuilder`] se o grupo não existir ou for inválido.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::group(0)?;
    /// let pin = gpio.get(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn group(index: usize) -> Result<Self, GPIOError> {
        // SAFETY: o construtor C só valida os metadados do mapa de plataforma e
        // nunca acessa o MMIO; um índice inválido resulta num handle inválido.
        let inner = unsafe { sys::rv32_gpio_platform_group_new(index) };

        // SAFETY: `inner` acabou de sair do construtor C e `rv32_gpio_valid` apenas
        // inspeciona os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_gpio_valid(inner) } {
            return Err(GPIOError::InvalidBuilder);
        }

        Ok(Self {
            pin_count: inner.pin_count,
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Conta os grupos descritos pela plataforma.
    ///
    /// ```
    /// use insper_riscv_gpio::GPIO;
    /// let count = GPIO::group_count();
    /// ```
    pub fn group_count() -> usize {
        // SAFETY: a função C só devolve uma constante do mapa de plataforma, sem
        // argumentos e sem acesso ao MMIO.
        unsafe { sys::rv32_gpio_group_count() }
    }

    /// Seleciona o GPIO padrão da plataforma e expõe seus primeiros `pin_count` pinos.
    /// A largura gerada pela plataforma é um limite superior, não o tamanho da janela MMIO.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidBuilder`] se o GPIO estiver indisponível ou se
    /// `pin_count` for zero ou maior que a largura da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let gpio = GPIO::new(4)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(pin_count: usize) -> Result<Self, GPIOError> {
        Self::new_for(Instance::Default, pin_count)
    }

    /// Seleciona uma instância nomeada sem expor seu endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidBuilder`] se a instância estiver indisponível ou se
    /// `pin_count` for zero ou maior que a largura da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let keys = GPIO::new_for(Instance::Keys, 4)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new_for(instance: Instance, pin_count: usize) -> Result<Self, GPIOError> {
        let mut gpio = Self::from_platform(instance)?;
        if pin_count == 0 || pin_count > gpio.pin_count {
            return Err(GPIOError::InvalidBuilder);
        }
        gpio.pin_count = pin_count;
        gpio.inner.pin_count = pin_count;
        Ok(gpio)
    }

    /// Usa a largura completa gerada a partir da plataforma e do RTL selecionados.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidBuilder`] se a instância estiver indisponível.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn from_platform(instance: Instance) -> Result<Self, GPIOError> {
        let instance = match instance {
            Instance::Default => sys::RV32_GPIO_DEFAULT_INSTANCE,
            Instance::Switches => sys::RV32_GPIO_SWITCHES_INSTANCE,
            Instance::Keys => sys::RV32_GPIO_KEYS_INSTANCE,
        };
        // SAFETY: o construtor C valida os metadados e nunca acessa o MMIO; a
        // instância é uma constante do driver obtida de um `match` exaustivo.
        let inner = unsafe { sys::rv32_gpio_platform_new(instance) };
        // SAFETY: `inner` acabou de sair do construtor C e `rv32_gpio_valid` apenas
        // inspeciona os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_gpio_valid(inner) } {
            return Err(GPIOError::InvalidBuilder);
        }
        Ok(Self {
            pin_count: inner.pin_count,
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Devolve a quantidade de pinos expostos por este GPIO.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let count = gpio.pin_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pin_count(&self) -> usize {
        self.pin_count
    }

    /// Empresta o pino de índice `pin_idx`.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidPinIndex`] se o índice estiver fora dos limites.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let pin = gpio.get(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn get(&self, pin_idx: usize) -> Result<Pin<'_>, GPIOError> {
        if pin_idx >= self.pin_count {
            return Err(GPIOError::InvalidPinIndex);
        }
        Ok(Pin::new(pin_idx, self))
    }

    /// Lê os eventos pendentes e limpa só os bits lidos, por uma escrita W1C do
    /// valor lido. Inspecione este instantâneo para cada pino. Um evento que
    /// chega depois da leitura continua pendente, e uma condição de nível
    /// persistente pode acionar um novo evento imediatamente.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let pending = gpio.take_interrupts();
    /// # Ok(())
    /// # }
    /// ```
    pub fn take_interrupts(&self) -> Interrupts {
        Interrupts::new(
            // SAFETY: o handle vem de um construtor validado e não é Send nem Sync,
            // então a leitura com limpeza W1C dos eventos não corre com outra thread.
            unsafe { sys::rv32_gpio_irq_read_clear(self.inner) },
            self.pin_count,
        )
    }
}

/// Uma cópia, sem efeitos colaterais, do estado de interrupção lido por `take_interrupts`.
#[derive(Clone, Copy, Debug)]
pub struct Interrupts {
    bits: u32,
    pin_count: usize,
}

impl Interrupts {
    fn new(bits: u32, pin_count: usize) -> Self {
        Self { bits, pin_count }
    }

    /// Indica se o pino `pin_idx` tinha um evento pendente no instantâneo.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::InvalidPinIndex`] se o índice estiver fora dos limites.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let pending = gpio.take_interrupts();
    /// let active = pending.contains(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn contains(&self, pin_idx: usize) -> Result<bool, GPIOError> {
        if pin_idx >= self.pin_count {
            return Err(GPIOError::InvalidPinIndex);
        }
        // SAFETY: a função C só testa um bit do valor copiado `self.bits`, sem
        // acessar o MMIO, e o índice acabou de ser conferido contra `pin_count`.
        Ok(unsafe { sys::rv32_gpio_irq_contains(self.bits, pin_idx) })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Direction, InterruptMode};

    #[test]
    fn unconfigured_platform_fails_without_accessing_address_zero() {
        if option_env!("RV32_GPIO_CONFIG_DIR").is_none() {
            assert!(matches!(GPIO::new(4), Err(GPIOError::InvalidBuilder)));
        }
    }

    #[test]
    fn configured_factory_rebuilds_from_platform_metadata() {
        extern crate std;
        let Ok(expected) = std::env::var("RV32_GPIO_TEST_WIDTH") else {
            return;
        };
        let width: usize = expected.parse().unwrap();
        let gpio = GPIO::from_platform(Instance::Default).unwrap();
        assert_eq!(gpio.pin_count(), width);
        assert!(GPIO::new(width).is_ok());
        assert!(matches!(GPIO::new(0), Err(GPIOError::InvalidBuilder)));
        assert!(matches!(
            GPIO::new(width + 1),
            Err(GPIOError::InvalidBuilder)
        ));
        assert!(matches!(
            GPIO::from_platform(Instance::Keys),
            Err(GPIOError::InvalidBuilder)
        ));
        assert_eq!(gpio.inner.base, width * 4096);
    }

    #[test]
    fn numbered_pins_direction_output_input_and_boundaries() {
        let mut registers = [0_u32; 11];
        let gpio = GPIO {
            // SAFETY: `registers` está alinhado, vive até o fim do teste e é usado
            // só por ele; o construtor C não desreferencia a base.
            inner: unsafe { sys::rv32_gpio_new(registers.as_mut_ptr() as usize, 32) },
            pin_count: 32,
            _single_thread: PhantomData,
        };
        assert!(matches!(gpio.get(32), Err(GPIOError::InvalidPinIndex)));
        assert!(matches!(
            gpio.get(usize::MAX),
            Err(GPIOError::InvalidPinIndex)
        ));
        let mut pin = gpio.get(31).unwrap();
        assert_eq!(pin.index(), 31);
        assert_eq!(pin.set_high(), Err(GPIOError::NotOutput));
        pin.set_direction(Direction::Output);
        assert_eq!(registers[0], 1 << 31);
        pin.set_high().unwrap();
        assert_eq!(registers[2], 1 << 31);
        pin.set_low().unwrap();
        assert_eq!(registers[3], 1 << 31);
        pin.toggle().unwrap();
        assert_eq!(registers[4], 1 << 31);
        registers[9] = 1 << 31;
        assert!(pin.is_high());
        assert!(!pin.is_low());
        let mut alias = gpio.get(31).unwrap();
        alias.set_direction(Direction::Input);
        assert_eq!(pin.toggle(), Err(GPIOError::NotOutput));
        assert_eq!(registers[0], 0);
        registers[8] = (1 << 31) | 1;
        let pending = gpio.take_interrupts();
        assert_eq!(registers[8], (1 << 31) | 1); // A RAM recebe o valor lido de volta (W1C).
        assert!(pending.contains(31).unwrap());
        assert!(pending.contains(0).unwrap());
        assert!(!pending.contains(1).unwrap());
        assert_eq!(pending.contains(32), Err(GPIOError::InvalidPinIndex));
    }

    #[test]
    fn every_interrupt_mode_maps_to_the_c_registers() {
        let mut registers = [0_u32; 11];
        let gpio = GPIO {
            // SAFETY: `registers` está alinhado, vive até o fim do teste e é usado
            // só por ele; o construtor C não desreferencia a base.
            inner: unsafe { sys::rv32_gpio_new(registers.as_mut_ptr() as usize, 4) },
            pin_count: 4,
            _single_thread: PhantomData,
        };
        let mut pin = gpio.get(3).unwrap();
        for (mode, expected) in [
            (InterruptMode::RisingEdge, [8, 8, 0, 0]),
            (InterruptMode::FallingEdge, [8, 0, 8, 0]),
            (InterruptMode::BothEdges, [8, 8, 8, 0]),
            (InterruptMode::HighLevel, [8, 8, 0, 8]),
            (InterruptMode::LowLevel, [8, 0, 8, 8]),
            (InterruptMode::Disabled, [0, 0, 0, 0]),
        ] {
            pin.configure_interrupt(mode);
            assert_eq!(
                [registers[5], registers[6], registers[7], registers[10]],
                expected
            );
        }
    }
}
