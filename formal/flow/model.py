"""Modelo de dados do formal: o que construir, provar e mutar.

As tabelas de ``suite`` são feitas só destas classes. Cada passo sabe
chamar o método do executor que o roda, então quem executa não precisa
testar o tipo do passo.
"""

import re
from dataclasses import dataclass
from typing import Protocol


class Edit(Protocol):
    """Uma edição de texto que cria um mutante do VHDL."""

    def apply(self, text: str) -> str:
        """Aplica a edição ao texto e devolve o resultado."""
        ...


def _per_line(text: str, change: LineChange) -> str:
    """Aplica ``change`` a cada linha, sem mexer nas quebras."""
    return "\n".join(change(line) for line in text.split("\n"))


class LineChange(Protocol):
    """Troca aplicada a uma linha, sem o fim de linha."""

    def __call__(self, line: str) -> str:
        """Devolve a linha trocada."""
        ...


@dataclass(frozen=True)
class Sub:
    """Troca a primeira ocorrência do texto em cada linha."""

    find: str
    replace: str

    def apply(self, text: str) -> str:
        """Troca ``find`` por ``replace`` uma vez por linha."""
        return _per_line(text, self._line)

    def _line(self, line: str) -> str:
        """Troca a primeira ocorrência na linha."""
        return line.replace(self.find, self.replace, 1)


@dataclass(frozen=True)
class ReSub:
    """Troca a primeira ocorrência da expressão em cada linha."""

    pattern: str
    replace: str

    def apply(self, text: str) -> str:
        """Troca o que casa com ``pattern`` uma vez por linha."""
        return _per_line(text, self._line)

    def _line(self, line: str) -> str:
        """Troca a primeira ocorrência na linha."""
        return re.sub(self.pattern, lambda _: self.replace, line, count=1)


@dataclass(frozen=True)
class Slurp:
    """Troca a primeira ocorrência no arquivo, entre linhas."""

    pattern: str
    replace: str

    def apply(self, text: str) -> str:
        """Troca o primeiro trecho que casa, mesmo entre linhas."""
        return re.sub(
            self.pattern,
            lambda _: self.replace,
            text,
            count=1,
            flags=re.DOTALL,
        )


@dataclass(frozen=True)
class First:
    """Troca só a primeira ocorrência do texto no arquivo."""

    find: str
    replace: str

    def apply(self, text: str) -> str:
        """Troca a primeira ocorrência de ``find`` no arquivo."""
        return text.replace(self.find, self.replace, 1)


@dataclass(frozen=True)
class After:
    """Troca na linha que vem depois de cada linha que casa."""

    address: str
    find: str
    replace: str

    def apply(self, text: str) -> str:
        """Troca a primeira ocorrência na linha seguinte ao endereço."""
        lines = text.split("\n")
        out: list[str] = []
        index = 0
        while index < len(lines):
            out.append(lines[index])
            matched = re.search(self.address, lines[index])
            index += 1
            if matched and index < len(lines):
                out.append(lines[index].replace(self.find, self.replace, 1))
                index += 1
        return "\n".join(out)


@dataclass(frozen=True)
class Build:
    """Uma netlist: entidade, nome, fontes, generics e sinais."""

    entity: str
    name: str
    sources: tuple[str, ...]
    generics: tuple[str, ...] = ()
    expose: tuple[str, ...] = ()
    pins: bool = False

    def run(self, executor: Executor) -> None:
        """Pede ao executor que construa a netlist."""
        executor.build(self)


@dataclass(frozen=True)
class Proof:
    """Uma chamada ao sby sobre uma netlist e suas propriedades."""

    netlist: str
    props: str
    mode: str
    depth: int
    defines: str
    tag: str
    multiclock: bool = False


class Executor(Protocol):
    """Quem roda os passos: uma execução do formal."""

    def heading(self, step: Heading) -> None:
        """Mostra o título de um bloco."""
        ...

    def build(self, step: Build) -> None:
        """Constrói a netlist."""
        ...

    def check(self, step: Check) -> None:
        """Roda uma prova e confere o veredito."""
        ...

    def mutant(self, step: Mutant) -> None:
        """Cria o mutante e exige que a prova falhe."""
        ...

    def write(self, step: Write) -> None:
        """Grava um arquivo auxiliar em build/formal."""
        ...


@dataclass(frozen=True)
class Heading:
    """Título impresso antes das provas de um bloco."""

    title: str

    def run(self, executor: Executor) -> None:
        """Pede ao executor que mostre o título."""
        executor.heading(self)


@dataclass(frozen=True)
class Write:
    """Arquivo VHDL auxiliar gravado em build/formal."""

    name: str
    text: str

    def run(self, executor: Executor) -> None:
        """Pede ao executor que grave o arquivo."""
        executor.write(self)


@dataclass(frozen=True)
class Check:
    """Uma prova com o veredito esperado (pass ou fail)."""

    label: str
    proof: Proof
    wanted: str = "pass"

    def run(self, executor: Executor) -> None:
        """Pede ao executor que rode a prova."""
        executor.check(self)


@dataclass(frozen=True)
class Target:
    """Bloco sob mutação: entidade, propriedades, fontes e sinais."""

    entity: str
    props: str
    sources: tuple[str, ...]
    generics: tuple[str, ...] = ()
    expose: tuple[str, ...] = ()
    pins: bool = False
    multiclock: bool = False

    def mutant(
        self,
        name: str,
        source: str,
        defines: str,
        depth: int,
        *edits: Edit,
    ) -> Mutant:
        """Mutante que aplica ``edits`` à fonte ``source`` do bloco."""
        return Mutant(name, source, edits, self, defines, depth)


@dataclass(frozen=True)
class Mutant:
    """Um defeito do VHDL que alguma prova precisa pegar."""

    name: str
    source: str
    edits: tuple[Edit, ...]
    target: Target
    defines: str
    depth: int

    @property
    def tag(self) -> str:
        """Nome da netlist, do .sby e do log do mutante."""
        return f"mut_{self.name}"

    def build(self) -> Build:
        """Netlist do mutante, com as fontes e os generics do bloco."""
        target = self.target
        return Build(
            target.entity,
            self.tag,
            target.sources,
            target.generics,
            target.expose,
            target.pins,
        )

    def proof(self) -> Proof:
        """Prova limitada que precisa falhar com o mutante."""
        target = self.target
        return Proof(
            f"{self.tag}.v",
            target.props,
            "bmc",
            self.depth,
            self.defines,
            self.tag,
            target.multiclock,
        )

    def run(self, executor: Executor) -> None:
        """Pede ao executor que rode o mutante."""
        executor.mutant(self)


Step = Heading | Build | Check | Mutant | Write


@dataclass(frozen=True)
class Prover:
    """Netlist e propriedades que as provas de um bloco dividem."""

    netlist: str
    props: str
    multiclock: bool = False

    def _check(
        self, mode: str, label: str, run: tuple[int, str, str]
    ) -> Check:
        """Monta a prova de ``mode`` com profundidade, defines e tag."""
        depth, defines, tag = run
        proof = Proof(
            self.netlist,
            self.props,
            mode,
            depth,
            defines,
            tag,
            self.multiclock,
        )
        return Check(label, proof)

    def prove(self, label: str, depth: int, defines: str, tag: str) -> Check:
        """Prova por indução."""
        return self._check("prove", label, (depth, defines, tag))

    def bmc(self, label: str, depth: int, defines: str, tag: str) -> Check:
        """Prova limitada a ``depth`` ciclos."""
        return self._check("bmc", label, (depth, defines, tag))

    def cover(self, label: str, depth: int, defines: str, tag: str) -> Check:
        """Cover: o alvo precisa ser alcançável em ``depth`` ciclos."""
        return self._check("cover", label, (depth, defines, tag))
