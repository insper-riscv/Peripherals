#!/bin/bash
# Junta os resultados dos engines formais e decide, por prova, se o
# repositório passa. Pode ser executado de qualquer pasta:
#   bash formal/aggregate.sh <pasta com os arquivos result-<engine>.tsv>
#
# Cada engine escreve result-<engine>.tsv (veja formal/run.py), com uma linha
# por prova: o id, o veredito esperado (pass ou fail), o veredito que o engine
# alcançou (pass, fail, error ou skip), o código de saída do sby, os
# milissegundos e o rótulo. Um error (sem veredito: tempo esgotado, falha) e um
# skip (prova que o engine não faz) não são respostas. Para cada prova:
#
#   nenhum engine respondeu                    -> FAIL (nada decidiu)
#   um engine disse pass e outro disse fail    -> FAIL (os engines divergem)
#   os engines concordam e diferem do esperado -> FAIL
#   caso contrário                             -> ok
#
# A tabela de provas por engine vai para a saída padrão e, quando definida,
# para $GITHUB_STEP_SUMMARY. O código de saída é 0 quando toda prova está ok e
# 1 caso contrário, inclusive quando não há nenhum arquivo de resultado.
set -euo pipefail

# Programa awk que lê todos os result-<engine>.tsv e monta a tabela.
AWK_FILE="$(dirname "${BASH_SOURCE[0]}")/aggregate.awk"
readonly AWK_FILE

# Decide o veredito de todos os engines de uma pasta.
#
# Argumentos:
#   $1: pasta com os arquivos result-<engine>.tsv.
# Saídas:
#   A tabela e o resumo na saída padrão e em $GITHUB_STEP_SUMMARY.
# Retorno:
#   0 quando toda prova está decidida e de acordo com o esperado, 1 caso
#   contrário.
main() {
  local dir="${1:?usage: aggregate.sh <directory with result-<engine>.tsv>}"
  local -a files
  mapfile -t files < <(find "${dir}" -type f -name 'result-*.tsv' | sort)
  if ((${#files[@]} == 0)); then
    echo "formal: no result-<engine>.tsv in ${dir}, so no engine ran" >&2
    return 1
  fi

  local status=0
  REPORT="$(mktemp)"
  trap 'rm -f "${REPORT}"' EXIT

  awk -F'\t' -f "${AWK_FILE}" "${files[@]}" >"${REPORT}" || status=$?

  cat "${REPORT}"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    {
      echo "### formal"
      echo
      cat "${REPORT}"
    } >>"${GITHUB_STEP_SUMMARY}"
  fi
  if ((status != 0)); then
    echo "formal: FAILED (some proof has no answer, or the engines disagree," \
      "or they differ from the wanted verdict)" >&2
    return 1
  fi
  echo "formal: every proof was decided and agrees with what is wanted"
}

main "$@"
