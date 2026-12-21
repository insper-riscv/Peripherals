#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Confere que todo rv32_mmio.h de driver é idêntico ao canônico em
# src/driver-common/rv32_mmio.h. Cada driver mantém a própria cópia porque o
# driver.yaml lista o cabeçalho ao lado do fonte, mas a fonte única é a
# canônica. Com --fix, regrava as cópias a partir da canônica.
set -euo pipefail

readonly CANONICAL="src/driver-common/rv32_mmio.h"

# Compara (ou regrava, com --fix) as cópias do cabeçalho.
#
# Argumentos:
#   $1: "--fix" para regravar, vazio para só conferir.
main() {
  local mode="${1:-}" copy status=0
  cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
  while IFS= read -r -d '' copy; do
    if cmp -s "${CANONICAL}" "${copy}"; then
      continue
    fi
    if [[ "${mode}" == "--fix" ]]; then
      cp -- "${CANONICAL}" "${copy}"
    else
      echo "${copy} diverge de ${CANONICAL}" >&2
      status=1
    fi
  done < <(find src -name rv32_mmio.h -not -path "${CANONICAL}" \
    -print0 | sort -z)
  exit "${status}"
}

main "$@"
