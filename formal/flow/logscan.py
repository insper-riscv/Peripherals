"""Varredura de avisos nos logs das ferramentas."""

import re
from dataclasses import dataclass
from pathlib import Path

from flow.vhdl import load

WORD = re.compile(
    r"(^|[^A-Za-z0-9_])warnings?([^A-Za-z0-9_]|$)",
    re.IGNORECASE | re.ASCII,
)
SUMMARY = re.compile(
    r"warnings?: 0 (unique )?(messages|total)", re.IGNORECASE | re.ASCII
)
# O ABC imprime "Warning:" ao ler o arquivo AIGER que o SymbiYosys
# entrega a ele, para dizer quantas saídas lê como restrições (as
# suposições e o clock do passo clk2ff) ou que não há nenhuma. Elas
# descrevem o formato de arquivo da ferramenta, não o projeto nem as
# provas. Só valem para o abc-bmc3 e só nos logs do sby.
ABC_NOTES = re.compile(
    r"(engine_0: Warning: (The last (output is|[0-9]+ outputs are)"
    r" interpreted as (a )?constraints?\."
    r"|The network has no constraints\.))$"
)
ABC_ENGINE = "abc-bmc3"
GHDL_LOG = ".ghdl.log"


def _lines(text: str) -> list[str]:
    """Separa o texto em linhas, sem a vazia depois da última quebra."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


@dataclass(frozen=True)
class WarningScanner:
    """Acha, num log, as linhas com a palavra "warning".

    Um aviso é um erro: GHDL, Yosys e SymbiYosys avisam de código fora
    da norma ou no limite, e a correção é no código ou na prova, nunca
    em uma opção que esconda o aviso (``-Wno-*`` não é usado).

    A palavra vale inteira ou no plural, sem diferenciar maiúsculas
    (ghdl ":warning:", yosys "Warning:", sby "warning"). Um nome como
    warning_count não casa, porque o sublinhado faz parte da palavra, e
    o resumo "Warnings: 0 unique messages, 0 total" do Yosys é ignorado
    (zero avisos não é aviso). A única exceção, exata e só para o
    abc-bmc3, são as notas do ABC; o yices e o bitwuzla não têm exceção,
    e qualquer outra linha, em qualquer engine, ainda falha a execução.
    """

    engine: str

    def scan(self, log: Path) -> list[str]:
        """Linhas do log que são avisos, no formato ``número:texto``."""
        notes = self._ignores_abc_notes(log)
        found: list[str] = []
        for number, line in enumerate(_lines(load(log)), 1):
            numbered = f"{number}:{line}"
            if not WORD.search(line) or SUMMARY.search(numbered):
                continue
            if notes and ABC_NOTES.search(numbered):
                continue
            found.append(numbered)
        return found

    def _ignores_abc_notes(self, log: Path) -> bool:
        """Se as notas do ABC valem como exceção neste log."""
        return (
            self.engine == ABC_ENGINE
            and log.name.endswith(".log")
            and not log.name.endswith(GHDL_LOG)
        )
