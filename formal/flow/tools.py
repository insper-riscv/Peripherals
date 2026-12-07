"""Chamada das ferramentas externas (ghdl, sby, timeout)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import IO

TO_STDOUT = subprocess.STDOUT


class FormalError(Exception):
    """Falha que interrompe a execução inteira, com status 1."""


def leave_virtualenv() -> None:
    """Tira o ambiente do ``uv run`` do PATH das ferramentas externas.

    O sby e o yosys usam o ``python3`` do sistema, com as dependências
    deles; o ``python3`` do ambiente temporário do uv não as tem.
    """
    if sys.prefix == sys.base_prefix:
        return
    venv_bin = str(Path(sys.prefix) / "bin")
    entries = os.environ.get("PATH", "").split(os.pathsep)
    kept = [entry for entry in entries if entry != venv_bin]
    os.environ["PATH"] = os.pathsep.join(kept)
    os.environ.pop("VIRTUAL_ENV", None)


def tool(name: str) -> str:
    """Caminho de uma ferramenta externa no PATH.

    Raises
    ------
    FormalError
        Se a ferramenta não estiver no PATH.
    """
    path = shutil.which(name)
    if path is None:
        message = f"{name} not found in PATH"
        raise FormalError(message)
    return path


def run(
    command: list[str],
    cwd: Path,
    stdout: IO[str] | int | None = None,
    stderr: IO[str] | int | None = None,
) -> int:
    """Roda um comando em ``cwd`` e devolve o código de saída."""
    return subprocess.run(
        command, cwd=cwd, stdout=stdout, stderr=stderr, check=False
    ).returncode
