"""O display com um dígito em um grupo (partição 1).

Os outros cinco dígitos não estão em nenhum grupo e ficam apagados.
"""

from tests.python.unittests.display import partition as p

globals().update(p.tests(p.Layout(digits=6, groups=((1,),))))
