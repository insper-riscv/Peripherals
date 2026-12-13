//! Os handles de fonte e de claim do PLIC mantêm privados os IDs de fonte já validados.
//!
//! Os handles não são `Send` nem `Sync`; o acesso deve ser serializado com qualquer
//! chamador em C ou em interrupção.
#![no_std]

use core::{fmt, marker::PhantomData};
use insper_riscv_plic_sys as sys;

/// Erros devolvidos pelo driver do PLIC.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    /// O PLIC não existe na plataforma selecionada.
    Unavailable,
    /// O ID de fonte é zero ou excede a quantidade de fontes da plataforma.
    InvalidSource,
    /// A prioridade excede o máximo suportado pela plataforma.
    InvalidPriority,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unavailable => "PLIC unavailable on this platform.",
            Self::InvalidSource => "Source ID is outside the platform's range.",
            Self::InvalidPriority => "Priority exceeds the platform's supported range.",
        })
    }
}

impl core::error::Error for Error {}

/// Handle do controlador PLIC da plataforma.
#[derive(Debug)]
pub struct Plic {
    /// Handle C validado pelo construtor, com a quantidade de fontes e a prioridade máxima.
    inner: sys::Rv32Plic,
    /// Marca o tipo como não `Send` nem `Sync`, pois o hardware é único.
    _single_thread: PhantomData<*mut ()>,
}

impl Plic {
    /// Valida a configuração do PLIC gerada para a plataforma.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::Unavailable`] quando o PLIC não existe na plataforma.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let plic = Plic::new()?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new() -> Result<Self, Error> {
        // SAFETY: a função C só lê os metadados de plataforma gerados em tempo de compilação
        // e devolve um handle por valor, sem ponteiros que o chamador precise manter válidos.
        let inner = unsafe { sys::rv32_plic_platform_new() };
        // SAFETY: `inner` acabou de ser produzido por `rv32_plic_platform_new`, que é o handle
        // que `rv32_plic_valid` espera inspecionar.
        if !unsafe { sys::rv32_plic_valid(inner) } {
            return Err(Error::Unavailable);
        }
        Ok(Self {
            inner,
            _single_thread: PhantomData,
        })
    }

    /// Devolve o número de fontes; os IDs válidos começam em um.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let plic = Plic::new()?;
    /// let count = plic.source_count();
    /// # Ok(())
    /// # }
    /// ```
    pub fn source_count(&self) -> usize {
        self.inner.source_count
    }

    /// Valida um ID uma única vez e empresta o controlador para operações de fonte.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidSource`] quando `id` é zero ou maior que [`Plic::source_count`].
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// let mut source = plic.source(1)?;
    /// source.enable(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn source(&mut self, id: usize) -> Result<Source<'_>, Error> {
        Source::new(self, id)
    }

    /// Aceita um novo limiar, verificando sua faixa numérica, que depende da plataforma.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidPriority`] quando `priority` excede a prioridade máxima.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// plic.set_threshold(0)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_threshold(&mut self, priority: u32) -> Result<(), Error> {
        if priority > self.inner.max_priority {
            return Err(Error::InvalidPriority);
        }
        // SAFETY: `self.inner` veio do construtor validado, `priority` foi verificada contra
        // `max_priority` acima e `&mut self` serializa a escrita no registrador de limiar.
        unsafe { sys::rv32_plic_set_threshold(self.inner, priority) };
        Ok(())
    }

    /// Faz o claim de uma requisição pendente, mesmo abaixo do limiar. O token devolvido só
    /// pode ser concluído uma vez.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// if let Some(claim) = plic.claim() {
    ///     let source_id = claim.id();
    ///     // Atenda o periférico antes de concluir a interrupção.
    ///     claim.complete();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn claim(&mut self) -> Option<Claim<'_>> {
        // SAFETY: `self.inner` veio do construtor validado e `&mut self` serializa a leitura
        // do registrador de claim, que tem efeito colateral no hardware.
        let id = unsafe { sys::rv32_plic_claim(self.inner) };
        if id == 0 || id > self.source_count() {
            return None;
        }
        Some(Claim::new(self, id))
    }
}

/// Uma fonte validada, inseparável do seu controlador.
#[derive(Debug)]
pub struct Source<'a> {
    /// Controlador emprestado de forma exclusiva enquanto a fonte existir.
    plic: &'a mut Plic,
    /// ID da fonte, já validado no intervalo de um até a quantidade de fontes.
    id: usize,
}

impl<'a> Source<'a> {
    /// Valida um ID externo na fronteira de construção.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidSource`] quando `id` é zero ou maior que a quantidade de fontes.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// let source = insper_riscv_plic::Source::new(&mut plic, 1)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn new(plic: &'a mut Plic, id: usize) -> Result<Self, Error> {
        if id == 0 || id > plic.source_count() {
            return Err(Error::InvalidSource);
        }
        Ok(Self { plic, id })
    }

    /// Devolve o ID da fonte.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// assert_eq!(plic.source(1)?.id(), 1);
    /// # Ok(())
    /// # }
    /// ```
    pub fn id(&self) -> usize {
        self.id
    }

    /// Define uma nova prioridade. Zero desabilita a prioridade; os valores são verificados.
    ///
    /// # Errors
    ///
    /// Devolve [`Error::InvalidPriority`] quando `priority` excede a prioridade máxima.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// plic.source(1)?.set_priority(1)?;
    /// # Ok(())
    /// # }
    /// ```
    pub fn set_priority(&mut self, priority: u32) -> Result<(), Error> {
        if priority > self.plic.inner.max_priority {
            return Err(Error::InvalidPriority);
        }
        // SAFETY: o handle do controlador veio do construtor validado, `self.id` foi validado
        // em `Source::new` e `priority` foi verificada contra `max_priority` acima.
        unsafe { sys::rv32_plic_set_priority(self.plic.inner, self.id, priority) };
        Ok(())
    }

    /// Habilita ou desabilita uma fonte válida.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// plic.source(1)?.enable(true);
    /// # Ok(())
    /// # }
    /// ```
    pub fn enable(&mut self, enabled: bool) {
        // SAFETY: o handle do controlador veio do construtor validado, `self.id` foi validado
        // em `Source::new` e `&mut self` serializa a modificação do registrador de habilitação.
        unsafe { sys::rv32_plic_enable(self.plic.inner, self.id, enabled) };
    }

    /// Lê o bit de pendência da fonte sem fazer o claim.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// let pending = plic.source(1)?.pending();
    /// # Ok(())
    /// # }
    /// ```
    pub fn pending(&self) -> bool {
        // SAFETY: o handle do controlador veio do construtor validado, `self.id` foi validado
        // em `Source::new` e a leitura do registrador de pendência não tem efeito colateral.
        unsafe { sys::rv32_plic_pending(self.plic.inner, self.id) }
    }
}

/// Um claim não clonável emprestado do seu controlador. Chame `complete` após o atendimento.
/// Descartá-lo não conclui a requisição no hardware.
///
/// ```compile_fail
/// use insper_riscv_plic::Plic;
/// # fn example() -> Result<(), insper_riscv_plic::Error> {
/// let mut plic = Plic::new()?;
/// let Some(claim) = plic.claim() else { return Ok(()) };
/// claim.complete();
/// claim.complete(); // O token foi consumido, então concluir duas vezes é impossível.
/// # Ok(())
/// # }
/// ```
#[must_use = "service the interrupt and complete the claim"]
#[derive(Debug)]
pub struct Claim<'a> {
    /// Controlador emprestado de forma exclusiva até a conclusão do claim.
    plic: &'a mut Plic,
    /// ID da fonte que recebeu o claim, já validado contra a quantidade de fontes.
    id: usize,
}

impl<'a> Claim<'a> {
    /// Cria o token a partir de um ID já validado por `Plic::claim`.
    fn new(plic: &'a mut Plic, id: usize) -> Self {
        Self { plic, id }
    }

    /// Devolve o ID da fonte que recebeu o claim.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// if let Some(claim) = plic.claim() {
    ///     let id = claim.id();
    ///     claim.complete();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn id(&self) -> usize {
        self.id
    }

    /// Consome o claim e conclui somente aquela requisição.
    ///
    /// ```no_run
    /// use insper_riscv_plic::{Plic, Error};
    /// # fn example() -> Result<(), Error> {
    /// let mut plic = Plic::new()?;
    /// if let Some(claim) = plic.claim() {
    ///     claim.complete();
    /// }
    /// # Ok(())
    /// # }
    /// ```
    pub fn complete(self) {
        // SAFETY: o handle do controlador veio do construtor validado e `self.id` é o ID que o
        // próprio `Plic::claim` devolveu e validou; `self` é consumido, então a conclusão
        // ocorre uma única vez para este claim.
        unsafe { sys::rv32_plic_complete(self.plic.inner, self.id) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unconfigured_factory_is_safe() {
        assert!(matches!(Plic::new(), Err(Error::Unavailable)));
    }

    #[test]
    fn validated_sources_and_claims_preserve_register_protocol() {
        extern crate std;
        let mut words = std::vec![0_u32; 0x200008 / 4];
        let mut plic = Plic {
            // SAFETY: `words` cobre os 0x200008 bytes do bloco do PLIC (40 fontes, 3 bits de
            // prioridade), está alinhado a 4 bytes e vive mais que `plic`.
            inner: unsafe { sys::rv32_plic_new(words.as_mut_ptr() as usize, 40, 3) },
            _single_thread: PhantomData,
        };
        assert!(matches!(plic.source(0), Err(Error::InvalidSource)));
        assert!(matches!(plic.source(41), Err(Error::InvalidSource)));
        assert!(matches!(plic.source(usize::MAX), Err(Error::InvalidSource)));
        assert_eq!(
            plic.source(1).unwrap().set_priority(8),
            Err(Error::InvalidPriority)
        );
        plic.source(40).unwrap().set_priority(7).unwrap();
        assert_eq!(words[40], 7);
        {
            let mut source = plic.source(32).unwrap();
            source.enable(true);
            assert_eq!(words[0x2004 / 4], 1);
            source.enable(false);
            assert_eq!(words[0x2004 / 4], 0);
            words[0x1004 / 4] = 1;
            assert!(source.pending());
        }
        plic.set_threshold(2).unwrap();
        assert_eq!(words[0x200000 / 4], 2);
        assert_eq!(plic.set_threshold(8), Err(Error::InvalidPriority));
        assert!(plic.claim().is_none());
        words[0x200004 / 4] = 40;
        let claim = plic.claim().unwrap();
        assert_eq!(claim.id(), 40);
        claim.complete();
        assert_eq!(words[0x200004 / 4], 40);
        assert_eq!(plic.source_count(), 40);
    }
}
