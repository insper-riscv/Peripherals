//! GPIO e pinos numerados sustentados pelo driver C e pelo mapa de plataforma gerado.
//! Não são necessários heap, biblioteca padrão, endereços nem deslocamentos de registradores.
#![no_std]

/// Erros da API de GPIO.
pub mod error;
/// Acesso a um grupo de GPIO e ao instantâneo de interrupções.
pub mod gpio;
/// Pinos numerados emprestados de um GPIO.
pub mod pin;

pub use error::GPIOError;
pub use gpio::{GPIO, Instance, Interrupts};
pub use pin::{Direction, InterruptMode, Pin};
