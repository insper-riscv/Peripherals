"""O display com pontos decimais: 8 dígitos, grupos, ativo em baixo.

Partição 0,1,2,3/5,6; os dígitos 4 e 7 não estão em nenhum grupo.
"""

from tests.python.unittests.display import dp_checks as d

LAYOUT = d.DpLayout(digits=8, groups=((0, 1, 2, 3), (5, 6)), active_low=True)

globals().update(d.tests(LAYOUT))
