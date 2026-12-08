# Lê todos os result-<engine>.tsv e monta a tabela de provas por engine.
# O engine é o trecho do nome do arquivo entre "result-" e ".tsv".
# Uso: awk -F'\t' -f formal/aggregate.awk result-*.tsv

FNR == 1 {
  engine = FILENAME
  sub(/^.*result-/, "", engine); sub(/\.tsv$/, "", engine)
  engines[++n_engines] = engine
}
{
  id = $1
  if (!(id in seen)) { seen[id] = 1; order[++n_ids] = id; label[id] = $6 }
  wanted[id] = $2
  verdict[id, engine] = $3
  ms[id, engine] = $5
}
END {
  failed = 0
  printf "| proof |"
  for (e = 1; e <= n_engines; e++) printf " %s |", engines[e]
  printf " wanted | result |\n|:---|"
  for (e = 1; e <= n_engines; e++) printf ":---:|"
  printf ":---:|:---|\n"
  for (i = 1; i <= n_ids; i++) {
    id = order[i]; pass = 0; fail = 0
    printf "| %s |", id
    for (e = 1; e <= n_engines; e++) {
      v = ((id, engines[e]) in verdict) ? verdict[id, engines[e]] : "error"
      if (v == "pass") pass++
      else if (v == "fail") fail++
      printf " %s |", v
    }
    if (pass + fail == 0) result = "FAIL: no engine answered"
    else if (pass > 0 && fail > 0) result = "FAIL: the engines disagree"
    else if ((pass > 0 ? "pass" : "fail") != wanted[id])
      result = "FAIL: wanted " wanted[id]
    else result = "ok"
    if (result != "ok") failed++
    printf " %s | %s |\n", wanted[id], result
  }
  printf "\n%d proofs, %d engines, %d failed\n", n_ids, n_engines, failed
  exit(failed > 0 ? 1 : 0)
}
