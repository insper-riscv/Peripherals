"""O display com os dígitos de cada grupo em ordem inversa.

Partição 3,2,1,0/5,4.
"""

from tests.python.unittests.display import partition as p

globals().update(p.tests(p.Layout(digits=6, groups=((3, 2, 1, 0), (5, 4)))))
