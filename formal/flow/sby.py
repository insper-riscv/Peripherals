"""O arquivo .sby de uma prova e o veredito do SymbiYosys."""

from dataclasses import dataclass

from flow.model import Proof

SBY_PASS = 0
SBY_FAIL = 2
SBY_ERROR = 16
ABC_ENGINE = "abc-bmc3"
# O ABC recusa projeto sem registradores (a unidade de trap é
# combinacional): é uma prova que o engine não faz, não uma falha dele.
COMBINATIONAL = "Does not work for combinational networks"
# memory_map transforma a memória pequena da fila da UART em
# registradores: os engines SMT (o yices acima de tudo) levam muito mais
# tempo em projeto com array que no mesmo projeto com registradores. Uma
# fila de 3 palavras tem um multiplexador de leitura para 4 endereços, e
# o ramo do quarto não tem driver (os ponteiros nunca chegam nele), o
# que o SymbiYosys avisa como fio sem driver; o setundef dá zero a ele.
SMT_SCRIPT = "tribuf -formal\nmemory_map\nsetundef -undriven -zero"
ABC_SCRIPT = (
    "flatten\nsetundef -undriven -zero\nopt_clean -purge\n"
    "tribuf -formal\nmemory_map\nsetundef -undriven -zero\n"
    "techmap\nopt -fast\nsetundef -anyseq"
)


@dataclass(frozen=True)
class SbyFile:
    """Texto do arquivo .sby de uma prova para um engine."""

    engine: str
    proof: Proof
    props_path: str

    def text(self) -> str:
        """Conteúdo do arquivo, como o SymbiYosys o lê."""
        proof = self.proof
        if self.engine == ABC_ENGINE:
            engines, options, script = "abc bmc3", "aigsmt none", ABC_SCRIPT
        else:
            engines, options = f"smtbmc {self.engine}", ""
            script = SMT_SCRIPT
        if proof.multiclock:
            options += "\nmulticlock on"
        return (
            f"[options]\nmode {proof.mode}\ndepth {proof.depth}\n"
            f"{options}\n[engines]\n{engines}\n[script]\n"
            f"read_verilog -formal -sv {proof.defines} "
            f"{proof.netlist} {self.props_path}\n"
            f"prep -top props\n{script}\n"
            f"[files]\n{proof.netlist}\n{self.props_path}\n"
        )


def verdict_of(code: int) -> str:
    """Veredito de um código de saída do sby.

    O código 0 é PASS, o 2 é FAIL (um contraexemplo ou um objetivo que
    não se cobre) e qualquer outro (4 desconhecido, 8 tempo esgotado, 16
    erro, 124 o FORMAL_TIMEOUT) é ERROR: a ferramenta não chegou a um
    veredito.
    """
    if code == SBY_PASS:
        return "pass"
    return "fail" if code == SBY_FAIL else "error"
