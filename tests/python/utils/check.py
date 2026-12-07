"""Auxiliar de verificação para os testes cocotb."""


def check(condition: bool, message: str = "") -> None:
    """Falha o teste em execução se a condição não valer.

    Parameters
    ----------
    condition : bool
        A condição que deve valer.
    message : str
        Texto da falha.

    Raises
    ------
    AssertionError
        Se a condição for falsa.
    """
    if not condition:
        raise AssertionError(message)


def check_equal(got: int, want: int) -> None:
    """Falha o teste em execução se dois valores diferirem.

    Parameters
    ----------
    got : int
        O valor que o projeto produziu.
    want : int
        O valor que o teste espera.

    Raises
    ------
    AssertionError
        Se os valores diferirem.
    """
    if got != want:
        raise AssertionError(f"got {got:#x}, want {want:#x}")
