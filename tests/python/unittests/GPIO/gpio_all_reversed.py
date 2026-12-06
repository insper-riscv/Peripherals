"""GPIO com os pinos listados em ordem inversa (gpio_tb).

Partição 5,4,3,2,1,0: um grupo cujo bit k é o pino 5 - k.
"""

from tests.python.unittests.GPIO import partition as p

globals().update(
    p.tests(
        p.Layout(
            pins=6, groups=((5, 4, 3, 2, 1, 0),), dirs="ffffff", lows="hhhhhh"
        )
    )
)
