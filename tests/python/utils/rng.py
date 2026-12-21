"""Gerador com semente para os testes aleatorizados."""

import logging
import os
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


SEED_ENV = "TEST_SEED"
SEED_BITS = 32


def session_seed(label: str) -> random.Random:
    """Retorna um gerador de semente nova, ou fixada por ``TEST_SEED``.

    A semente é registrada no log em toda execução, para que uma falha
    encontrada em CI seja reproduzida com ``TEST_SEED=<valor>``.

    Parameters
    ----------
    label : str
        Nome do teste, escrito no log junto da semente.

    Returns
    -------
    random.Random
        O gerador, semeado com o valor registrado.
    """
    text = os.environ.get(SEED_ENV)
    if text:
        seed = int(text, 0)
    else:
        # Estímulo de teste, sem uso criptográfico.
        seed = random.SystemRandom().getrandbits(SEED_BITS)
    logging.getLogger("cocotb.tb").info(
        "%s: %s=%d (repita com %s=%d)", label, SEED_ENV, seed, SEED_ENV, seed
    )
    return random.Random(seed)  # noqa: S311
