#!/bin/sh
# tools/ci/no-machine.sh <job name>
# Says whether a job of this run ended because no
# machine came for it: GitHub cancels a job that
# waited 15 minutes for one. Such a job was
# canceled, had no machine and ran no step. A job
# that a person canceled while it ran, or that
# failed, is not one.
# Prints `again=true` or `again=false`, a line for
# the outputs of a job. Needs GH_TOKEN and the
# variables of a run; RUN and ATTEMPT name another.
set -eu
name=$1
run=${RUN:-$GITHUB_RUN_ID}
attempt=${ATTEMPT:-$GITHUB_RUN_ATTEMPT}
page=1
found=""
while [ -z "$found" ] && [ "$page" -le 10 ]; do
  out=$(NAME=$name gh api \
    "repos/$GITHUB_REPOSITORY/actions/runs/$run/attempts/$attempt/jobs?per_page=100&page=$page" \
    --jq '.jobs as $j | ($j | length | tostring) + " " +
      ([$j[] | select(.name == env.NAME) |
        (.conclusion // "none") + " " + ((.runner_id // 0) | tostring) +
        " " + ((.steps // []) | length | tostring)] | first // "")')
  count=${out%% *}
  found=${out#* }
  [ "$count" -eq 100 ] || break
  page=$((page + 1))
done
echo "$name: ${found:-not found} (conclusion, machine, steps)" >&2
if [ "$found" = "cancelled 0 0" ]; then
  echo "again=true"
else
  echo "again=false"
fi
