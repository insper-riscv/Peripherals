#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Confere a nomenclatura do C (readability-identifier-naming) nos quatro
# conjuntos de compilação dos drivers e dos programas de teste.
set -euo pipefail

# Roda o clang-tidy num conjunto de arquivos.
#
# Argumentos:
#   Os arquivos, "--" e as opções de compilação.
run_tidy() {
  uvx clang-tidy --warnings-as-errors='*' --header-filter='^(src|tests)/' "$@"
}

main() {
  local -a includes sources
  local d f
  shopt -s nullglob
  for d in src/*/driver/c src/*/*/driver/c; do
    [[ "${d}" == *USB* ]] || includes+=("-I${d}")
  done
  for f in src/*/driver/c/*.c src/*/*/driver/c/*.c; do
    [[ "${f}" == */USB/* ]] || sources+=("${f}")
  done
  run_tidy "${sources[@]}" tests/c/gpio_driver.c tests/c/peripheral_drivers.c \
    -- -std=gnu23 "${includes[@]}"
  run_tidy "${sources[@]}" tests/c/new_peripheral_drivers.c \
    -- -std=gnu23 -DRV32_MMIO_TEST -Itests/c/new_config "${includes[@]}"
  run_tidy src/USB/soc/driver/c/rv32_usb.c \
    src/USB/soc/driver/c/rv32_usb_unverified.c tests/c/usb_hpi.c \
    -- -std=gnu23 -DRV32_USB_MMIO_HOOK -Isrc/USB/soc/driver/c
  run_tidy src/UART/serial/example/uart_flow.c \
    -- -std=gnu23 -DUART_BASE=0x10000000
}

main "$@"
