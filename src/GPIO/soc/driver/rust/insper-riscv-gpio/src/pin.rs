use insper_riscv_gpio_sys as sys;

use crate::{error::GPIOError, gpio::GPIO};

/// Direção de um pino.
#[derive(Clone, Debug, Copy, PartialEq, Eq)]
pub enum Direction {
    /// O pino é entrada.
    Input,
    /// O pino é saída.
    Output,
}

/// Modo de geração de interrupção de um pino.
#[derive(Clone, Debug, Copy, PartialEq, Eq)]
pub enum InterruptMode {
    /// A interrupção do pino está desligada.
    Disabled,
    /// Interrompe na borda de subida.
    RisingEdge,
    /// Interrompe na borda de descida.
    FallingEdge,
    /// Interrompe nas duas bordas.
    BothEdges,
    /// Interrompe enquanto o nível está alto.
    HighLevel,
    /// Interrompe enquanto o nível está baixo.
    LowLevel,
}

/// Um pino numerado emprestado do seu GPIO. Nenhuma máscara ou deslocamento é exposto.
/// A validade do índice é estabelecida por `GPIO::get` e não muda depois.
/// Vários identificadores podem apontar para o mesmo pino, então a escrita ainda
/// confere a direção atual do hardware. Uma direção guardada em um tipo Rust ficaria
/// velha quando outro identificador, código C ou tratador de interrupção
/// reconfigurasse o pino.
pub struct Pin<'a> {
    idx: usize,
    gpio: &'a GPIO,
}

impl<'a> Pin<'a> {
    pub(crate) fn new(idx: usize, gpio: &'a GPIO) -> Self {
        Self { idx, gpio }
    }

    /// Devolve o índice do pino dentro do seu GPIO.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// let index = pin.index();
    /// # Ok(())
    /// # }
    /// ```
    pub fn index(&self) -> usize {
        self.idx
    }

    /// Configura a direção do pino.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.set_direction(Direction::Output);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_direction(&mut self, dir: Direction) {
        let dir = match dir {
            Direction::Input => sys::RV32_GPIO_INPUT,
            Direction::Output => sys::RV32_GPIO_OUTPUT_PIN,
        };
        // SAFETY: `GPIO::get` validou o índice contra a quantidade de pinos, o
        // handle do GPIO vem de um construtor validado e `Direction` é exaustivo.
        unsafe { sys::rv32_gpio_pin_direction(self.gpio.inner, self.idx, dir) };
    }

    /// Lê a direção atual do hardware, para que outro identificador do pino não
    /// deixe um valor guardado desatualizado.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// let direction = pin.direction();
    /// # Ok(())
    /// # }
    /// ```
    pub fn direction(&self) -> Direction {
        // SAFETY: o handle do GPIO vem de um construtor validado, e o pino emprestado
        // mantém o GPIO vivo durante a chamada, que apenas lê o registrador de direção.
        let outputs = unsafe { sys::rv32_gpio_get_direction(self.gpio.inner) };
        if outputs & (1_u32 << self.idx) != 0 {
            Direction::Output
        } else {
            Direction::Input
        }
    }

    /// Escreve o nível do pino, que precisa estar configurado como saída.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::NotOutput`] se o pino não for uma saída.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.set_direction(Direction::Output);
    /// pin.write(true)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, high: bool) -> Result<(), GPIOError> {
        self.require_output()?;
        // SAFETY: o índice foi validado por `GPIO::get`, o handle vem de um construtor
        // validado e a direção de saída acabou de ser conferida em `require_output`.
        unsafe { sys::rv32_gpio_pin_write(self.gpio.inner, self.idx, high) };
        Ok(())
    }

    /// Leva o pino ao nível alto.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::NotOutput`] se o pino não for uma saída.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.set_direction(Direction::Output);
    /// pin.set_high()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_high(&mut self) -> Result<(), GPIOError> {
        self.write(true)
    }

    /// Leva o pino ao nível baixo.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::NotOutput`] se o pino não for uma saída.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.set_direction(Direction::Output);
    /// pin.set_low()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_low(&mut self) -> Result<(), GPIOError> {
        self.write(false)
    }

    /// Inverte o nível do pino.
    ///
    /// # Errors
    ///
    /// Devolve [`GPIOError::NotOutput`] se o pino não for uma saída.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.set_direction(Direction::Output);
    /// pin.toggle()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn toggle(&mut self) -> Result<(), GPIOError> {
        self.require_output()?;
        // SAFETY: o índice foi validado por `GPIO::get`, o handle vem de um construtor
        // validado e a direção de saída acabou de ser conferida em `require_output`.
        unsafe { sys::rv32_gpio_pin_toggle(self.gpio.inner, self.idx) };
        Ok(())
    }

    /// Lê a entrada sincronizada, que pode atrasar duas bordas de clock em relação
    /// a uma mudança de saída.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// let level = pin.read();
    /// # Ok(())
    /// # }
    /// ```
    pub fn read(&self) -> bool {
        let mut high = false;
        // SAFETY: `&mut high` é um ponteiro de saída válido durante a chamada, o
        // índice foi validado por `GPIO::get` e o handle vem de um construtor validado.
        unsafe { sys::rv32_gpio_pin_read(self.gpio.inner, self.idx, &mut high) };
        high
    }

    /// Indica se o nível lido do pino é alto.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// let high = pin.is_high();
    /// # Ok(())
    /// # }
    /// ```
    pub fn is_high(&self) -> bool {
        self.read()
    }

    /// Indica se o nível lido do pino é baixo.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// let low = pin.is_low();
    /// # Ok(())
    /// # }
    /// ```
    pub fn is_low(&self) -> bool {
        !self.read()
    }

    /// Configura o modo de interrupção do pino.
    ///
    /// ```no_run
    /// use insper_riscv_gpio::{GPIO, GPIOError, Instance, Direction, InterruptMode};
    /// # fn example() -> Result<(), GPIOError> {
    /// let gpio = GPIO::from_platform(Instance::Switches)?;
    /// let mut pin = gpio.get(0)?;
    /// pin.configure_interrupt(InterruptMode::RisingEdge);
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure_interrupt(&mut self, mode: InterruptMode) {
        let mode = match mode {
            InterruptMode::Disabled => sys::RV32_GPIO_IRQ_DISABLED,
            InterruptMode::RisingEdge => sys::RV32_GPIO_IRQ_RISING_EDGE,
            InterruptMode::FallingEdge => sys::RV32_GPIO_IRQ_FALLING_EDGE,
            InterruptMode::BothEdges => sys::RV32_GPIO_IRQ_BOTH_EDGES,
            InterruptMode::HighLevel => sys::RV32_GPIO_IRQ_HIGH_LEVEL,
            InterruptMode::LowLevel => sys::RV32_GPIO_IRQ_LOW_LEVEL,
        };
        // SAFETY: o índice foi validado por `GPIO::get`, o handle vem de um construtor
        // validado e o modo é uma constante do driver C obtida de um `match` exaustivo.
        unsafe { sys::rv32_gpio_pin_irq_configure(self.gpio.inner, self.idx, mode) };
    }

    fn require_output(&self) -> Result<(), GPIOError> {
        if self.direction() == Direction::Output {
            Ok(())
        } else {
            Err(GPIOError::NotOutput)
        }
    }
}
