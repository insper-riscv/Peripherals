#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Confere cada workspace de driver Rust, em série: formato (cargo fmt --check),
# testes da API nativa e dos doctests, clippy com -D warnings e build release
# nas duas ABIs bare-metal suportadas (riscv32i e riscv32im). O compilador, o
# clippy, o rustfmt e os dois alvos RV32 vêm do rust-toolchain.toml da raiz
# (o rustup os instala na primeira chamada). Exige também clang e libclang.
# Todo comando do cargo usa --locked, de modo que o Cargo.lock versionado
# vale, e o cargo deny confere avisos, licenças e fontes de deny.toml.
set -euo pipefail

readonly TARGETS=(riscv32i-unknown-none-elf riscv32im-unknown-none-elf)

# Confere o formato, testa, roda o clippy e compila um workspace Rust.
#
# Argumentos:
#   $1: caminho do Cargo.toml do workspace.
check_workspace() {
  local manifest="$1" target
  cargo fmt --all --manifest-path "${manifest}" -- --check
  cargo deny --locked --manifest-path "${manifest}" check
  cargo test --locked --workspace --manifest-path "${manifest}"
  cargo clippy --locked --workspace --all-targets \
    --manifest-path "${manifest}" -- -D warnings
  for target in "${TARGETS[@]}"; do
    cargo build --locked --workspace --release --target "${target}" \
      --manifest-path "${manifest}"
  done
}

# Roda as conferências em todo workspace de driver Rust sob src/.
#
# Variáveis globais:
#   CARGO_BUILD_JOBS, número de jobs do cargo (padrão 2).
main() {
  local manifest
  cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
  export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"

  while IFS= read -r -d '' manifest; do
    check_workspace "${manifest}"
  done < <(find src -path '*/driver/rust/Cargo.toml' \
    -not -path 'src/common/*' -print0 | sort -z)
}

main "$@"
