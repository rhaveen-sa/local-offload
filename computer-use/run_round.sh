#!/bin/zsh
# Usage: CU_LOGDIR=logs5 CU_SOM=1 CU_READ=1 [CU_MODEL=...] ./run_round.sh [chores...]
# Each chore x run in its own process. r1 = 1280x800, r2 = 1440x900. RAM stop line (exit 3) or crash (exit 1) -> wait for 4.3 GB free, retry (max 5). Needs wait-until (this repo).
cd "$(dirname "$0")"; mkdir -p "$CU_LOGDIR"
if [[ $# -eq 0 ]]; then set -- a b c d e f g h i j k l m n o; fi; chores=("$@")
for r in r1 r2; do
  if [[ $r == r2 ]]; then export CU_VW=1440 CU_VH=900; else export CU_VW=1280 CU_VH=800; fi
  for c in $chores; do
    for t in 1 2 3 4 5; do
      wait-until --cmd ".venv/bin/python -c 'import psutil;print(int(psutil.virtual_memory().available>4.3e9))'" --until-regex "^1$" --interval 10 --timeout 10800 >/dev/null 2>&1
      CU_RUNS=$r .venv/bin/python harness.py $c >> $CU_LOGDIR/run.txt 2>&1; ec=$?
      echo "RUN $c $r try $t exit $ec" >> $CU_LOGDIR/run.txt
      [[ $ec -ne 3 && $ec -ne 1 ]] && break
    done
  done
done
echo ALLDONE >> $CU_LOGDIR/run.txt
