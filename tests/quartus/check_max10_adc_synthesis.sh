#!/bin/bash
# Prova que o invólucro max10_adc_shell elabora no Quartus Prime Lite: gera o
# IP do núcleo do ADC com o Platform Designer e roda a síntese (quartus_map) do
# shell para o 10M50DAF484C7G, sem ajuste de pinos.
# Uso: tests/quartus/check_max10_adc_synthesis.sh [diretório de trabalho]
# QUARTUS_ROOTDIR aponta para a instalação (padrão
# /opt/altera_lite/25.1std/quartus).
set -euo pipefail

# Escreve uma atribuição global do projeto Quartus.
#
# Argumentos:
#   $1: nome da atribuição.
#   $2: valor da atribuição.
qsf() {
  printf "set_global_assignment -name %s %s\n" "$1" "$2"
}

# Escreve o projeto Quartus do invólucro no diretório atual.
#
# Argumentos:
#   $1: raiz do repositório.
write_qsf() {
  local root="$1"
  {
    qsf FAMILY "\"MAX 10\""
    qsf DEVICE 10M50DAF484C7G
    qsf TOP_LEVEL_ENTITY max10_adc_shell
    qsf VHDL_INPUT_VERSION VHDL_2008
    qsf QIP_FILE ip/max10_adc_core/synthesis/max10_adc_core.qip
    qsf VHDL_FILE "${root}/src/common/src/utils_pkg.vhd"
    qsf VHDL_FILE "${root}/src/common/src/config_pkg.vhd"
    qsf VHDL_FILE "${root}/src/ADC/soc/max10_adc_consts.vhd"
    qsf VHDL_FILE "${root}/src/ADC/soc/max10_adc_sequencer.vhd"
    qsf VHDL_FILE "${root}/src/ADC/soc/max10_adc.vhd"
    qsf VERILOG_FILE "${root}/src/ADC/max10/max10_adc_pll.v"
    qsf VHDL_FILE "${root}/src/ADC/max10/max10_adc_ip.vhd"
    qsf VHDL_FILE "${root}/src/ADC/max10/max10_adc_shell.vhd"
  } >max10_adc_shell.qsf
}

# Gera o IP, escreve o projeto e roda a síntese.
#
# Argumentos:
#   $1: diretório de trabalho (opcional; padrão um diretório temporário).
# Variáveis globais:
#   QUARTUS_ROOTDIR, instalação do Quartus (padrão em /opt/altera_lite).
main() {
  local root work quartus
  root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
  work="${1:-$(mktemp -d)}"
  quartus="${QUARTUS_ROOTDIR:-/opt/altera_lite/25.1std/quartus}"
  export PATH="${quartus}/bin:${quartus}/sopc_builder/bin:${PATH}"

  mkdir -p "${work}"
  "${root}/src/ADC/max10/ip/generate.sh" "${work}/ip"

  cd "${work}"
  write_qsf "${root}"
  quartus_map max10_adc_shell
}

main "$@"
