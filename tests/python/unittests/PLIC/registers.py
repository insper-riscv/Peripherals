"""Endereços de palavra dos registradores do PLIC, comuns aos testes."""

PENDING_BASE = 0x1000 // 4
ENABLE_BASE = 0x2000 // 4
THRESHOLD = 0x200000 // 4
CLAIM = 0x200004 // 4
MASK32 = 0xFFFFFFFF


def priority(source: int) -> int:
    """Devolve o endereço de palavra da prioridade de uma fonte.

    Parameters
    ----------
    source : int
        Identificador da fonte.

    Returns
    -------
    int
        O endereço de palavra.
    """
    return source


def pending_word(source: int) -> int:
    """Devolve o endereço da palavra pending que guarda uma fonte.

    Parameters
    ----------
    source : int
        Identificador da fonte.

    Returns
    -------
    int
        O endereço de palavra.
    """
    return PENDING_BASE + source // 32


def enable_word(source: int) -> int:
    """Devolve o endereço da palavra enable que guarda uma fonte.

    Parameters
    ----------
    source : int
        Identificador da fonte.

    Returns
    -------
    int
        O endereço de palavra.
    """
    return ENABLE_BASE + source // 32
