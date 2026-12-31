#!/bin/sh
# tools/ci/tested.sh [<commit>]
# Says whether the merge queue tested a commit as it
# is: a run of this workflow for the event
# merge_group on that commit, whose job `all` passed.
# The run itself may count as failed: GitHub calls
# it so when a try for a Mac was canceled, though
# `all` passed. Prints `yes` or `no`. Any doubt, and
# any answer that cannot be read, is `no`, so main
# gets its full run. Needs GH_TOKEN, and
# GITHUB_REPOSITORY; the commit is GITHUB_SHA.
sha=${1:-$GITHUB_SHA}
repo=$GITHUB_REPOSITORY
runs=$(gh api "repos/$repo/actions/runs?head_sha=$sha&event=merge_group&per_page=100" \
  --jq '.workflow_runs[] |
    select(.path == ".github/workflows/ci.yml" and .event == "merge_group"
      and .head_sha == "'"$sha"'" and .status == "completed") | .id') || runs=""
for run in $runs; do
  all=$(gh api "repos/$repo/actions/runs/$run/jobs?filter=latest&per_page=100" \
    --jq '[.jobs[] | select(.name == "all")] |
      if length == 1 then .[0].conclusion else "none" end') || all=""
  echo "run $run of the queue on $sha: all is ${all:-unread}" >&2
  if [ "$all" = success ]; then
    echo yes
    exit 0
  fi
done
echo no
