#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Testes da API nativa e dos doctests, e build nas duas ABIs bare-metal
# suportadas, em série por workspace. Exige Rust 1.85 ou mais novo, libclang,
# clang, clippy e os dois alvos RV32 do rustup.
set -euo pipefail

readonly TARGETS=(riscv32i-unknown-none-elf riscv32im-unknown-none-elf)

# Confere o formato, testa, roda o clippy e compila um workspace Rust.
#
# Argumentos:
#   $1: caminho do Cargo.toml do workspace.
check_workspace() {
  local manifest="$1" target
  cargo fmt --all --manifest-path "${manifest}" -- --check
  cargo test --workspace --manifest-path "${manifest}"
  cargo clippy --workspace --all-targets --manifest-path "${manifest}" \
    -- -D warnings
  for target in "${TARGETS[@]}"; do
    cargo build --workspace --release --target "${target}" \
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
