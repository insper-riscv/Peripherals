use core::{error::Error, fmt};

/// Erros devolvidos pela API de GPIO.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GPIOError {
    /// O GPIO está indisponível na plataforma ou a quantidade de pinos é inválida.
    InvalidBuilder,
    /// O índice do pino está fora dos limites do GPIO.
    InvalidPinIndex,
    /// O pino não está configurado como saída e a escrita foi recusada.
    NotOutput,
}

impl fmt::Display for GPIOError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidBuilder => "GPIO is unavailable or its pin count is invalid.",
            Self::InvalidPinIndex => "Pin index out of bounds.",
            Self::NotOutput => "Configure the pin as an output before writing.",
        })
    }
}

impl Error for GPIOError {}
