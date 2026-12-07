//! Periférico selecionado pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e os outros usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_sd_sys as sys;

/// Erros devolvidos pela API do periférico.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe nesta plataforma.
    Unavailable,
    /// A operação não é suportada por esta variante de hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar esta operação.
    WouldBlock,
    /// O orçamento limitado de espera por polling esgotou.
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

/// Uma instância do controlador SD selecionada pela plataforma.
/// Não é Send nem Sync: a configuração exige serialização com as interrupções.
#[derive(Debug)]
pub struct Sd {
    inner: sys::Rv32Sd,
    _single_thread: PhantomData<*mut ()>,
}

impl Sd {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o periférico.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _device = Sd::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma numerada a partir de zero, nunca um endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a instância não existir.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _device = Sd::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: o construtor C só valida o índice contra o mapa de plataforma e nunca
        // acessa o MMIO; um índice inválido resulta num handle inválido, rejeitado abaixo.
        let inner = unsafe { sys::rv32_sd_new(index) };

        // SAFETY: `inner` acabou de sair do construtor C e a função apenas inspeciona
        // os campos do handle, sem acessar o MMIO.
        if !unsafe { sys::rv32_sd_valid(inner) } {
            return Err(Error::Unavailable);
        }

        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Conta as instâncias geradas a partir do mapa de plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _count = Sd::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve a quantidade de instâncias do mapa de
        // plataforma, sem argumentos e sem acessar o MMIO.
        unsafe { sys::rv32_sd_instance_count() }
    }

    /// Indica se o motor de comandos está ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _state = device.command_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn command_busy(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_command_busy` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_command_busy(self.inner) }
    }

    /// Indica se o motor de dados está ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _state = device.data_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn data_busy(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_data_busy` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_data_busy(self.inner) }
    }

    /// Indica se o último comando terminou.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _state = device.command_done();
    /// # Ok(())
    /// # }
    /// ```
    pub fn command_done(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_command_done` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_command_done(self.inner) }
    }

    /// Indica se a última transferência de dados terminou.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _state = device.data_done();
    /// # Ok(())
    /// # }
    /// ```
    pub fn data_done(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_data_done` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_data_done(self.inner) }
    }

    /// Indica se o cartão sinaliza ocupado na linha de dados.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _state = device.card_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn card_busy(&mut self) -> bool {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_card_busy` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_card_busy(self.inner) }
    }

    /// Lê as flags persistentes de erro de comando e dados.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _value = device.errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn errors(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_errors` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_errors(self.inner) }
    }

    /// Limpa somente as flags CMD_DONE e DATA_DONE (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_clear_events` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_clear_events(self.inner) };
    }

    /// Limpa somente as flags de erro de comando e dados definidas (W1C).
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_errors(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_clear_errors` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_clear_errors(self.inner) };
    }

    /// Liga ou desliga o clock do cartão SD. A negociação com o cartão é separada.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.clock_enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn clock_enable(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_clock_enable` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_clock_enable(self.inner, enabled) };
    }

    /// Liga ou desliga o barramento largo de dados (4 bits). A negociação com o cartão é
    /// separada.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.wide_bus(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn wide_bus(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_wide_bus` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_wide_bus(self.inner, enabled) };
    }

    /// Habilita ou desabilita a interrupção de comando concluído. A negociação com o cartão
    /// é separada.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.command_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn command_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_command_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_command_interrupt(self.inner, enabled) };
    }

    /// Habilita ou desabilita a interrupção de dados concluídos. A negociação com o cartão é
    /// separada.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.data_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn data_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_data_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_data_interrupt(self.inner, enabled) };
    }

    /// Habilita ou desabilita a interrupção de erro. A negociação com o cartão é separada.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_error_interrupt` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_error_interrupt(self.inner, enabled) };
    }

    /// Aborta o motor de comando e dados e libera as linhas.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.abort();
    /// # Ok(())
    /// # }
    /// ```
    pub fn abort(&mut self) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_abort` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_abort(self.inner) };
    }

    /// Define o divisor do clock do SD para a etapa atual de negociação.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.set_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_divider(&mut self, value: u16) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_set_divider` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_set_divider(self.inner, value) };
    }

    /// Define um limite de espera do hardware, já validado, em clocks do SD.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// device.set_timeout(insper_riscv_sd::TimeoutCycles::new(100_000)?);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_timeout(&mut self, clocks: TimeoutCycles) {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_set_timeout` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_set_timeout(self.inner, clocks.value()) };
    }

    /// Envia um comando tipado; nenhuma suposição de sistema de arquivos ou de protocolo do
    /// cartão
    /// fica escondida.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se o motor ainda não puder aceitar o comando.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// use insper_riscv_sd::{CommandIndex, Response, DataDirection};
    /// let _result = device.command(CommandIndex::new(8)?, 0x1AA, Response::ShortChecked, false, DataDirection::None);
    /// # Ok(())
    /// # }
    /// ```
    pub fn command(
        &mut self,
        index: CommandIndex,
        argument: u32,
        response: Response,
        wait_busy: bool,
        data: DataDirection,
    ) -> Result<(), Error> {
        let response = match response {
            Response::None => 0,
            Response::ShortChecked => 1,
            Response::ShortUnchecked => 2,
            Response::Long => 3,
        };
        let data = match data {
            DataDirection::None => 0,
            DataDirection::Read => 1,
            DataDirection::Write => 2,
        };

        // SAFETY: o handle `self.inner` foi validado em `instance`, `&mut self` impede acesso
        // concorrente a ele, e o índice do comando, a resposta e a direção dos dados já foram
        // validados ou convertidos de enums.
        if unsafe {
            sys::rv32_sd_command(
                self.inner,
                index.value(),
                argument,
                response,
                wait_busy,
                data,
            )
        } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Lê a palavra 0 da última resposta.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _value = device.response0();
    /// # Ok(())
    /// # }
    /// ```
    pub fn response0(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_response0` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_response0(self.inner) }
    }

    /// Lê a palavra 1 da última resposta.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _value = device.response1();
    /// # Ok(())
    /// # }
    /// ```
    pub fn response1(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_response1` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_response1(self.inner) }
    }

    /// Lê a palavra 2 da última resposta.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _value = device.response2();
    /// # Ok(())
    /// # }
    /// ```
    pub fn response2(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_response2` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_response2(self.inner) }
    }

    /// Lê a palavra 3 da última resposta.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let _value = device.response3();
    /// # Ok(())
    /// # }
    /// ```
    pub fn response3(&mut self) -> u32 {
        // SAFETY: o handle `self.inner` foi validado em `instance` e `&mut self` impede acesso
        // concorrente a ele; `rv32_sd_response3` só acessa o MMIO desse handle.
        unsafe { sys::rv32_sd_response3(self.inner) }
    }

    /// Lê uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se a faixa passar das 128 palavras e
    /// [`Error::WouldBlock`] se o motor não estiver ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let mut words = [0; 4];
    /// let _result = device.read_buffer(0, &mut words);
    /// # Ok(())
    /// # }
    /// ```
    pub fn read_buffer(&mut self, first: usize, words: &mut [u32]) -> Result<(), Error> {
        if first > 128 || words.len() > 128 - first {
            return Err(Error::OutOfRange);
        }

        // SAFETY: `words` é um empréstimo exclusivo, então `as_mut_ptr` é válido para `words.len()`
        // palavras, e a faixa `first..first + len` foi conferida contra as 128 palavras do buffer.
        if unsafe { sys::rv32_sd_read_buffer(self.inner, first, words.as_mut_ptr(), words.len()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Escreve uma faixa limitada do buffer de bloco de 128 palavras enquanto o motor está ocioso.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se a faixa passar das 128 palavras e
    /// [`Error::WouldBlock`] se o motor não estiver ocioso.
    ///
    /// ```no_run
    /// use insper_riscv_sd::{Sd, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Sd::new()?;
    /// let words = [0; 4];
    /// let _result = device.write_buffer(0, &words);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write_buffer(&mut self, first: usize, words: &[u32]) -> Result<(), Error> {
        if first > 128 || words.len() > 128 - first {
            return Err(Error::OutOfRange);
        }

        // SAFETY: `words` é um empréstimo válido, então `as_ptr` é legível por `words.len()`
        // palavras, e a faixa `first..first + len` foi conferida contra as 128 palavras do buffer.
        if unsafe { sys::rv32_sd_write_buffer(self.inner, first, words.as_ptr(), words.len()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Um índice de comando validado uma vez antes de configurar o hardware.
/// ```compile_fail
/// let _ = insper_riscv_sd::CommandIndex(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CommandIndex(u8);

impl CommandIndex {
    /// Valida a faixa suportada, de 0 a 63, com limites inclusivos.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor passar de 63.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_sd::Error> {
    /// let value = insper_riscv_sd::CommandIndex::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value <= 63 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico validado.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_sd::Error> {
    /// let value = insper_riscv_sd::CommandIndex::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Um limite de espera em clocks do SD, validado uma vez antes de configurar o hardware.
/// ```compile_fail
/// let _ = insper_riscv_sd::TimeoutCycles(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TimeoutCycles(u32);

impl TimeoutCycles {
    /// Valida a faixa suportada, de 1 a 16777215 clocks, com limites inclusivos.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o valor estiver fora dessa faixa.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_sd::Error> {
    /// let value = insper_riscv_sd::TimeoutCycles::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok(())
    /// # }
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
    /// # fn main() -> Result<(), insper_riscv_sd::Error> {
    /// let value = insper_riscv_sd::TimeoutCycles::new(1)?;
    /// assert_eq!(value.value(), 1);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn value(self) -> u32 {
        self.0
    }
}

/// Formato de resposta aceito pelo motor de comando SD.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Response {
    /// Nenhuma resposta é esperada.
    None,
    /// Resposta curta com verificação de CRC.
    ShortChecked,
    /// Resposta curta sem verificação de CRC.
    ShortUnchecked,
    /// Resposta longa de 136 bits.
    Long,
}

/// Direção opcional da etapa de dados de 512 bytes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DataDirection {
    /// Sem etapa de dados.
    None,
    /// A etapa de dados lê do cartão.
    Read,
    /// A etapa de dados escreve no cartão.
    Write,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Sd::instance_count();

        if count == 0 {
            assert!(matches!(Sd::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Sd::instance(count), Err(Error::Unavailable)));
        assert!(matches!(Sd::instance(usize::MAX), Err(Error::Unavailable)));
    }
}

#[cfg(test)]
mod register_contract {
    use super::*;

    #[test]
    fn valid_handle_reads_the_bound_hardware_register() {
        let mut registers = [0u32; 64];
        // SAFETY: o construtor C só valida o índice e nunca acessa o MMIO; `usize::MAX`
        // é inválido de propósito e a base é trocada abaixo pelo vetor local.
        let mut inner = unsafe { sys::rv32_sd_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: `inner` é um handle local cuja base aponta para o vetor `registers`,
        // vivo durante todo o teste; a função apenas inspeciona os campos do handle.
        assert!(unsafe { sys::rv32_sd_valid(inner) });
        let mut device = Sd {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.command_busy());
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(6).write_volatile(u32::MAX) };
        assert!(device.command_busy());
        // SAFETY: o deslocamento fica dentro do vetor `registers` de 64 palavras, que
        // está alinhado e vivo; a escrita simula o registrador de hardware.
        unsafe { registers.as_mut_ptr().add(6).write_volatile(0) };
        assert!(!device.command_busy());
    }
}
