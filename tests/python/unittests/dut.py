"""Tipo do handle do projeto sob teste dos testes cocotb."""

from typing import Any

# O simulador resolve os sinais do projeto pelo nome quando o teste
# roda, então o handle não tem atributos que um verificador de tipos
# conheça: cada testbench lê e aciona as portas que sua entidade
# declara.
type Dut = Any

# Um sinal do projeto: seu valor é lido e acionado por `.value`.
type Signal = Any
