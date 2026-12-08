//! LCD escolhido pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_lcd_sys as sys;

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

/// Instância do display LCD, associada a um endereço MMIO da plataforma.
///
/// O tipo não é `Send` nem `Sync`, pois o acesso aos registradores não é sincronizado.
#[derive(Debug)]
pub struct Lcd {
    inner: sys::Rv32Lcd,
    _single_thread: PhantomData<*mut ()>,
}

impl Lcd {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver nenhuma instância.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _device = Lcd::new()?;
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
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _device = Lcd::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C apenas consulta a tabela de instâncias da plataforma e
        // devolve um handle com base nula quando o índice não existe; não acessa MMIO.
        let inner = unsafe { sys::rv32_lcd_new(index) };

        // SAFETY: `inner` acabou de ser produzido pelo construtor em C e é passado por
        // valor; a validação só inspeciona o handle, sem acessar MMIO.
        if !unsafe { sys::rv32_lcd_valid(inner) } {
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
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _count = Lcd::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C só devolve o tamanho da tabela constante de instâncias.
        unsafe { sys::rv32_lcd_instance_count() }
    }

    /// Informa se a inicialização ou uma operação do LCD na fila está ativa.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _state = device.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_lcd_busy(self.inner) }
    }

    /// Informa se a inicialização do hardware está ativa.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _state = device.initializing();
    /// # Ok(())
    /// # }
    /// ```
    pub fn initializing(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_lcd_initializing(self.inner) }
    }

    /// Devolve o número de comandos e bytes de dados na fila.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _value = device.queue_level();
    /// # Ok(())
    /// # }
    /// ```
    pub fn queue_level(&mut self) -> u8 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_lcd_queue_level(self.inner) }
    }

    /// Habilita as interrupções de fila vazia.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.empty_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn empty_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_lcd_empty_interrupt(self.inner, enabled) };
    }

    /// Usa a linha de ocupado (busy) do LCD quando esta implementação a oferece.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.busy_polling(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy_polling(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_lcd_busy_polling(self.inner, enabled) };
    }

    /// Controla a saída de alimentação do LCD.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.power(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn power(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_lcd_power(self.inner, enabled) };
    }

    /// Controla a saída da luz de fundo do LCD.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.backlight(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn backlight(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_lcd_backlight(self.inner, enabled) };
    }

    /// Limpa apenas os sinalizadores de escrita descartada e de tempo esgotado (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_errors(&mut self) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede que outra
        // referência escreva no registrador de estado durante a chamada.
        unsafe { sys::rv32_lcd_clear_errors(self.inner) };
    }

    /// Enfileira um comando do controlador sem esperar.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _result = device.try_command(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_command(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só enfileira se houver espaço.
        if unsafe { sys::rv32_lcd_try_command(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira um caractere sem esperar.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _result = device.try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_write(&mut self, value: u8) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só enfileira se houver espaço.
        if unsafe { sys::rv32_lcd_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Enfileira a limpeza do display; o hardware aplica o atraso de execução necessário.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// let _result = device.clear();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear(&mut self) -> Result<(), Error> {
        self.try_command(1)
    }

    /// Enfileira uma posição validada para o display de 16 por 2.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_lcd::{Lcd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Lcd::new()?;
    /// device.set_cursor(insper_riscv_lcd::Cursor::new(0, 0)?)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_cursor(&mut self, position: Cursor) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // e `position` já foi validada (linha menor que 2 e coluna menor que 16).
        if unsafe {
            sys::rv32_lcd_cursor(self.inner, position.row as usize, position.column as usize)
        } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Posição validada no LCD de 16 por 2.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Cursor {
    row: u8,
    column: u8,
}

impl Cursor {
    /// Valida uma linha e uma coluna lógicas, sem endereços hexadecimais.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se a linha for maior ou igual a 2 ou a coluna
    /// for maior ou igual a 16.
    ///
    /// ```
    /// use insper_riscv_lcd::Cursor;
    /// assert!(Cursor::new(1, 15).is_ok());
    /// assert!(Cursor::new(2, 0).is_err());
    /// ```
    pub const fn new(row: usize, column: usize) -> Result<Self, Error> {
        if row < 2 && column < 16 {
            Ok(Self {
                row: row as u8,
                column: column as u8,
            })
        } else {
            Err(Error::OutOfRange)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Lcd::instance_count();

        if count == 0 {
            assert!(matches!(Lcd::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Lcd::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Lcd::instance(usize::MAX), Err(Error::Unavailable)));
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
        let mut inner = unsafe { sys::rv32_lcd_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: a base aponta para `registers`, alinhada a 4 bytes e viva até o fim do teste.
        assert!(unsafe { sys::rv32_lcd_valid(inner) });
        let mut device = Lcd {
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
