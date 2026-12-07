"""As verificações genéricas de grupo, com pontos decimais (8 dígitos).

Partição 0,1,2,3/5,6 com has_dp: o_hex tem 8 bits por dígito e o
ponto de cada dígito fica apagado enquanto nenhum ponto é escrito.
"""

from tests.python.unittests.display import partition as p

globals().update(
    p.tests(p.Layout(digits=8, groups=((0, 1, 2, 3), (5, 6)), has_dp=True))
)
