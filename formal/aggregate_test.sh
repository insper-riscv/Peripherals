#!/bin/bash
# Testes do formal/aggregate.sh sobre resultados inventados:
#   bash formal/aggregate_test.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HERE
WORK="$(mktemp -d)"
readonly WORK
failures=0

# Escreve uma linha de arquivo de resultado.
#
# Argumentos:
#   $1: id da prova.
#   $2: veredito esperado.
#   $3: veredito do engine.
row() {
  printf '%s\t%s\t%s\t0\t10\tlabel of %s\n' "$1" "$2" "$3" "$1"
}

# Roda o agregador numa pasta e compara o código de saída com o esperado.
#
# Argumentos:
#   $1: nome do caso.
#   $2: código de saída esperado.
#   $3: pasta com os arquivos de resultado.
# Variáveis globais:
#   failures, incrementada a cada caso errado.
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

# Cria a pasta de um caso e devolve o caminho dela.
#
# Argumentos:
#   $1: nome da pasta.
# Saídas:
#   O caminho da pasta criada.
new_case() {
  local d="${WORK}/$1"
  mkdir "${d}"
  echo "${d}"
}

main() {
  trap 'rm -rf "${WORK}"' EXIT
  local d

  d="$(new_case agree)"
  {
    row p1 pass pass
    row m1 fail fail
  } >"${d}/result-yices.tsv"
  {
    row p1 pass pass
    row m1 fail fail
  } >"${d}/result-bitwuzla.tsv"
  check "every engine agrees with what is wanted" 0 "${d}"

  d="$(new_case one-error)"
  {
    row p1 pass pass
    row m1 fail fail
  } >"${d}/result-bitwuzla.tsv"
  {
    row p1 pass error
    row m1 fail error
  } >"${d}/result-yices.tsv"
  check "an engine with an error does not stop another from deciding" 0 "${d}"

  d="$(new_case skip)"
  {
    row p1 pass pass
    row c1 pass pass
  } >"${d}/result-bitwuzla.tsv"
  {
    row p1 pass pass
    row c1 pass skip
  } >"${d}/result-abc-bmc3.tsv"
  check "a skip is not an answer, and the other engine decides" 0 "${d}"

  d="$(new_case disagree)"
  row p1 pass pass >"${d}/result-bitwuzla.tsv"
  row p1 pass fail >"${d}/result-yices.tsv"
  check "one engine says pass and another says fail" 1 "${d}"

  d="$(new_case nobody)"
  row p1 pass error >"${d}/result-bitwuzla.tsv"
  row p1 pass skip >"${d}/result-abc-bmc3.tsv"
  check "no engine answered a proof" 1 "${d}"

  d="$(new_case only-broken)"
  {
    row p1 pass error
    row m1 fail error
  } >"${d}/result-yices.tsv"
  check "the only engine is broken" 1 "${d}"

  d="$(new_case wanted-fail-passed)"
  row m1 fail pass >"${d}/result-bitwuzla.tsv"
  row m1 fail pass >"${d}/result-yices.tsv"
  check "the engines agree on pass where fail is wanted" 1 "${d}"

  d="$(new_case missing-engine)"
  {
    row p1 pass pass
    row p2 pass pass
  } >"${d}/result-bitwuzla.tsv"
  row p1 pass pass >"${d}/result-yices.tsv"
  check "an engine that lacks a proof leaves it to the others" 0 "${d}"

  d="$(new_case empty)"
  check "no result file at all" 1 "${d}"

  if ((failures == 0)); then
    echo "aggregate: all tests passed"
  else
    echo "aggregate: ${failures} test(s) failed"
    return 1
  fi
}

main "$@"
