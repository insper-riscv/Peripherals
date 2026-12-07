"""O display com partição explícita (8 dígitos).

Partição 0,1,2,3/5,6: os dígitos 4 e 7 não estão em nenhum grupo,
então ficam apagados.
"""

from tests.python.unittests.display import partition as p

globals().update(p.tests(p.Layout(digits=8, groups=((0, 1, 2, 3), (5, 6)))))
