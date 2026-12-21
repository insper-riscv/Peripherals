#!/bin/bash
# Testes do formal/aggregate.sh sobre resultados inventados:
#   bash formal/aggregate_test.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HERE
WORK="$(mktemp -d)"
readonly WORK
failures=0

# Roda o agregador numa pasta e compara o código de saída com o esperado.
#
# Argumentos:
#   $1: nome do caso.
#   $2: código de saída esperado.
#   $3: pasta com os arquivos de resultado.
check() {
  local code=0
  bash "${HERE}/aggregate.sh" "$3" >"${WORK}/out.txt" 2>&1 || code=$?
  if [[ "${code}" == "$2" ]]; then
    echo "ok    $1"
  else
    echo "WRONG $1: exit ${code}, wanted $2"
    cat "${WORK}/out.txt"
    failures=$((failures + 1))
  fi
}

# Escreve o arquivo de resultado de um engine numa pasta de caso.
#
# Argumentos:
#   $1: pasta do caso.
#   $2: nome do engine.
#   $3...: linhas no formato id:esperado:alcançado (coluna 6 = rótulo).
result() {
  local dir="$1" engine="$2" spec id wanted got
  shift 2
  mkdir -p "${dir}"
  for spec in "$@"; do
    IFS=: read -r id wanted got <<<"${spec}"
    printf '%s\t%s\t%s\t0\t10\tlabel of %s\n' \
      "${id}" "${wanted}" "${got}" "${id}"
  done >"${dir}/result-${engine}.tsv"
}

main() {
  trap 'rm -rf "${WORK}"' EXIT
  local d
  d="${WORK}/agree"
  result "${d}" yices p1:pass:pass m1:fail:fail
  result "${d}" bitwuzla p1:pass:pass m1:fail:fail
  check "every engine agrees with what is wanted" 0 "${d}"

  d="${WORK}/one-error"
  result "${d}" bitwuzla p1:pass:pass m1:fail:fail
  result "${d}" yices p1:pass:error m1:fail:error
  check "an engine with an error does not stop another from deciding" 0 "${d}"

  d="${WORK}/skip"
  result "${d}" bitwuzla p1:pass:pass c1:pass:pass
  result "${d}" abc-bmc3 p1:pass:pass c1:pass:skip
  check "a skip is not an answer, and the other engine decides" 0 "${d}"

  d="${WORK}/disagree"
  result "${d}" bitwuzla p1:pass:pass
  result "${d}" yices p1:pass:fail
  check "one engine says pass and another says fail" 1 "${d}"

  d="${WORK}/nobody"
  result "${d}" bitwuzla p1:pass:error
  result "${d}" abc-bmc3 p1:pass:skip
  check "no engine answered a proof" 1 "${d}"

  d="${WORK}/only-broken"
  result "${d}" yices p1:pass:error m1:fail:error
  check "the only engine is broken" 1 "${d}"

  d="${WORK}/wanted-fail-passed"
  result "${d}" bitwuzla m1:fail:pass
  result "${d}" yices m1:fail:pass
  check "the engines agree on pass where fail is wanted" 1 "${d}"

  d="${WORK}/missing-engine"
  result "${d}" bitwuzla p1:pass:pass p2:pass:pass
  result "${d}" yices p1:pass:pass
  check "an engine that lacks a proof leaves it to the others" 0 "${d}"

  d="${WORK}/empty"
  mkdir "${d}"
  check "no result file at all" 1 "${d}"

  if ((failures == 0)); then
    echo "aggregate: all tests passed"
  else
    echo "aggregate: ${failures} test(s) failed"
    return 1
  fi
}

main "$@"
