"""GPIO com partição explícita (gpio_tb).

Partição 0,1,2,3/5,6: o pino 4 não está em nenhum grupo, então fica off.
"""

from tests.python.unittests.GPIO import partition as p

globals().update(
    p.tests(
        p.Layout(
            pins=7,
            groups=((0, 1, 2, 3), (5, 6)),
            dirs="fffffff",
            lows="hhhhhhh",
        )
    )
)
