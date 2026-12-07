#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///
"""Verificação formal dos periféricos com o SymbiYosys.

Cobre o CLINT, o PLIC, a saída HDMI, o áudio, o timer, a célula de
GPIO, a fila da UART, a UART, o console e os demais blocos de
``suite``, cada um com seus mutantes. Precisa de ghdl, yosys, sby e do
engine escolhido por FORMAL_ENGINE, todos presentes na imagem ci-vhdl.
Roda da raiz do repositório::

    FORMAL_ENGINE=bitwuzla uv run --script formal/run.py

FORMAL_ENGINE vale yices, bitwuzla (o padrão) ou abc-bmc3. Os dois
primeiros são solvers SMT do engine smtbmc; o abc-bmc3 é o
verificador de modelos limitado do ABC, que não tem indução nem cover
e por isso pula essas provas. FORMAL_TIMEOUT (segundos, 900 por
padrão) limita cada prova.

Além do relatório, a execução grava build/formal/result-<engine>.tsv,
com uma linha por prova e as colunas id, esperado (pass ou fail),
veredito (pass, fail, error ou skip), código de saída do sby,
milissegundos e rótulo. O formal/aggregate.sh junta esses arquivos
entre os engines.

Um aviso é um erro: toda saída do ghdl, do yosys e do sby (provas e
mutantes) passa por ``flow.logscan.WarningScanner``, e qualquer linha
com a palavra "warning" faz a execução falhar, com o arquivo e a
linha. As opções que escondem avisos (-Wno-*) não são usadas: a causa
do aviso se corrige no VHDL ou nas propriedades.
"""

import os
import sys
from pathlib import Path

from flow.formal import ENGINES, Formal, Layout, prepare
from flow.tools import FormalError, leave_virtualenv
from suite.plan import STEPS

INVALID_ENGINE = 2


def main() -> int:
    """Roda todas as provas e mutantes e devolve o código de saída."""
    leave_virtualenv()
    layout = Layout(Path(__file__).resolve().parents[1])
    prepare(layout)
    engine = os.environ.get("FORMAL_ENGINE", "bitwuzla")
    if engine not in ENGINES:
        print(
            "FORMAL_ENGINE must be yices, bitwuzla or abc-bmc3, "
            f"not '{engine}'",
            file=sys.stderr,
        )
        return INVALID_ENGINE
    formal = Formal(layout, engine, os.environ.get("FORMAL_TIMEOUT", "900"))
    try:
        for step in STEPS:
            step.run(formal)
    except FormalError:
        return 1
    return formal.finish()


if __name__ == "__main__":
    sys.exit(main())
