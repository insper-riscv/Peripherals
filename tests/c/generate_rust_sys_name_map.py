# SPDX-License-Identifier: Apache-2.0
"""Gera o mapa de nomes C para Rust na documentação das crates ``*-sys``.

O ``build.rs`` de cada crate ``*-sys`` converte os nomes do C (estilo Google)
para o estilo do Rust e grava os pares em ``rust_names.tsv`` dentro do
``OUT_DIR``. Este script lê esses arquivos de um diretório ``target`` já
compilado e reescreve, no ``src/lib.rs`` de cada crate, a tabela entre os
marcadores ``nomes-c-rust:inicio`` e ``nomes-c-rust:fim``.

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
ROOT = Path(__file__).resolve().parents[2]


def read_maps(target: Path) -> dict[str, list[tuple[str, str]]]:
    """Lê os ``rust_names.tsv`` de um diretório target.

    Parameters
    ----------
    target : Path
        Diretório ``target`` do cargo com os build scripts já executados.

    Returns
    -------
    dict[str, list[tuple[str, str]]]
        Para cada crate ``*-sys``, os pares (nome em C, nome em Rust) ordenados.
    """
    maps: dict[str, list[tuple[str, str]]] = {}
    for tsv in sorted(target.glob("**/build/*/**/out/rust_names.tsv")):
        crate = next(
            re.sub(r"-[0-9a-f]{16}$", "", parent.name)
            for parent in tsv.parents
            if re.fullmatch(r"insper-riscv-[a-z0-9-]+-sys(-[0-9a-f]{16})?", parent.name)
        )
        pairs = [
            tuple(line.split("\t"))  # type: ignore[misc]
            for line in tsv.read_text().splitlines()
            if line
        ]
        maps.setdefault(crate, sorted(set(pairs)))
    return maps


def render(pairs: list[tuple[str, str]]) -> list[str]:
    """Monta as linhas de documentação ``//!`` com a tabela de nomes."""
    lines = [START, "//!", "//! | Nome em C | Nome em Rust |", "//! | :--- | :--- |"]
    lines += [f"//! | `{c}` | `{r}` |" for c, r in pairs]
    lines += ["//!", END]
    return lines


def update_lib(lib: Path, pairs: list[tuple[str, str]]) -> None:
    """Insere ou substitui a tabela no ``lib.rs`` de uma crate ``*-sys``."""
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
            "//! O `build.rs` converte os nomes do C para o estilo do Rust; a chamada ao\n"
            "//! símbolo C continua a mesma, via `link_name`.\n"
            "//!\n"
        )
        text = text.replace("#![no_std]", intro + block + "\n#![no_std]", 1)
    lib.write_text(text)


def main() -> int:
    """Atualiza o mapa em todas as crates ``*-sys`` encontradas no target."""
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
