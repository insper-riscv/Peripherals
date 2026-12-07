//! FLASH escolhida pela plataforma, sem heap, endereços brutos nem deslocamentos de registradores.
//!
//! Os handles não são `Send` nem `Sync`. A configuração, inclusive dos tratadores de interrupção,
//! deve ser serializada por quem usa o crate.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_flash_sys as sys;

/// Erro das operações da FLASH.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// A plataforma ou o perfil selecionado não possui a FLASH.
    Unavailable,
    /// O índice da palavra está fora do buffer de página.
    InvalidWord,
    /// A FLASH está ocupada; a operação pode ser repetida quando ela terminar.
    Busy,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unavailable => "Peripheral unavailable on this platform/profile.",
            Self::InvalidWord => "Word index is outside the page buffer.",
            Self::Busy => "Flash is busy; retry when the operation completes.",
        })
    }
}
impl core::error::Error for Error {}

/// Handle do controlador de FLASH da plataforma.
#[derive(Debug)]
pub struct Flash {
    /// Descritor validado pelo construtor, usado em toda chamada ao driver em C.
    inner: sys::Rv32Flash,
    /// Marcador que torna o handle `!Send` e `!Sync`.
    _single_thread: PhantomData<*mut ()>,
}

/// Comando que a FLASH aceita.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Command {
    /// Apaga um setor.
    EraseSector,
    /// Programa uma página com o conteúdo do buffer.
    ProgramPage,
    /// Protege um setor contra escrita.
    ProtectSector,
    /// Remove a proteção de um setor.
    UnprotectSector,
}
impl Command {
    /// Converte o comando para a constante do driver em C.
    fn raw(self) -> sys::Rv32FlashCommand {
        match self {
            Self::EraseSector => sys::RV32_FLASH_ERASE_SECTOR,
            Self::ProgramPage => sys::RV32_FLASH_PROGRAM_PAGE,
            Self::ProtectSector => sys::RV32_FLASH_PROTECT_SECTOR,
            Self::UnprotectSector => sys::RV32_FLASH_UNPROTECT_SECTOR,
        }
    }
}

impl Flash {
    /// Constrói o handle com os metadados gerados da plataforma, sem reiniciar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver a FLASH.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let available = Flash::new();
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função em C só lê os metadados constantes da plataforma e devolve um
        // descritor por valor, sem acessar ponteiros do chamador.
        let inner = unsafe { sys::rv32_flash_platform_new() };
        // SAFETY: `inner` acabou de ser produzido por `rv32_flash_platform_new` e é só lido.
        if !unsafe { sys::rv32_flash_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }
    /// Devolve o tamanho da página de programação da FLASH, vindo dos metadados gerados.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let bytes = flash.page_bytes();
    /// # Ok(())
    /// # }
    /// ```
    pub fn page_bytes(&self) -> usize {
        self.inner.page_bytes
    }
    /// Verifica se há uma operação em andamento.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let busy = flash.busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn busy(&mut self) -> bool {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_flash_busy(self.inner) }
    }
    /// Verifica o sinalizador de operação recusada pelo hardware.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let refused = flash.refused();
    /// # Ok(())
    /// # }
    /// ```
    pub fn refused(&mut self) -> bool {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_flash_refused(self.inner) }
    }
    /// Valida uma vez o índice do buffer de página. Obter o handle não escreve na FLASH.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidWord`] se o índice estiver fora da página.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let mut word = flash.buffer_word(0)?;
    /// word.write(u32::MAX)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn buffer_word(&mut self, index: usize) -> Result<BufferWord<'_>, Error> {
        BufferWord::new(self, index)
    }
    /// Envia um comando à FLASH sem esperar a conclusão. O deslocamento é dentro da FLASH, não
    /// no MMIO. Apagar e programar devem ser executados fora dessa FLASH.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Busy`] se a FLASH não puder aceitar o comando agora.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// flash.submit(Command::ProgramPage, 0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn submit(&mut self, command: Command, byte_offset: u32) -> Result<(), Error> {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor, `command.raw()` é
        // uma constante de comando do driver e o `&mut self` serializa o acesso aos registradores.
        if unsafe { sys::rv32_flash_submit(self.inner, command.raw(), byte_offset) } {
            Ok(())
        } else {
            Err(Error::Busy)
        }
    }
    /// Configura a geração de eventos de conclusão e de recusa.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// flash.configure_interrupts(true, true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn configure_interrupts(&mut self, done: bool, refused: bool) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // evita configurações concorrentes pelo mesmo handle.
        unsafe { sys::rv32_flash_irq_configure(self.inner, done, refused) };
    }
    /// Confirma os eventos selecionados pelo protocolo W1C da FLASH.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// flash.acknowledge_interrupts(true, false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn acknowledge_interrupts(&mut self, done: bool, refused: bool) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_flash_irq_acknowledge(self.inner, done, refused) };
    }
    /// Lê os eventos pendentes sem limpá-los.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error, Command};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let (done, refused) = flash.pending_interrupts();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pending_interrupts(&mut self) -> (bool, bool) {
        // SAFETY: `self.inner` vem de um construtor que validou o descritor e a leitura dos
        // eventos pendentes não os limpa.
        let pending = unsafe { sys::rv32_flash_irq_pending(self.inner) };
        (pending & 1 != 0, pending & 2 != 0)
    }
}

/// Posição de palavra validada que empresta o controlador de FLASH. Nenhum MMIO bruto é exposto.
#[derive(Debug)]
pub struct BufferWord<'a> {
    /// Controlador emprestado de forma exclusiva enquanto a posição existir.
    flash: &'a mut Flash,
    /// Índice já conferido contra o tamanho da página.
    index: usize,
}

impl<'a> BufferWord<'a> {
    /// Valida um índice, medido em palavras de 32 bits dentro da página de programação.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidWord`] se o índice estiver fora da página.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, BufferWord, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let word = BufferWord::new(&mut flash, 0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(flash: &'a mut Flash, index: usize) -> Result<Self, Error> {
        if index >= flash.page_bytes() / 4 {
            return Err(Error::InvalidWord);
        }
        Ok(Self { flash, index })
    }

    /// Devolve o índice de palavra já validado.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// assert_eq!(flash.buffer_word(0)?.index(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn index(&self) -> usize {
        self.index
    }

    /// Preenche esta posição do buffer. Ocupada é um estado de execução e pode ser repetido.
    /// Preencha todas as palavras da página antes de enviar `ProgramPage`.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Busy`] se a FLASH estiver ocupada.
    ///
    /// ```no_run
    /// use insper_riscv_flash::{Flash, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut flash = Flash::new()?;
    /// let mut word = flash.buffer_word(0)?;
    /// word.write(u32::MAX)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, value: u32) -> Result<(), Error> {
        // SAFETY: o descritor em `self.flash.inner` foi validado no construtor e `self.index`
        // foi conferido contra o tamanho da página em `new`.
        if unsafe { sys::rv32_flash_buffer_word(self.flash.inner, self.index, value) } {
            Ok(())
        } else {
            Err(Error::Busy)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unconfigured_factory_is_safe() {
        assert!(matches!(Flash::new(), Err(Error::Unavailable)));
    }

    #[test]
    fn ffi_registers_boundaries_and_side_effect_contracts() {
        let mut words = [0_u32; 7];
        let mut flash = Flash {
            // SAFETY: `words` tem 7 palavras, o bastante para os registradores que o driver
            // acessa, e vive até o fim do teste, depois de todos os usos do descritor.
            inner: unsafe { sys::rv32_flash_new(words.as_mut_ptr() as usize, 256) },
            _single_thread: PhantomData,
        };
        assert_eq!(flash.page_bytes(), 256);
        flash.buffer_word(63).unwrap().write(123).unwrap();
        assert_eq!(words[3], 63);
        assert_eq!(words[4], 123);
        assert!(matches!(flash.buffer_word(64), Err(Error::InvalidWord)));
        assert!(matches!(
            flash.buffer_word(usize::MAX),
            Err(Error::InvalidWord)
        ));
        words[2] = 1;
        assert!(flash.busy());
        assert_eq!(flash.submit(Command::ProgramPage, 256), Err(Error::Busy));
        let mut word = flash.buffer_word(0).unwrap();
        assert_eq!(word.index(), 0);
        assert_eq!(word.write(0), Err(Error::Busy));
        // A mesma palavra válida volta a aceitar escrita quando o hardware limpa o ocupado.
        words[2] = 0;
        word.write(99).unwrap();
        assert_eq!(words[4], 99);
        words[2] = 4;
        assert!(flash.refused());
        flash.submit(Command::ProgramPage, 256).unwrap();
        assert_eq!(words[0], 3);
        assert_eq!(words[1], 256);
        flash.configure_interrupts(true, true);
        assert_eq!(words[5], 3);
        words[6] = 3;
        assert_eq!(flash.pending_interrupts(), (true, true));
        flash.acknowledge_interrupts(true, false);
        assert_eq!(words[6], 1);
    }
}
