"""Auxiliares compartilhados pelos testes cocotb."""

import logging
from collections.abc import Sequence


def check_equal(
    actual: object, expected: object, message: object = ""
) -> None:
    """Levanta AssertionError quando o obtido difere do esperado."""
    if actual != expected:
        raise AssertionError(f"{actual!r} != {expected!r}: {message}")


def check_true(condition: object, message: object = "") -> None:
    """Levanta AssertionError quando a condição é falsa."""
    if not condition:
        raise AssertionError(message)


def log_info(message: str) -> None:
    """Registra uma mensagem do testbench pelo logger do cocotb."""
    logging.getLogger("cocotb.tb").info("%s", message)


class Prng:
    """Gerador xorshift64 determinístico para vetores reproduzíveis.

    Oferece os poucos métodos que os testes usam, de modo que os vetores
    são os mesmos a cada execução, sem um gerador impróprio para
    criptografia.

    Parameters
    ----------
    seed : int
        Semente do gerador; zero é substituído por um.
    """

    MASK64 = (1 << 64) - 1

    def __init__(self, seed: int) -> None:
        self.state = seed or 1

    def _next(self) -> int:
        """Retorna a próxima palavra de 64 bits."""
        state = self.state
        state ^= (state << 13) & self.MASK64
        state ^= state >> 7
        state ^= (state << 17) & self.MASK64
        self.state = state
        return state

    def getrandbits(self, bits: int) -> int:
        """Retorna um inteiro com a largura de bits dada."""
        return self._next() & ((1 << bits) - 1)

    def randrange(self, stop: int) -> int:
        """Retorna um inteiro em [0, stop)."""
        return self._next() % stop

    def random(self) -> float:
        """Retorna um float em [0, 1)."""
        return (self._next() >> 11) / (1 << 53)

    def choice(self, items: Sequence[int]) -> int:
        """Retorna um item de uma sequência não vazia."""
        return items[self.randrange(len(items))]
