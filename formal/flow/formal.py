"""Uma execução do formal: netlists, provas, mutantes e relatório."""

import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from flow import vhdl
from flow.logscan import WarningScanner
from flow.model import Build, Check, Heading, Mutant, Proof, Write
from flow.sby import (
    ABC_ENGINE,
    COMBINATIONAL,
    SBY_ERROR,
    SbyFile,
    verdict_of,
)
from flow.tools import TO_STDOUT, FormalError, run, tool
from suite.paths import COMMON, PATHS

LABEL_WIDTH = 62
ENGINES = ("yices", "bitwuzla", ABC_ENGINE)
# Provas limitadas profundas demais para o yices, que é estruturalmente
# lento num projeto desse tamanho: não fecham em FORMAL_TIMEOUT ou levam
# de um a sete minutos cada, o que somado não cabe no limite de tempo do
# job desse engine. O yices pula exatamente estas tags, como pula o que
# o abc-bmc3 não faz, e o formal/aggregate.sh ainda exige uma resposta
# dos outros engines para cada uma delas.
YICES_SLOW = frozenset(
    [
        "console_pins",
        "console_inv",
        "mut_console_rx_polarity",
        "mut_console_read_strobe",
        "sweep_safety",
        "sweep0_safety",
        "ltc_frame",
        "adxl3_seq",
        "adxl4_seq",
        "sdcmd_frame_free",
        "sdcmd_resp_busy",
        "sdcmd_timeout",
        "sdcmd_timeout_cover",
        "sdcmd_resp_short",
        "sdcmd_resp_nocrc",
        "sdcmd_resp_badcrc",
        "sdcmd_resp_badidx",
        "sdcmd_resp_badend",
        "uart_tx_even",
        "uart_tx_odd2",
        "uart_tx_stop2",
        "uart_rx_even",
        "uart_rx_odd2",
        "uart_rx_badpar",
        "uart_rx_badstop",
        "adc128_frame",
    ]
)


def say(text: str, *, error: bool = False, end: str = "\n") -> None:
    """Imprime já na hora, na saída padrão ou na de erro.

    Sem a descarga, a saída do Python se misturaria fora de ordem com a
    das ferramentas que escrevem direto no mesmo terminal.
    """
    stream = sys.stderr if error else sys.stdout
    print(text, file=stream, end=end, flush=True)


@dataclass(frozen=True)
class Outcome:
    """Resultado de uma prova, como o relatório o registra.

    ``shown`` é a classe do resultado (PASS, FAIL, SKIP ou ERROR) e
    ``verdict`` é a palavra que vai para o TSV (pass, fail, error, skip
    ou SKIP, como cada caso a grava).
    """

    shown: str
    verdict: str
    rc: str = "0"
    ms: int = 0
    note: str = ""


@dataclass(frozen=True)
class Layout:
    """Pastas do repositório que a execução usa."""

    root: Path

    @property
    def out(self) -> Path:
        """Pasta de trabalho e de resultados."""
        return self.root / "build/formal"

    @property
    def props(self) -> Path:
        """Pasta dos arquivos de propriedades."""
        return self.root / "formal"

    def source(self, name: str) -> Path:
        """Caminho do arquivo VHDL da unidade ``name``."""
        return self.root / PATHS[name]


@dataclass
class Formal:
    """Estado de uma execução: engine, resultados, avisos e falha."""

    layout: Layout
    engine: str
    timeout: str
    failed: bool = False
    warnings: list[str] = field(default_factory=list[str])
    scanner: WarningScanner = field(init=False)

    def __post_init__(self) -> None:
        """Cria os arquivos de resultado e de avisos, vazios."""
        self.results.write_text("")
        self.warnings_file.write_text("")
        self.scanner = WarningScanner(self.engine)

    @property
    def results(self) -> Path:
        """Arquivo de resultados deste engine."""
        return self.layout.out / f"result-{self.engine}.tsv"

    @property
    def warnings_file(self) -> Path:
        """Arquivo que acumula os avisos encontrados."""
        return self.layout.out / "warnings.txt"

    def heading(self, step: Heading) -> None:
        """Mostra o título de um bloco."""
        say(step.title)

    def write(self, step: Write) -> None:
        """Grava um arquivo VHDL auxiliar em build/formal."""
        (self.layout.out / step.name).write_text(step.text)

    def check(self, step: Check) -> None:
        """Roda uma prova e confere o veredito."""
        outcome = self.prove(step.proof)
        self.expect(step.label, step.wanted, step.proof.tag, outcome)

    def mutant(self, step: Mutant) -> None:
        """Cria o mutante e exige que a prova falhe."""
        original = self.layout.source(step.source)
        copy = self._mutate(step, original)
        self.build(step.build(), (original, copy))
        outcome = self.prove(step.proof())
        label = f"mutant {step.name} is caught"
        self.expect(label, "fail", step.tag, outcome)

    def _mutate(self, step: Mutant, original: Path) -> Path:
        """Grava a cópia mutada da fonte e a devolve.

        O mutante sai da fonte com cada sequência de espaços e tabs
        reduzida a um espaço, e as edições já estão escritas assim,
        então a troca não depende do alinhamento de colunas que o
        formatador (vsg --fix) controla. O VHDL ignora os espaços, então
        o mutante significa o mesmo.
        """
        squeezed = vhdl.squeeze(vhdl.load(original))
        mutated = squeezed
        for edit in step.edits:
            mutated = edit.apply(mutated)
        if mutated == squeezed:
            say(f"mutant {step.name}: the edit did not change the file")
            raise FormalError
        copy = self.layout.out / f"{step.tag}.vhd"
        vhdl.save(copy, mutated)
        return copy

    def scan_warnings(self, log: Path) -> None:
        """Registra e imprime as linhas de ``log`` com aviso."""
        shown = log.relative_to(self.layout.root)
        for line in self.scanner.scan(log):
            message = f"formal: WARNING treated as error: {shown}:{line}"
            self.warnings.append(message)
            with self.warnings_file.open("a") as handle:
                handle.write(message + "\n")
            say(message, error=True)

    def expect(
        self, label: str, wanted: str, tag: str, outcome: Outcome
    ) -> None:
        """Compara o resultado com o esperado e o grava no TSV.

        Um ERROR (a ferramenta não chegou a um veredito) nunca casa, nem
        com um FAIL esperado; um SKIP é uma prova que este engine não
        faz e não é falha.
        """
        row = (tag, wanted, outcome.verdict, outcome.rc, str(outcome.ms))
        with self.results.open("a") as handle:
            handle.write("\t".join((*row, label)) + "\n")
        self._report(label, wanted.upper(), outcome)

    def _report(self, label: str, wanted: str, outcome: Outcome) -> None:
        """Imprime a linha do relatório e marca a falha, se houver."""
        shown = f"{label:<{LABEL_WIDTH}}"
        if outcome.shown == "SKIP":
            say(f"  skip  {shown} {outcome.note}")
        elif outcome.shown == "ERROR":
            say(f"  ERROR {shown} {outcome.note}")
            self.failed = True
        elif outcome.shown == wanted:
            say(f"  ok    {shown} {wanted} ({outcome.ms} ms)")
        else:
            say(f"  WRONG {shown} wanted {wanted}, got {outcome.shown}")
            self.failed = True

    def build(
        self, step: Build, replace: tuple[Path, Path] | None = None
    ) -> None:
        """Sintetiza a netlist e a prepara para a prova.

        ``replace`` troca uma fonte por outra (o mutante no lugar da
        original) em toda a lista de análise.
        """
        self._synthesize(step, replace)
        netlist = self.layout.out / f"{step.name}.v"
        text = vhdl.zero_tristate(vhdl.load(netlist))
        if step.expose:
            text = vhdl.expose(text, step.expose)
        if step.pins:
            text = self._open_pins(text, netlist)
        vhdl.save(netlist, text)

    @staticmethod
    def _open_pins(text: str, netlist: Path) -> str:
        """Abre os pinos bidirecionais ou falha dizendo qual netlist."""
        try:
            return vhdl.open_pins(text)
        except vhdl.PinsNotFoundError:
            say(f"open_pins: the pins of {netlist} were not found")
            raise FormalError from None

    def _synthesize(
        self, step: Build, replace: tuple[Path, Path] | None
    ) -> None:
        """Analisa as fontes e sintetiza a netlist Verilog no GHDL."""
        out = self.layout.out
        work = out / f"work_{step.name}"
        work.mkdir(parents=True, exist_ok=True)
        files = [
            self._copy_source(name, work, replace)
            for name in (*COMMON, *step.sources)
        ]
        # As mensagens do GHDL vão para um log que a varredura de avisos
        # lê; sem aviso o log fica vazio.
        log = out / f"{step.name}.ghdl.log"
        analyze = [tool("ghdl"), "-a", "--std=08", f"--workdir={work}"]
        with log.open("w") as handle:
            code = run([*analyze, *map(str, files)], out, stderr=handle)
        self._must(code, log)
        self._elaborate(step, work, log)
        self.scan_warnings(log)

    def _copy_source(
        self,
        name: str,
        work: Path,
        replace: tuple[Path, Path] | None,
    ) -> Path:
        """Copia a fonte, sem as dicas da Quartus, para a análise."""
        path = self.layout.source(name)
        if replace is not None and path == replace[0]:
            path = replace[1]
        copy = work / path.name
        vhdl.save(copy, vhdl.strip_vendor(vhdl.load(path)))
        return copy

    def _elaborate(self, step: Build, work: Path, log: Path) -> None:
        """Sintetiza ``step.entity`` em Verilog para ``<nome>.v``."""
        command = [tool("ghdl"), "--synth", "--std=08", f"--workdir={work}"]
        # Um bloco de pinos bidirecionais abertos (pins) é achatado: o
        # GHDL escreve uma porta inout que cruza uma instância como uma
        # hierarquia Verilog em que o driver não chega ao pino.
        if step.pins:
            command.append("--keep-hierarchy=no")
        command += ["--out=verilog", *step.generics, step.entity]
        out = self.layout.out
        with (
            (out / f"{step.name}.v").open("w") as netlist,
            log.open("a") as handle,
        ):
            code = run(command, out, stdout=netlist, stderr=handle)
        self._must(code, log)

    @staticmethod
    def _must(code: int, log: Path) -> None:
        """Interrompe a execução, com o log, se ``code`` falhou."""
        if code != 0:
            say(vhdl.load(log), error=True, end="")
            raise FormalError

    def prove(self, proof: Proof) -> Outcome:
        """Roda o sby e devolve o resultado da prova.

        O abc-bmc3 só verifica propriedades limitadas de projetos com
        registradores, então pula a prova por indução, o cover, o
        multiclock e o projeto combinacional. O yices pula as provas
        lentas demais para ele (``YICES_SLOW``).
        """
        skipped = self._skip(proof)
        if skipped is not None:
            return skipped
        out = self.layout.out
        props = str(self.layout.props / proof.props)
        sby = SbyFile(self.engine, proof, props)
        (out / f"{proof.tag}.sby").write_text(sby.text())
        log = out / f"{proof.tag}.log"
        began = time.monotonic_ns()
        code = self._run_sby(proof, log)
        ended = time.monotonic_ns()
        self.scan_warnings(log)
        return self._outcome(proof, log, code, (ended - began) // 1_000_000)

    def _skip(self, proof: Proof) -> Outcome | None:
        """Resultado SKIP de uma prova que o engine não faz, ou None."""
        if self.engine == "yices" and proof.tag in YICES_SLOW:
            note = "yices does not close this proof within FORMAL_TIMEOUT"
            return Outcome("SKIP", "skip", "-", 0, note)
        if self.engine != ABC_ENGINE:
            return None
        if proof.multiclock:
            return Outcome(
                "SKIP", "SKIP", "-", 0, "abc-bmc3 has no multiclock"
            )
        if proof.mode != "bmc":
            note = f"abc-bmc3 has no {proof.mode}"
            return Outcome("SKIP", "SKIP", "-", 0, note)
        return None

    def _run_sby(self, proof: Proof, log: Path) -> int:
        """Roda o sby com o limite de tempo e devolve o código."""
        command = [tool("timeout"), self.timeout, tool("sby")]
        command += ["-f", f"{proof.tag}.sby"]
        with log.open("w") as handle:
            return run(command, self.layout.out, handle, TO_STDOUT)

    def _outcome(self, proof: Proof, log: Path, code: int, ms: int) -> Outcome:
        """Traduz o código de saída do sby no resultado da prova."""
        if (
            self.engine == ABC_ENGINE
            and code == SBY_ERROR
            and COMBINATIONAL in vhdl.load(log)
        ):
            note = "abc-bmc3 does not work for a combinational design"
            return Outcome("SKIP", "skip", str(code), 0, note)
        verdict = verdict_of(code)
        note = ""
        if verdict == "error":
            note = f"sby exited with code {code}, not a verdict "
            note += f"(see {proof.tag}.log)"
        return Outcome(verdict.upper(), verdict, str(code), ms, note)

    def finish(self) -> int:
        """Imprime o resumo e devolve o código de saída da execução."""
        failed = self.failed
        if self.warnings:
            count = len(self.warnings)
            say(
                f"formal: {count} warning(s) found; "
                "a warning is an error (see above)"
            )
            failed = True
        if failed:
            say("formal: FAILED (logs in build/formal)")
            return 1
        say("formal: all expectations met")
        return 0


def prepare(layout: Layout) -> None:
    """Apaga e recria build/formal."""
    shutil.rmtree(layout.out, ignore_errors=True)
    layout.out.mkdir(parents=True)
