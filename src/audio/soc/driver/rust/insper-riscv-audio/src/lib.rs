//! Áudio escolhido pela plataforma; nenhum endereço MMIO da aplicação é necessário.
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_audio_sys as sys;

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

/// Instância do periférico de áudio, associada a um endereço MMIO da plataforma.
///
/// O tipo não é `Send` nem `Sync`, pois o acesso aos registradores não é sincronizado.
#[derive(Debug)]
pub struct Audio {
    inner: sys::Rv32Audio,
    _single_thread: PhantomData<*mut ()>,
}

impl Audio {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver nenhuma instância.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _device = Audio::new()?;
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
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _device = Audio::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C apenas consulta a tabela de instâncias da plataforma e
        // devolve um handle com base nula quando o índice não existe; não acessa MMIO.
        let inner = unsafe { sys::rv32_audio_new(index) };

        // SAFETY: `inner` acabou de ser produzido pelo construtor em C e é passado por
        // valor; a validação só inspeciona o handle, sem acessar MMIO.
        if !unsafe { sys::rv32_audio_valid(inner) } {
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
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _count = Audio::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C só devolve o tamanho da tabela constante de instâncias.
        unsafe { sys::rv32_audio_instance_count() }
    }

    /// Habilita a reprodução; a configuração do codec e a política de relógios continuam explícitas.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.playback(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn playback(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_playback(self.inner, enabled) };
    }

    /// Habilita a gravação; a configuração do codec e a política de relógios continuam explícitas.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.recording(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn recording(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_recording(self.inner, enabled) };
    }

    /// Habilita a interrupção de transmissão (fila de reprodução com espaço).
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.transmit_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmit_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_transmit_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de recepção (fila de gravação com amostra).
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.receive_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_receive_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção de erro (subexecução, estouro ou escrita descartada).
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de interrupções durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_error_interrupt(self.inner, enabled) };
    }

    /// Habilita os relógios de áudio; a política de relógios continua explícita.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.clocks(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn clocks(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_clocks(self.inner, enabled) };
    }

    /// Habilita o gerador de tom de teste.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.tone(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn tone(&mut self, enabled: bool) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de controle durante a leitura-modificação-escrita.
        unsafe { sys::rv32_audio_tone(self.inner, enabled) };
    }

    /// Informa se a fila de reprodução pode aceitar uma amostra.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _state = device.tx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn tx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_audio_tx_ready(self.inner) }
    }

    /// Informa se a fila de gravação contém uma amostra.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _state = device.rx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn rx_ready(&mut self) -> bool {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a leitura do registrador de estado não tem efeito colateral.
        unsafe { sys::rv32_audio_rx_ready(self.inner) }
    }

    /// Enfileira uma amostra com sinal; os canais esquerdo e direito se alternam.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] se a fila de reprodução estiver cheia.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _result = device.try_write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_write(&mut self, value: i32) -> Result<(), Error> {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente à fila; a função em C só escreve se houver espaço.
        if unsafe { sys::rv32_audio_try_write(self.inner, value) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Retira uma amostra com extensão de sinal da fila de gravação, se houver.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// if let Some(value) = device.try_read() {
    ///     let _ = value;
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn try_read(&mut self) -> Option<i32> {
        let mut value = 0;

        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // à fila e `&mut value` é um ponteiro válido e alinhado durante toda a chamada.
        if unsafe { sys::rv32_audio_try_read(self.inner, &mut value) } {
            Some(value)
        } else {
            None
        }
    }

    /// Limpa apenas os erros de subexecução da reprodução, estouro da gravação e escrita descartada.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.clear_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_errors(&mut self) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede que outra
        // referência escreva no registrador de estado durante a chamada.
        unsafe { sys::rv32_audio_clear_errors(self.inner) };
    }

    /// Lê a capacidade da fila de reprodução informada pelo hardware.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _value = device.playback_depth();
    /// # Ok(())
    /// # }
    /// ```
    pub fn playback_depth(&mut self) -> u16 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_audio_playback_depth(self.inner) }
    }

    /// Lê a capacidade da fila de gravação informada pelo hardware.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// let _value = device.recording_depth();
    /// # Ok(())
    /// # }
    /// ```
    pub fn recording_depth(&mut self) -> u16 {
        // SAFETY: `inner` veio do construtor validado e `&mut self` garante acesso
        // exclusivo; a função em C ainda revalida o handle antes de ler o registrador.
        unsafe { sys::rv32_audio_recording_depth(self.inner) }
    }

    /// Configura o passo do acumulador do relógio mestre, com os relógios desabilitados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_xck_step(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_xck_step(&mut self, value: u32) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_xck_step(self.inner, value) };
    }

    /// Configura o módulo do acumulador do relógio mestre, com os relógios desabilitados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_xck_modulus(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_xck_modulus(&mut self, value: u32) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_xck_modulus(self.inner, value) };
    }

    /// Configura o divisor de bit, com a reprodução e os relógios parados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_bit_divider(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_bit_divider(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_bit_divider(self.inner, value) };
    }

    /// Configura o número de bits por intervalo (slot), com a reprodução e os relógios parados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_slot_bits(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_slot_bits(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_slot_bits(self.inner, value) };
    }

    /// Configura o meio período do tom de teste, com a reprodução e os relógios parados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_tone_half_period(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_tone_half_period(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_tone_half_period(self.inner, value) };
    }

    /// Configura a amplitude do tom de teste, com a reprodução e os relógios parados.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_tone_amplitude(1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_tone_amplitude(&mut self, value: u16) {
        // SAFETY: `inner` veio do construtor validado e `&mut self` impede acesso
        // concorrente ao registrador de configuração durante a escrita.
        unsafe { sys::rv32_audio_set_tone_amplitude(self.inner, value) };
    }

    /// Seleciona uma largura de amostra tipada; mudanças de estado do hardware devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_audio::{Audio, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Audio::new()?;
    /// device.set_sample_width(insper_riscv_audio::SampleWidth::Bits16);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_sample_width(&mut self, width: SampleWidth) {
        let code = match width {
            SampleWidth::Bits16 => 0,
            SampleWidth::Bits24 => 1,
            SampleWidth::Bits32 => 2,
        };

        // SAFETY: `inner` veio do construtor validado, `&mut self` impede acesso concorrente
        // e `code` é um dos três códigos de largura (0, 1 ou 2) aceitos pelo hardware.
        unsafe { sys::rv32_audio_set_sample_width(self.inner, code) };
    }
}

/// Largura da palavra de amostra aceita pelo hardware de áudio.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SampleWidth {
    /// Amostras de 16 bits.
    Bits16,
    /// Amostras de 24 bits.
    Bits24,
    /// Amostras de 32 bits.
    Bits32,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Audio::instance_count();

        if count == 0 {
            assert!(matches!(Audio::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Audio::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Audio::instance(usize::MAX),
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
        let mut inner = unsafe { sys::rv32_audio_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;

        // SAFETY: a base aponta para `registers`, alinhada a 4 bytes e viva até o fim do teste.
        assert!(unsafe { sys::rv32_audio_valid(inner) });
        let mut device = Audio {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.tx_ready());
        // SAFETY: o índice 1 está dentro do vetor de 64 palavras e o ponteiro é válido
        // para escrita; a escrita volátil imita o registrador de estado do hardware.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.tx_ready());
        // SAFETY: mesmo ponteiro e índice da escrita anterior, ainda dentro do vetor.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.tx_ready());
    }
}
