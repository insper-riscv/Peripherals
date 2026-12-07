# SPDX-License-Identifier: Apache-2.0
"""Gera o mapa de nomes C para Rust nas crates ``*-sys``.

O ``build.rs`` de cada crate ``*-sys`` converte os nomes do C (estilo
Google) para o estilo do Rust e grava os pares em ``rust_names.tsv``
dentro do ``OUT_DIR``. Este script lê esses arquivos de um diretório
``target`` já compilado e reescreve, no ``src/lib.rs`` de cada crate, a
tabela entre os marcadores ``nomes-c-rust:inicio`` e
``nomes-c-rust:fim``.

Uso::

    uv run tests/c/generate_rust_sys_name_map.py <diretório target>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

START = "//! <!-- nomes-c-rust:inicio -->"
END = "//! <!-- nomes-c-rust:fim -->"
SECTION_TITLE = "//! ## Mapa de nomes C para Rust"
CRATE_DIR = re.compile(r"insper-riscv-[a-z0-9-]+-sys(-[0-9a-f]{16})?")
HASH_SUFFIX = re.compile(r"-[0-9a-f]{16}$")
ROOT = Path(__file__).resolve().parents[2]

Pair = tuple[str, str]


def read_pairs(tsv: Path) -> list[Pair]:
    """Lê os pares de um ``rust_names.tsv``.

    Parameters
    ----------
    tsv : Path
        Arquivo com uma linha ``nome em C<TAB>nome em Rust`` por item.

    Returns
    -------
    list[tuple[str, str]]
        Os pares (nome em C, nome em Rust), sem repetição e ordenados.
    """
    pairs: set[Pair] = set()
    for line in tsv.read_text().splitlines():
        if line:
            c_name, rust_name = line.split("\t")
            pairs.add((c_name, rust_name))
    return sorted(pairs)


def crate_of(tsv: Path) -> str:
    """Devolve o nome da crate ``*-sys`` dona de um ``rust_names.tsv``.

    Parameters
    ----------
    tsv : Path
        Arquivo gravado pelo ``build.rs`` dentro do ``OUT_DIR``.

    Returns
    -------
    str
        O nome da crate, sem o sufixo de hash do cargo.
    """
    return next(
        HASH_SUFFIX.sub("", parent.name)
        for parent in tsv.parents
        if CRATE_DIR.fullmatch(parent.name)
    )


def read_maps(target: Path) -> dict[str, list[Pair]]:
    """Lê os ``rust_names.tsv`` de um diretório target.

    Parameters
    ----------
    target : Path
        Diretório ``target`` do cargo, com os build scripts executados.

    Returns
    -------
    dict[str, list[tuple[str, str]]]
        Para cada crate ``*-sys``, os pares (nome em C, nome em Rust).
    """
    maps: dict[str, list[Pair]] = {}
    for tsv in sorted(target.glob("**/build/*/**/out/rust_names.tsv")):
        maps.setdefault(crate_of(tsv), read_pairs(tsv))
    return maps


def render(pairs: list[Pair]) -> list[str]:
    """Monta as linhas de documentação ``//!`` com a tabela de nomes.

    Parameters
    ----------
    pairs : list[tuple[str, str]]
        Os pares (nome em C, nome em Rust).

    Returns
    -------
    list[str]
        As linhas do bloco, com os marcadores de início e fim.
    """
    lines = [
        START,
        "//!",
        "//! | Nome em C | Nome em Rust |",
        "//! | :--- | :--- |",
    ]
    lines += [f"//! | `{c}` | `{r}` |" for c, r in pairs]
    lines += ["//!", END]
    return lines


def update_lib(lib: Path, pairs: list[Pair]) -> None:
    """Insere ou substitui a tabela no ``lib.rs`` de uma crate.

    Parameters
    ----------
    lib : Path
        O ``src/lib.rs`` da crate.
    pairs : list[tuple[str, str]]
        Os pares (nome em C, nome em Rust).
    """
    text = lib.read_text()
    block = "\n".join(render(pairs))
    if START in text:
        head, rest = text.split(START, 1)
        _, tail = rest.split(END, 1)
        text = head + block + tail
    else:
        intro = (
            "//!\n"
            f"{SECTION_TITLE}\n"
            "//!\n"
            "//! O `build.rs` converte os nomes do C para o estilo do "
            "Rust; a chamada ao\n"
            "//! símbolo C continua a mesma, via `link_name`.\n"
            "//!\n"
        )
        text = text.replace("#![no_std]", intro + block + "\n#![no_std]", 1)
    lib.write_text(text)


def main() -> int:
    """Atualiza o mapa em todas as crates ``*-sys`` do target.

    Returns
    -------
    int
        0 se atualizou, 1 se não achou o ``lib.rs`` de uma crate e 2 se
        faltou o argumento.
    """
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    maps = read_maps(Path(sys.argv[1]))
    for crate, pairs in maps.items():
        libs = [
            p
            for p in ROOT.glob(f"src/**/driver/rust/{crate}/src/lib.rs")
            if "src/common" not in p.as_posix()
        ]
        if len(libs) != 1:
            print(f"crate {crate}: lib.rs não encontrado", file=sys.stderr)
            return 1
        update_lib(libs[0], pairs)
    print(f"{len(maps)} crates atualizadas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
