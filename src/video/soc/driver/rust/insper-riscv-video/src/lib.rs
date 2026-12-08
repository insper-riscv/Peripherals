//! Vídeo selecionado pela plataforma; a aplicação não precisa conhecer
//! endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com
//! os demais usuários do periférico.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_video_sys as sys;

/// Erros que as operações do vídeo podem devolver.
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

/// Alça de uma instância do controlador de vídeo.
///
/// Não é `Send` nem `Sync`: o acesso aos registradores é de uma única linha de
/// execução.
#[derive(Debug)]
pub struct Video {
    inner: sys::Rv32Video,
    _single_thread: PhantomData<*mut ()>,
}

impl Video {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tem instância 0.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _device = Video::new()?;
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
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _device = Video::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: `rv32_video_new` só consulta a tabela de bases da plataforma e
        // não acessa MMIO; um índice inexistente produz uma alça inválida, que
        // a validação logo abaixo rejeita.
        let inner = unsafe { sys::rv32_video_new(index) };

        // SAFETY: `inner` é um valor devolvido por `rv32_video_new` nesta mesma
        // função; `rv32_video_valid` só inspeciona a alça e não acessa MMIO.
        if !unsafe { sys::rv32_video_valid(inner) } {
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
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _count = Video::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função só devolve o tamanho da tabela constante da
        // plataforma, sem argumentos e sem acesso a MMIO.
        unsafe { sys::rv32_video_instance_count() }
    }

    /// Habilita a exibição do framebuffer; a temporização do modo vem do perfil
    /// de hardware.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio de `instance`, que validou a alça, e
        // `&mut self` garante que nenhuma outra referência a usa agora.
        unsafe { sys::rv32_video_enable(self.inner, enabled) };
    }

    /// Nível atual, já sincronizado, do sinal de sincronismo vertical.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _state = device.vertical_sync();
    /// # Ok(())
    /// # }
    /// ```
    pub fn vertical_sync(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_video_vertical_sync(self.inner) }
    }

    /// Intervalo atual, já sincronizado, de apagamento vertical.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _state = device.vertical_blank();
    /// # Ok(())
    /// # }
    /// ```
    pub fn vertical_blank(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de estado.
        unsafe { sys::rv32_video_vertical_blank(self.inner) }
    }

    /// Contador de quadros, incrementado no início do apagamento vertical.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _value = device.frame_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_count(&mut self) -> u32 {
        // SAFETY: alça validada em `instance`; a função apenas lê o contador de
        // quadros.
        unsafe { sys::rv32_video_frame_count(self.inner) }
    }

    /// Largura imutável do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _value = device.width();
    /// # Ok(())
    /// # }
    /// ```
    pub fn width(&mut self) -> u16 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de geometria.
        unsafe { sys::rv32_video_width(self.inner) }
    }

    /// Altura imutável do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _value = device.height();
    /// # Ok(())
    /// # }
    /// ```
    pub fn height(&mut self) -> u16 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de geometria.
        unsafe { sys::rv32_video_height(self.inner) }
    }

    /// Bits de armazenamento por pixel do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _value = device.pixel_bits();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pixel_bits(&mut self) -> u8 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de formato.
        unsafe { sys::rv32_video_pixel_bits(self.inner) }
    }

    /// Bits armazenados por canal de cor.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _value = device.channel_bits();
    /// # Ok(())
    /// # }
    /// ```
    pub fn channel_bits(&mut self) -> u8 {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de formato.
        unsafe { sys::rv32_video_channel_bits(self.inner) }
    }

    /// Informa se este hardware oferece uma paleta indexada.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _state = device.indexed();
    /// # Ok(())
    /// # }
    /// ```
    pub fn indexed(&mut self) -> bool {
        // SAFETY: alça validada em `instance`; a função apenas lê o registrador
        // de formato.
        unsafe { sys::rv32_video_indexed(self.inner) }
    }

    /// Capacidade do quadro, conferida contra a geometria imutável e contra a
    /// janela da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let _capacity = device.word_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn word_count(&mut self) -> usize {
        // SAFETY: alça validada em `instance`; a função só calcula a capacidade
        // a partir da geometria e da janela da plataforma.
        unsafe { sys::rv32_video_word_count(self.inner) }
    }

    /// Valida uma posição do framebuffer uma única vez e toma emprestado o
    /// vídeo.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice está fora do quadro.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let mut word = device.framebuffer_word(0)?;
    /// word.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn framebuffer_word(&mut self, index: usize) -> Result<FramebufferWord<'_>, Error> {
        FramebufferWord::new(self, index)
    }

    /// Obtém as operações de paleta somente para um vídeo indexado já
    /// validado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] se o hardware não é indexado ou se a
    /// largura do canal está fora de 1 a 10 bits.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Video::new()?;
    /// let mut palette = device.palette()?;
    /// palette.set(0, 0, 0, 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn palette(&mut self) -> Result<Palette<'_>, Error> {
        Palette::new(self)
    }
}

/// Palavra do framebuffer já validada e presa ao seu vídeo.
pub struct FramebufferWord<'a> {
    device: &'a mut Video,
    index: usize,
}

impl<'a> FramebufferWord<'a> {
    /// Valida uma palavra pelo seu número, sem expor o deslocamento no
    /// framebuffer.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice está fora do quadro.
    ///
    /// ```no_run
    /// use insper_riscv_video::{Video, FramebufferWord, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Video::new()?;
    /// let mut word = FramebufferWord::new(&mut display, 0)?;
    /// word.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Video, index: usize) -> Result<Self, Error> {
        if index >= device.word_count() {
            return Err(Error::OutOfRange);
        }

        Ok(Self { device, index })
    }

    /// Escreve pixels empacotados; a geometria imutável impede que o índice
    /// deixe de ser válido.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_video::Error> {
    /// let mut display = insper_riscv_video::Video::new()?;
    /// display.framebuffer_word(0)?.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, pixels: u32) {
        // SAFETY: a alça de `device` foi validada em `Video::instance`; o
        // índice foi conferido contra a capacidade em `new` e a geometria é
        // imutável, e o empréstimo exclusivo de `device` impede outro acesso.
        unsafe { sys::rv32_video_write_word(self.device.inner, self.index, pixels) };
    }
}

/// Paleta indexada; hardware de cor direta não consegue construir esta alça.
pub struct Palette<'a> {
    device: &'a mut Video,
}

impl<'a> Palette<'a> {
    /// Valida uma única vez a disponibilidade da paleta e a largura imutável
    /// do canal.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] se o hardware não é indexado ou se a
    /// largura do canal está fora de 1 a 10 bits.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_video::Error> {
    /// let mut display = insper_riscv_video::Video::new()?;
    /// let _palette = insper_riscv_video::Palette::new(&mut display)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Video) -> Result<Self, Error> {
        if !device.indexed() || !(1..=10).contains(&device.channel_bits()) {
            return Err(Error::Unsupported);
        }

        Ok(Self { device })
    }

    /// Define uma das 256 entradas com componentes RGB de zero a 255.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_video::Error> {
    /// let mut display = insper_riscv_video::Video::new()?;
    /// display.palette()?.set(1, 255, 0, 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set(&mut self, index: u8, red: u8, green: u8, blue: u8) {
        // SAFETY: a alça de `device` foi validada em `Video::instance` e o
        // hardware indexado, com canal de 1 a 10 bits, foi conferido em `new`;
        // o empréstimo exclusivo de `device` impede outro acesso.
        unsafe { sys::rv32_video_palette_write(self.device.inner, index, red, green, blue) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Video::instance_count();

        if count == 0 {
            assert!(matches!(Video::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Video::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Video::instance(usize::MAX),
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
        // SAFETY: `rv32_video_new` só consulta a tabela da plataforma e não
        // acessa MMIO; a base é trocada logo abaixo por um vetor local.
        let mut inner = unsafe { sys::rv32_video_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;
        inner.framebuffer_offset = 131072;
        inner.window_bytes = 262144;
        // SAFETY: `rv32_video_valid` só inspeciona a alça, cuja base aponta para o
        // vetor local alinhado.
        assert!(unsafe { sys::rv32_video_valid(inner) });
        let mut device = Video {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.vertical_sync());
        // SAFETY: o índice 1 está dentro do vetor de 64 palavras, que vive até o
        // fim do teste e não é referenciado por outra referência mutável.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.vertical_sync());
        // SAFETY: mesmo vetor e mesmo índice válido da escrita anterior.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.vertical_sync());
    }
}
