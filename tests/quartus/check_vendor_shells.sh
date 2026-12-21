#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Analisa com o GHDL os arquivos que dependem das megafunções da Intel: os
# shells de src/*/cyclone-v/, src/ADC/max10/, os envoltórios de src/*/altera/
# e o virtual_jtag do Common-Components. O pacote altera_mf_components da
# Intel não vem na imagem de toolchain, então entra o pacote mínimo de
# tests/vhdl/vendor/. É só análise de sintaxe e de tipos; a síntese é do
# Quartus.
# Uso: tests/quartus/check_vendor_shells.sh
set -euo pipefail

WORKDIR=""

# Lista os fontes de src/ que não dependem de fabricante. O modelo de sim/ cuja
# pasta irmã altera/ define a mesma entidade fica de fora, porque a análise leva
# o envoltório de altera/.
#
# Saída:
#   Um caminho por linha.
list_sources() {
  local file twin
  while IFS= read -r file; do
    twin="$(dirname -- "${file}")/../altera"
    if [[ "${file}" == */sim/* && -d "${twin}" ]]; then
      continue
    fi
    printf '%s\n' "${file}"
  done < <(find src -name '*.vhd' -not -path 'src/common/*' \
    -not -path '*/cyclone-v/*' -not -path '*/max10/*' \
    -not -path '*/altera/*' -not -path '*/asic/*' | sort)
}

# Analisa as bibliotecas e os arquivos dependentes de fabricante.
#
# Variáveis globais:
#   GHDL, executável do GHDL (padrão ghdl).
main() {
  local root
  local -a sources shells ghdl_run
  root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
  cd -- "${root}"
  WORKDIR="$(mktemp -d)"
  trap 'rm -rf "${WORKDIR}"' EXIT

  ghdl_run=("${GHDL:-ghdl}" -a --std=08)
  "${ghdl_run[@]}" --work=altera_mf --workdir="${WORKDIR}" \
    tests/vhdl/vendor/altera_mf_components.vhd

  mapfile -t shells < <(find src -name '*.vhd' -not -path 'src/common/*' \
    \( -path '*/cyclone-v/*' -o -path '*/max10/*' \
    -o -path '*/altera/*' \) | sort)
  mapfile -t sources < <(list_sources)
  sources+=(src/common/src/*.vhd src/common/src/altera/*.vhd)

  # shellcheck disable=SC2046
  "${ghdl_run[@]}" --work=work --workdir="${WORKDIR}" -P"${WORKDIR}" \
    $(riscv-tools vhdl-sort "${sources[@]}" "${shells[@]}")
  echo "Vendor shells analysis passed (${#shells[@]} files)"
}

main "$@"
