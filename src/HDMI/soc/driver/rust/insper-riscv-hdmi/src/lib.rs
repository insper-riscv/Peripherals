//! HDMI escolhido pela plataforma; nenhum endereço MMIO é necessário na aplicação.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_hdmi_sys as sys;

/// Erro das operações do HDMI.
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

/// Handle de uma instância do HDMI da plataforma.
#[derive(Debug)]
pub struct Hdmi {
    /// Descritor validado pelo construtor, usado em toda chamada ao driver em C.
    inner: sys::Rv32Hdmi,
    /// Marcador que torna o handle `!Send` e `!Sync`.
    _single_thread: PhantomData<*mut ()>,
}

impl Hdmi {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] se a plataforma não tiver o HDMI.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _device = Hdmi::new()?;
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
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _device = Hdmi::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função em C só consulta a tabela da plataforma com o índice e devolve um
        // descritor por valor; um índice inexistente produz um descritor inválido, sem acesso MMIO.
        let inner = unsafe { sys::rv32_hdmi_new(index) };

        // SAFETY: `inner` acabou de ser produzido por `rv32_hdmi_new` e é só lido.
        if !unsafe { sys::rv32_hdmi_valid(inner) } {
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
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _count = Hdmi::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função em C não recebe argumentos e só lê a tabela constante da plataforma.
        unsafe { sys::rv32_hdmi_instance_count() }
    }

    /// Habilita a exibição do framebuffer; a temporização do modo vem do perfil do hardware.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// device.enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_enable(self.inner, enabled) };
    }

    /// Nível sincronizado atual do sincronismo vertical.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.vertical_sync();
    /// # Ok(())
    /// # }
    /// ```
    pub fn vertical_sync(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_vertical_sync(self.inner) }
    }

    /// Intervalo sincronizado atual de apagamento vertical.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.vertical_blank();
    /// # Ok(())
    /// # }
    /// ```
    pub fn vertical_blank(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_vertical_blank(self.inner) }
    }

    /// Contador de quadros, incrementado no início do apagamento vertical.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.frame_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_count(&mut self) -> u32 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_frame_count(self.inner) }
    }

    /// Largura imutável do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.width();
    /// # Ok(())
    /// # }
    /// ```
    pub fn width(&mut self) -> u16 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_width(self.inner) }
    }

    /// Altura imutável do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.height();
    /// # Ok(())
    /// # }
    /// ```
    pub fn height(&mut self) -> u16 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_height(self.inner) }
    }

    /// Bits de armazenamento por pixel do framebuffer.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.pixel_bits();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pixel_bits(&mut self) -> u8 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_pixel_bits(self.inner) }
    }

    /// Bits armazenados por canal de cor.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.channel_bits();
    /// # Ok(())
    /// # }
    /// ```
    pub fn channel_bits(&mut self) -> u8 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_channel_bits(self.inner) }
    }

    /// Informa se este hardware oferece paleta indexada.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.indexed();
    /// # Ok(())
    /// # }
    /// ```
    pub fn indexed(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_indexed(self.inner) }
    }

    /// Capacidade do quadro em palavras, conferida contra a geometria imutável e a janela da
    /// plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _capacity = device.word_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn word_count(&mut self) -> usize {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_word_count(self.inner) }
    }

    /// Valida uma posição do framebuffer uma única vez e empresta o display a ela.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice não couber no quadro.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let mut word = device.framebuffer_word(0)?;
    /// word.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn framebuffer_word(&mut self, index: usize) -> Result<FramebufferWord<'_>, Error> {
        FramebufferWord::new(self, index)
    }

    /// Obtém as operações de paleta, apenas para um display indexado validado.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] se o hardware não tiver paleta indexada utilizável.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let mut palette = device.palette()?;
    /// palette.set(0, 0, 0, 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn palette(&mut self) -> Result<Palette<'_>, Error> {
        Palette::new(self)
    }

    /// Lê o modo de vídeo do hardware e a informação de polaridade dos sincronismos.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.mode();
    /// # Ok(())
    /// # }
    /// ```
    pub fn mode(&mut self) -> u32 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_mode(self.inner) }
    }

    /// Lê o clock de modo declarado; não é um clock do FPGA medido.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _value = device.pixel_clock_khz();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pixel_clock_khz(&mut self) -> u32 {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_pixel_clock_khz(self.inner) }
    }

    /// Interrupção do transmissor externo, ou HPD no caso de TMDS direto.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.transmitter_interrupt();
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmitter_interrupt(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_transmitter_interrupt(self.inner) }
    }

    /// Informa se o sequenciador de inicialização do transmissor está ativo.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.initializing();
    /// # Ok(())
    /// # }
    /// ```
    pub fn initializing(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_initializing(self.inner) }
    }

    /// Informa se a tabela de inicialização foi concluída.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.initialized();
    /// # Ok(())
    /// # }
    /// ```
    pub fn initialized(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_initialized(self.inner) }
    }

    /// Informa se uma escrita da tabela no transmissor não foi reconhecida (NACK).
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.initialization_nack();
    /// # Ok(())
    /// # }
    /// ```
    pub fn initialization_nack(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_initialization_nack(self.inner) }
    }

    /// Informa se este hardware inclui um sequenciador de inicialização do transmissor.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _state = device.has_initialization();
    /// # Ok(())
    /// # }
    /// ```
    pub fn has_initialization(&mut self) -> bool {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_has_initialization(self.inner) }
    }

    /// Habilita as interrupções de fim de quadro.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// device.frame_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn frame_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_frame_interrupt(self.inner, enabled) };
    }

    /// Habilita a interrupção externa ou as interrupções por borda de hot-plug.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// device.transmitter_irq_enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmitter_irq_enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_transmitter_irq_enable(self.inner, enabled) };
    }

    /// Limpa apenas os eventos de interrupção de quadro e de borda do transmissor.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// device.clear_events();
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self) {
        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        unsafe { sys::rv32_hdmi_clear_events(self.inner) };
    }

    /// Reinicia a tabela fornecida pela plataforma; o TMDS direto não tem transmissor externo
    /// para inicializar.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] se o hardware não tiver sequenciador de inicialização e
    /// [`Error::WouldBlock`] se o sequenciador não puder reiniciar agora.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Hdmi::new()?;
    /// let _result = device.restart_initialization();
    /// # Ok(())
    /// # }
    /// ```
    pub fn restart_initialization(&mut self) -> Result<(), Error> {
        if !self.has_initialization() {
            return Err(Error::Unsupported);
        }

        // SAFETY: `self.inner` vem de `instance`, que validou o descritor, e o `&mut self`
        // serializa o acesso aos registradores.
        if unsafe { sys::rv32_hdmi_restart_initialization(self.inner) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Palavra do framebuffer validada e atrelada ao seu display.
pub struct FramebufferWord<'a> {
    /// Display emprestado de forma exclusiva enquanto a palavra existir.
    device: &'a mut Hdmi,
    /// Índice já conferido contra a capacidade do quadro.
    index: usize,
}

impl<'a> FramebufferWord<'a> {
    /// Valida uma palavra numerada, sem expor o deslocamento no framebuffer.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] se o índice não couber no quadro.
    ///
    /// ```no_run
    /// use insper_riscv_hdmi::{Hdmi, FramebufferWord, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut display = Hdmi::new()?;
    /// let mut word = FramebufferWord::new(&mut display, 0)?;
    /// word.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Hdmi, index: usize) -> Result<Self, Error> {
        if index >= device.word_count() {
            return Err(Error::OutOfRange);
        }

        Ok(Self { device, index })
    }

    /// Escreve pixels empacotados; a geometria imutável impede que o índice se invalide.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_hdmi::Error> {
    /// let mut display = insper_riscv_hdmi::Hdmi::new()?;
    /// display.framebuffer_word(0)?.write(0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn write(&mut self, pixels: u32) {
        // SAFETY: `self.device.inner` vem de um display validado e `self.index` foi conferido
        // contra `word_count` em `new`, então a escrita fica dentro da janela do framebuffer.
        unsafe { sys::rv32_hdmi_write_word(self.device.inner, self.index, pixels) };
    }
}

/// Paleta indexada; o hardware de cor direta não consegue construir este handle.
pub struct Palette<'a> {
    /// Display emprestado de forma exclusiva enquanto a paleta existir.
    device: &'a mut Hdmi,
}

impl<'a> Palette<'a> {
    /// Valida uma única vez a disponibilidade da paleta e a largura imutável do canal.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unsupported`] se o display não for indexado ou se a largura do canal
    /// estiver fora de 1 a 10 bits.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_hdmi::Error> {
    /// let mut display = insper_riscv_hdmi::Hdmi::new()?;
    /// let _palette = insper_riscv_hdmi::Palette::new(&mut display)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(device: &'a mut Hdmi) -> Result<Self, Error> {
        if !device.indexed() || !(1..=10).contains(&device.channel_bits()) {
            return Err(Error::Unsupported);
        }

        Ok(Self { device })
    }

    /// Define uma das 256 entradas usando componentes RGB de zero a 255.
    ///
    /// ```no_run
    /// # fn example() -> Result<(), insper_riscv_hdmi::Error> {
    /// let mut display = insper_riscv_hdmi::Hdmi::new()?;
    /// display.palette()?.set(1, 255, 0, 0);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set(&mut self, index: u8, red: u8, green: u8, blue: u8) {
        // SAFETY: `self.device.inner` vem de um display validado, e `new` confirmou que ele é
        // indexado com largura de canal válida; `index` é `u8`, sempre dentro das 256 entradas.
        unsafe { sys::rv32_hdmi_palette_write(self.device.inner, index, red, green, blue) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Hdmi::instance_count();

        if count == 0 {
            assert!(matches!(Hdmi::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Hdmi::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Hdmi::instance(usize::MAX),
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
        // SAFETY: o índice máximo não existe na plataforma; a função em C devolve um descritor
        // por valor, sem acesso MMIO, e a base é redirecionada logo abaixo.
        let mut inner = unsafe { sys::rv32_hdmi_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;
        inner.framebuffer_offset = 131072;
        inner.window_bytes = 262144;
        // SAFETY: `inner` é só lido e sua base aponta para `registers`, que vive até o fim do teste.
        assert!(unsafe { sys::rv32_hdmi_valid(inner) });
        let mut device = Hdmi {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.vertical_sync());
        // SAFETY: o deslocamento 1 está dentro das 64 palavras de `registers`, alinhado e válido
        // para escrita.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.vertical_sync());
        // SAFETY: mesmo ponteiro e mesma justificativa da escrita anterior.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.vertical_sync());
    }
}
