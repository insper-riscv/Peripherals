//! ETH selecionado pela plataforma; a aplicação não precisa de endereços MMIO.
//!
//! A configuração deve ser serializada com os tratadores de interrupção e com os demais usuários.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_eth_sys as sys;

/// Erros devolvidos pelo driver do Ethernet.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O periférico não existe na plataforma selecionada.
    Unavailable,
    /// A operação não é suportada por esta variante de hardware.
    Unsupported,
    /// O valor está fora da faixa suportada.
    OutOfRange,
    /// O hardware ainda não pode aceitar a operação.
    WouldBlock,
    /// O orçamento limitado de polling expirou.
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

/// Handle de um MAC Ethernet da plataforma.
#[derive(Debug)]
pub struct Ethernet {
    /// Handle C validado pelo construtor, com a base MMIO e o tamanho dos buffers de TX e RX.
    inner: sys::Rv32Eth,
    /// Marca o tipo como não `Send` nem `Sync`, pois o hardware é compartilhado.
    _single_thread: PhantomData<*mut ()>,
}

impl Ethernet {
    /// Constrói a instância padrão da plataforma sem habilitar o hardware.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando a plataforma não tem nenhum MAC Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _device = Ethernet::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        Self::instance(0)
    }

    /// Seleciona uma instância da plataforma pelo índice, que começa em zero; nunca um endereço.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando `index` não existe no mapa da plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _device = Ethernet::instance(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance(index: usize) -> Result<Self, Error> {
        // SAFETY: a função C só consulta o mapa de plataforma gerado e devolve um handle por
        // valor; um índice inexistente produz um handle inválido, sem acessar o hardware.
        let inner = unsafe { sys::rv32_eth_new(index) };

        // SAFETY: `inner` acabou de ser produzido por `rv32_eth_new`, que é o handle que
        // `rv32_eth_valid` espera inspecionar.
        if !unsafe { sys::rv32_eth_valid(inner) } {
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
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _count = Ethernet::instance_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn instance_count() -> usize {
        // SAFETY: a função C só devolve uma constante do mapa de plataforma gerado e não
        // acessa o hardware.
        unsafe { sys::rv32_eth_instance_count() }
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.enable_receive(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable_receive(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_enable_receive(self.inner, enabled) };
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.promiscuous(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn promiscuous(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_promiscuous(self.inner, enabled) };
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.broadcast(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn broadcast(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_broadcast(self.inner, enabled) };
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.multicast(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn multicast(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_multicast(self.inner, enabled) };
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.accept_errors(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn accept_errors(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_accept_errors(self.inner, enabled) };
    }

    /// Controla esta opção do MAC; as mudanças de configuração devem ser serializadas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.hold_phy_reset(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn hold_phy_reset(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de controle feita por este handle.
        unsafe { sys::rv32_eth_hold_phy_reset(self.inner, enabled) };
    }

    /// Solicita o reinício do MAC; o hardware limpa os registradores e as filas.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.reset();
    /// # Ok(())
    /// # }
    /// ```
    pub fn reset(&mut self) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // no registrador de controle que dispara o reinício.
        unsafe { sys::rv32_eth_reset(self.inner) };
    }

    /// Lê o estado atual do hardware sem limpar eventos.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _state = device.tx_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn tx_busy(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do registrador de status
        // não limpa eventos; `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_tx_busy(self.inner) }
    }

    /// Lê o estado atual do hardware sem limpar eventos.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _state = device.rx_ready();
    /// # Ok(())
    /// # }
    /// ```
    pub fn rx_ready(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do registrador de status
        // não limpa eventos; `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_rx_ready(self.inner) }
    }

    /// Lê o estado atual do hardware sem limpar eventos.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _state = device.mdio_busy();
    /// # Ok(())
    /// # }
    /// ```
    pub fn mdio_busy(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do registrador de status
        // não limpa eventos; `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_mdio_busy(self.inner) }
    }

    /// Lê o estado atual do hardware sem limpar eventos.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _state = device.phy_interrupt();
    /// # Ok(())
    /// # }
    /// ```
    pub fn phy_interrupt(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do registrador de status
        // não limpa eventos; `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_phy_interrupt(self.inner) }
    }

    /// Lê o estado atual do hardware sem limpar eventos.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _state = device.mdio_no_ack();
    /// # Ok(())
    /// # }
    /// ```
    pub fn mdio_no_ack(&mut self) -> bool {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do registrador de status
        // não limpa eventos; `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_mdio_no_ack(self.inner) }
    }

    /// Evento RX_FRAME do IRQ_STATUS: quadro recebido e entregue ao buffer.
    pub const EVENT_RX_FRAME: u32 = 1 << 0;
    /// Evento TX_DONE do IRQ_STATUS: quadro enviado.
    pub const EVENT_TX_DONE: u32 = 1 << 1;
    /// Evento ERROR do IRQ_STATUS: quadro com erro ou operação recusada.
    pub const EVENT_ERROR: u32 = 1 << 2;
    /// Evento MDIO_DONE do IRQ_STATUS: transação MDIO concluída.
    pub const EVENT_MDIO_DONE: u32 = 1 << 3;

    /// Reconhece só os eventos W1C pedidos em `events` (`EVENT_*` combinados com OU).
    ///
    /// O nível do PHY não é W1C e os bits fora dos quatro eventos são ignorados; os eventos
    /// não pedidos continuam marcados.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.clear_events(Ethernet::EVENT_RX_FRAME);
    /// # Ok(())
    /// # }
    /// ```
    pub fn clear_events(&mut self, events: u32) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a escrita
        // W1C no registrador de status feita por este handle.
        unsafe { sys::rv32_eth_clear_events(self.inner, events) };
    }

    /// Habilita esta fonte de interrupção do Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.receive_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_eth_receive_interrupt(self.inner, enabled) };
    }

    /// Habilita esta fonte de interrupção do Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.transmit_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmit_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_eth_transmit_interrupt(self.inner, enabled) };
    }

    /// Habilita esta fonte de interrupção do Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.error_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn error_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_eth_error_interrupt(self.inner, enabled) };
    }

    /// Habilita esta fonte de interrupção do Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.mdio_interrupt(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn mdio_interrupt(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_eth_mdio_interrupt(self.inner, enabled) };
    }

    /// Habilita esta fonte de interrupção do Ethernet.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.phy_irq_enable(false);
    /// # Ok(())
    /// # }
    /// ```
    pub fn phy_irq_enable(&mut self, enabled: bool) {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a
        // modificação do registrador de habilitação de interrupção feita por este handle.
        unsafe { sys::rv32_eth_phy_irq_enable(self.inner, enabled) };
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.transmitted_frames();
    /// # Ok(())
    /// # }
    /// ```
    pub fn transmitted_frames(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_transmitted_frames(self.inner) }
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.received_frames();
    /// # Ok(())
    /// # }
    /// ```
    pub fn received_frames(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_received_frames(self.inner) }
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.crc_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn crc_errors(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_crc_errors(self.inner) }
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.phy_errors();
    /// # Ok(())
    /// # }
    /// ```
    pub fn phy_errors(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_phy_errors(self.inner) }
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.dropped_frames();
    /// # Ok(())
    /// # }
    /// ```
    pub fn dropped_frames(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_dropped_frames(self.inner) }
    }

    /// Lê este contador de quadros do hardware sem zerá-lo.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.filtered_frames();
    /// # Ok(())
    /// # }
    /// ```
    pub fn filtered_frames(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e a leitura do contador não o zera;
        // `&mut self` serializa o acesso deste handle.
        unsafe { sys::rv32_eth_filtered_frames(self.inner) }
    }

    /// Comprimento do quadro pronto, sem o FCS.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.receive_length();
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive_length(&mut self) -> u32 {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a leitura do
        // registrador de comprimento feita por este handle.
        unsafe { sys::rv32_eth_receive_length(self.inner) }
    }

    /// Resultado da última leitura MDIO concluída.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _value = device.mdio_data();
    /// # Ok(())
    /// # }
    /// ```
    pub fn mdio_data(&mut self) -> u16 {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a leitura do
        // registrador de dados MDIO feita por este handle.
        unsafe { sys::rv32_eth_mdio_data(self.inner) }
    }

    /// Define os seis octetos na ordem do fio, sem conversões dependentes do endianness do host.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// device.set_mac([2, 0, 0, 0, 0, 1]);
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_mac(&mut self, address: [u8; 6]) {
        // SAFETY: `self.inner` veio do construtor validado e `address` é uma matriz de exatamente
        // seis bytes, o que a função C lê, válida durante toda a chamada.
        unsafe { sys::rv32_eth_set_mac(self.inner, address.as_ptr()) };
    }

    /// Enfileira um quadro; o hardware completa o preenchimento e o FCS e não espera a conclusão.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando o quadro é vazio ou maior que o buffer de TX e
    /// [`Error::WouldBlock`] quando o hardware não aceita o quadro agora.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let _result = device.send(&[0xFF; 60]);
    /// # Ok(())
    /// # }
    /// ```
    pub fn send(&mut self, frame: &[u8]) -> Result<(), Error> {
        if frame.is_empty() || frame.len() > self.inner.tx_words as usize * 4 {
            return Err(Error::OutOfRange);
        }

        // SAFETY: `self.inner` veio do construtor validado, `frame` é um slice válido para
        // leitura de `frame.len()` bytes e o tamanho foi limitado ao buffer de TX acima.
        if unsafe { sys::rv32_eth_send(self.inner, frame.as_ptr(), frame.len()) } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Copia e libera um quadro pronto; um destino curto o deixa pendente.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando o quadro pronto não cabe em `frame` ou excede o
    /// buffer de RX e [`Error::WouldBlock`] quando o hardware não entrega o quadro agora.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let mut frame = [0; 1536];
    /// let _received = device.receive(&mut frame)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn receive(&mut self, frame: &mut [u8]) -> Result<Option<usize>, Error> {
        if !self.rx_ready() {
            return Ok(None);
        }

        let required = self.receive_length() as usize;

        if required > frame.len() || required > self.inner.rx_words as usize * 4 {
            return Err(Error::OutOfRange);
        }

        let mut length = 0;

        // SAFETY: `self.inner` veio do construtor validado, `frame` é um slice válido para
        // escrita de `frame.len()` bytes e `length` é uma variável local válida para escrita.
        if unsafe {
            sys::rv32_eth_receive(self.inner, frame.as_mut_ptr(), frame.len(), &mut length)
        } {
            Ok(Some(length))
        } else {
            Err(Error::WouldBlock)
        }
    }

    /// Inicia uma transação MDIO da Cláusula 22 sem esperar indefinidamente.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::WouldBlock`] quando o controlador MDIO está ocupado.
    ///
    /// ```no_run
    /// use insper_riscv_eth::{Ethernet, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut device = Ethernet::new()?;
    /// let phy = insper_riscv_eth::PhyAddress::new(16)?;
    /// let register = insper_riscv_eth::PhyRegister::new(1)?;
    /// let _result = device.mdio_start(phy, register, None);
    /// # Ok(())
    /// # }
    /// ```
    pub fn mdio_start(
        &mut self,
        phy: PhyAddress,
        register: PhyRegister,
        write: Option<u16>,
    ) -> Result<(), Error> {
        // SAFETY: `self.inner` veio do construtor validado e `phy` e `register` foram validados
        // nos construtores `PhyAddress::new` e `PhyRegister::new` dentro da faixa de 0 a 31.
        if unsafe {
            sys::rv32_eth_mdio_start(
                self.inner,
                phy.value(),
                register.value(),
                write.is_some(),
                write.unwrap_or(0),
            )
        } {
            Ok(())
        } else {
            Err(Error::WouldBlock)
        }
    }
}

/// Um valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_eth::PhyAddress(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PhyAddress(u8);

impl PhyAddress {
    /// Valida a faixa inclusiva suportada.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando `value` excede 31.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_eth::Error> {
    /// let value = insper_riscv_eth::PhyAddress::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value <= 31 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico já validado.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_eth::Error> {
    /// let value = insper_riscv_eth::PhyAddress::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

/// Um valor validado uma única vez antes de configurar o hardware.
///
/// ```compile_fail
/// let _ = insper_riscv_eth::PhyRegister(0);
/// ```
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PhyRegister(u8);

impl PhyRegister {
    /// Valida a faixa inclusiva suportada.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::OutOfRange`] quando `value` excede 31.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_eth::Error> {
    /// let value = insper_riscv_eth::PhyRegister::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn new(value: u8) -> Result<Self, Error> {
        if value <= 31 {
            Ok(Self(value))
        } else {
            Err(Error::OutOfRange)
        }
    }

    /// Devolve o valor numérico já validado.
    ///
    /// ```
    /// # fn main() -> Result<(), insper_riscv_eth::Error> {
    /// let value = insper_riscv_eth::PhyRegister::new(0)?;
    /// assert_eq!(value.value(), 0);
    /// # Ok(())
    /// # }
    /// ```
    pub const fn value(self) -> u8 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_platform_is_rejected_before_mmio() {
        let count = Ethernet::instance_count();

        if count == 0 {
            assert!(matches!(Ethernet::new(), Err(Error::Unavailable)));
        }

        assert!(matches!(Ethernet::instance(count), Err(Error::Unavailable)));
        assert!(matches!(
            Ethernet::instance(usize::MAX),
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
        // SAFETY: `usize::MAX` não existe no mapa de plataforma, então a função C só devolve
        // um handle inválido, sem acessar o hardware; a base é ajustada logo abaixo.
        let mut inner = unsafe { sys::rv32_eth_new(usize::MAX) };
        inner.base = registers.as_mut_ptr() as usize;
        inner.tx_words = 512;
        inner.rx_words = 512;
        // SAFETY: `inner` é um handle por valor com a base apontando para `registers`, que
        // vive até o fim do teste.
        assert!(unsafe { sys::rv32_eth_valid(inner) });
        let mut device = Ethernet {
            inner,
            _single_thread: PhantomData,
        };
        assert!(!device.tx_busy());
        // SAFETY: o índice 1 está dentro dos 64 registradores de `registers`, que é uma
        // matriz alinhada de `u32` válida para escrita.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(u32::MAX) };
        assert!(device.tx_busy());
        // SAFETY: mesmo índice 1, ainda dentro de `registers`.
        unsafe { registers.as_mut_ptr().add(1).write_volatile(0) };
        assert!(!device.tx_busy());
    }
}
