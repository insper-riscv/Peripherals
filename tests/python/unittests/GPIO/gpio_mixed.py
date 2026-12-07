"""Bloco GPIO com direções e polaridade fixas (gpio_tb).

Tem também um pino de saída desligado, mantido em seu nível inativo.
"""

from tests.python.unittests.GPIO import partition as p

globals().update(
    p.tests(
        p.Layout(
            pins=8,
            groups=((0, 1, 2, 3), (4, 5), (7,)),
            dirs="oooofioi",
            lows="hlhhlhlh",
        )
    )
)
