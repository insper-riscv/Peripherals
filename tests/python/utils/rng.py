"""Gerador com semente para os testes aleatorizados."""

import random


def seeded(seed: int) -> random.Random:
    """Retorna um gerador reproduzível para estímulo, não para segredos.

    Parameters
    ----------
    seed : int
        Semente que torna o estímulo idêntico a cada execução.

    Returns
    -------
    random.Random
        O gerador.
    """
    # Estímulo determinístico de teste, sem uso criptográfico.
    return random.Random(seed)
