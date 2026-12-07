"""Transformações de texto do VHDL e das netlists Verilog do GHDL."""

import re
from pathlib import Path

ENCODING = "utf-8"
ERRORS = "surrogateescape"
BLANKS = re.compile(r"[ \t\v\f\r]+")
VENDOR_ATTRIBUTE = re.compile(
    r"^[ \t]*attribute[ \t]+(?:ramstyle|altera_attribute)\b"
    r'(?:[^;"]|"(?:[^"]|"")*")*;[^\n]*(?:\n|\Z)',
    re.MULTILINE,
)
TRISTATE = re.compile(r"1'b[zZ]")
TOP_END = re.compile(r"\);[ \t]*$")
WIDE_PIN = re.compile(r"inout  \[([0-9]+):0\] io_gpio_pins\);")
PIN_ASSIGN = re.compile(r"^  assign io_gpio_pins = ")
PIN_HANDLED = re.compile(r"o_pins_drv|i_pins,")


class PinsNotFoundError(Exception):
    """Os pinos bidirecionais não estão na netlist."""


def load(path: Path) -> str:
    """Lê um arquivo de texto sem perder bytes que não sejam UTF-8."""
    return path.read_text(encoding=ENCODING, errors=ERRORS)


def save(path: Path, text: str) -> None:
    """Grava um arquivo de texto como ``load`` o leu."""
    path.write_text(text, encoding=ENCODING, errors=ERRORS)


def squeeze(text: str) -> str:
    """Reduz cada sequência de espaços e tabs a um espaço."""
    return BLANKS.sub(" ", text)


def strip_vendor(text: str) -> str:
    """Troca as dicas de síntese da Quartus por linhas em branco.

    Os atributos ``ramstyle`` e ``altera_attribute`` orientam o
    fitter da Quartus, o GHDL não os conhece e avisa de cada um, e eles
    não têm efeito na lógica provada. Cada linha fica onde estava, para
    que os números de linha das outras mensagens continuem valendo.
    Qualquer outro atributo desconhecido ainda é um aviso e um erro.

    Parameters
    ----------
    text : str
        Código-fonte VHDL.

    Returns
    -------
    str
        O mesmo texto, com os atributos trocados por quebras de linha.
    """
    return VENDOR_ATTRIBUTE.sub(
        lambda found: "\n" * found.group(0).count("\n"), text
    )


def zero_tristate(text: str) -> str:
    """Troca a saída flutuante (``1'bz``) por zero.

    Uma saída tri-state não tem valor a provar e o Yosys avisa dela. As
    propriedades olham os registradores por trás da saída.
    """
    return TRISTATE.sub("1'b0", text)


def _lines(text: str) -> list[str]:
    """Separa o texto em linhas, sem a vazia depois da última quebra."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def _top_module(lines: list[str]) -> list[str]:
    """Linhas do último módulo, que o GHDL escreve por último."""
    starts = [n for n, line in enumerate(lines) if line.startswith("module ")]
    first = starts[-1] if starts else 0
    return lines[first:]


def _last_line(lines: list[str], prefix: str) -> int:
    """Número (de 1) da última linha com o prefixo, ou 0."""
    found = [n for n, line in enumerate(lines, 1) if line.startswith(prefix)]
    return found[-1] if found else 0


def _port_text(signals: tuple[str, ...]) -> str:
    """Declaração das portas dbg_<sinal> de saída."""
    ports = ""
    for signal in signals:
        name, _, high = signal.partition(":")
        width = f"[{high}:0] " if high else ""
        ports += f",\n   output {width}dbg_{name}"
    return ports


def _assign_text(signals: tuple[str, ...], top: list[str]) -> str:
    """Atribuições das portas dbg_<sinal> aos sinais do módulo.

    Um mutante pode deixar um sinal sem leitor, e o GHDL então não o
    escreve. A prova ainda cita o valor dele, e um nome não declarado
    seria um fio implícito sem driver (um aviso), então a saída de um
    sinal que não existe é a constante zero.
    """
    assigns = ""
    for signal in signals:
        name = signal.partition(":")[0]
        declared = re.compile(rf"(wire|reg)[^;]*[ \t\v\f\r]{re.escape(name)};")
        found = any(declared.search(line) for line in top)
        assigns += f"  assign dbg_{name} = {name if found else 0};\n"
    return assigns


def expose(text: str, signals: tuple[str, ...]) -> str:
    """Acrescenta ao último módulo os ``signals`` como saídas dbg_*.

    A lógica é a mesma; a prova enuncia os invariantes sobre esses
    registradores. Cada sinal pode trazer ``:<bit alto>`` para uma saída
    de vários bits.

    Parameters
    ----------
    text : str
        Netlist Verilog do GHDL.
    signals : tuple[str, ...]
        Sinais a expor, ``nome`` ou ``nome:bit_alto``.

    Returns
    -------
    str
        A netlist com as portas e as atribuições acrescentadas.
    """
    lines = _lines(text)
    ports = _port_text(signals)
    assigns = _assign_text(signals, _top_module(lines))
    first = _last_line(lines, "module ")
    last = _last_line(lines, "endmodule")
    out: list[str] = []
    done = False
    for number, line in enumerate(lines, 1):
        if number == last:
            out.append(assigns.removesuffix("\n"))
        if number >= first and not done and TOP_END.search(line):
            out.append(TOP_END.sub(lambda _: ports + ");", line, count=1))
            done = True
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def _open_line(line: str) -> str:
    """Abre os pinos bidirecionais em uma linha da netlist."""
    line = WIDE_PIN.sub(
        r"input  [\1:0] i_pins,\n   output [\1:0] o_pins_drv);", line, count=1
    )
    line = PIN_ASSIGN.sub("  assign o_pins_drv = ", line, count=1)
    if PIN_HANDLED.search(line):
        return line
    return line.replace("io_gpio_pins", "i_pins")


def open_pins(text: str) -> str:
    """Abre o vetor de pinos bidirecionais do bloco GPIO.

    O vetor vira uma entrada (o valor de cada pino) e uma saída (o que o
    bloco dirige; um pino flutuante vale zero). A lógica é a mesma.

    Parameters
    ----------
    text : str
        Netlist Verilog do GHDL com o vetor ``io_gpio_pins``.

    Returns
    -------
    str
        A netlist com ``i_pins`` e ``o_pins_drv`` no lugar do vetor.

    Raises
    ------
    PinsNotFoundError
        Se a netlist não tiver o vetor de pinos.
    """
    opened = "\n".join(_open_line(line) for line in text.split("\n"))
    if "o_pins_drv" not in opened or "i_pins" not in opened:
        raise PinsNotFoundError
    return opened
