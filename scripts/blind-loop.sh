#!/usr/bin/env bash
# Blind doer/checker loop. Usage: scripts/blind-loop.sh <name> <spec.md>
#
#   1. Checker reads only the spec, in a clean worktree, before any work exists,
#      and writes acceptance checks. They are moved out of reach.
#   2. Doer reads only the spec, in its own worktree, and does the work.
#   3. This script (no model) runs the checks on the doer's commit. The doer gets
#      back only FAIL lines (behaviour expected vs seen), never the checks.
#   4. Repeat 2-3 until everything passes or the rounds run out.
#
# Result: local branch blind/<name>. Nothing is pushed or merged.
# Env: AGENT (default "dsh --profile headless"), DOER, CHECKER, ROUNDS (default 3).
# ponytail: isolation is by separate folders and ordering, not a sandbox; an agent
# that goes looking through the disk could find the checks. Use containers if that matters.
set -uo pipefail

die() { echo "blind-loop: $*" >&2; exit 2; }

[ $# -eq 2 ] || die "usage: $0 <name> <spec.md>"
name=$1
[[ $name =~ ^[a-z0-9][a-z0-9-]*$ ]] || die "name must be lowercase letters, digits and dashes"
[ -s "$2" ] || die "spec file is missing or empty: $2"
spec=$(cat "$2")
rounds=${ROUNDS:-3}
[[ $rounds =~ ^[1-9][0-9]*$ ]] || die "ROUNDS must be a positive number"
agent=${AGENT:-dsh --profile headless}
doer=${DOER:-$agent}
checker=${CHECKER:-$agent}

here=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$here" rev-parse --show-toplevel) || die "not in a git repo"
SETUP=true TEST=true
# shellcheck source=/dev/null
. "$here/blind-loop.conf" || die "scripts/blind-loop.conf is missing"

branch=blind/$name
git -C "$root" show-ref --verify --quiet "refs/heads/$branch" && die "branch $branch already exists"
base=$(git -C "$root" rev-parse HEAD)
run=$(mktemp -d "${TMPDIR:-/tmp}/blind-loop.XXXXXX") || die "mktemp failed"
work=$run/doer; verify=$run/checker; checks=$run/checks; log=$run/log
mkdir "$log"
echo "blind-loop: logs in $log"

cleanup() {
  git -C "$root" worktree remove --force "$verify" 2>/dev/null
  # Keep the doer's folder if it still holds work that was not committed.
  [ -d "$work" ] && [ -z "$(git -C "$work" status --porcelain)" ] &&
    git -C "$root" worktree remove --force "$work"
  return 0
}
trap cleanup EXIT

# run_in <dir> <command string> : config commands, from the repo root
run_in() { (cd "$1" && bash -c "$2"); }
# ask <dir> <agent command> <prompt> : agent command is split on spaces on purpose
# shellcheck disable=SC2086
ask() { (cd "$1" && $2 "$3" </dev/null); }

# judge : run the hidden checks on whatever the verify worktree has checked out
judge() {
  bash "$checks/check.sh" "$verify" >"$log/judge" 2>&1
  local code=$?
  grep '^FAIL: ' "$log/judge" >"$log/fails"
  git -C "$verify" reset -q --hard && git -C "$verify" clean -fdq
  [ $code -eq 0 ] && [ ! -s "$log/fails" ] && return 0
  [ $code -ne 0 ] && [ -s "$log/fails" ] && return 1
  die "the checks themselves are broken (exit $code, $(wc -l <"$log/fails") FAIL lines); see $log/judge"
}

# --- 1. checker, blind: the doer has not started, so there is nothing to see
git -C "$root" worktree add -q --detach "$verify" "$base" || die "could not create worktree"
run_in "$verify" "$SETUP" >"$log/setup" 2>&1 || die "SETUP failed; see $log/setup"
run_in "$verify" "$TEST" >"$log/test-base" 2>&1 || die "the repo's own tests fail before any work; see $log/test-base"
git -C "$verify" reset -q --hard && git -C "$verify" clean -fdq

echo "blind-loop: checker is writing checks from the spec"
ask "$verify" "$checker" "You write acceptance checks for a task somebody else will do later. The work has NOT been done yet, so do not do it and do not guess how it will be built.
Read CLAUDE.md, AGENTS.md or README.md first, if present.

Create a folder .blind-checks/ in the current directory, holding check.sh and any files it needs. Change nothing else, and do not commit.
- It is run as: bash check.sh <repo-dir>. It is moved elsewhere first, so find its own files with dirname \"\$0\" and the repo with \"\$1\".
- Test observable behaviour from the spec only: outputs, responses, files, exit codes. Do not require names or structure that the spec does not state.
- Cover every requirement, its edge cases, and what the spec says must not change.
- For each problem print one line: FAIL: <behaviour expected> | got: <what happened>. Never print test code or paths of check files.
- Exit 1 if anything failed, 0 if all passed. Run every check, do not stop at the first failure. No network.
- It must fail now, because the work is not done.

SPEC
$spec" >"$log/checker" 2>&1 || die "checker agent failed; see $log/checker"
[ -s "$verify/.blind-checks/check.sh" ] || die "checker wrote no .blind-checks/check.sh; see $log/checker"
mv "$verify/.blind-checks" "$checks"
git -C "$verify" reset -q --hard && git -C "$verify" clean -fdq
judge && die "the checks pass before any work, so they prove nothing; see $checks"

# --- 2 and 3. doer, then the scripted check, until done
git -C "$root" worktree add -q -b "$branch" "$work" "$base" || die "could not create worktree"
run_in "$work" "$SETUP" >"$log/setup-doer" 2>&1 || die "SETUP failed; see $log/setup-doer"
feedback=
for ((n = 1; n <= rounds; n++)); do
  echo "blind-loop: round $n of $rounds"
  ask "$work" "$doer" "Do the task in the spec below, in the current directory.
Read CLAUDE.md, AGENTS.md or README.md first, if present. Run the repo's own tests. Do not commit or push, and do not weaken or delete existing tests.
$feedback
SPEC
$spec" >"$log/doer-$n" 2>&1 || die "doer agent failed; see $log/doer-$n"

  git -C "$work" add -A
  git -C "$work" diff --cached --quiet || git -C "$work" commit -qm "$name: round $n" || die "commit failed"
  # The handoff is a commit id and nothing else: no report, no reasoning.
  git -C "$verify" checkout -q --detach "$(git -C "$work" rev-parse HEAD)" || die "handoff failed"

  problems=
  if ! run_in "$verify" "$SETUP" >"$log/setup-$n" 2>&1; then
    problems="Installing or preparing the project fails:
$(tail -n 40 "$log/setup-$n")"
  elif ! run_in "$verify" "$TEST" >"$log/test-$n" 2>&1; then
    problems="The repo's own tests fail:
$(tail -n 40 "$log/test-$n")"
  fi
  git -C "$verify" reset -q --hard && git -C "$verify" clean -fdq
  judge || problems="$problems
$(cat "$log/fails")"

  if [ -z "$problems" ]; then
    echo "blind-loop: PASS in round $n. Review: git diff $base $branch"
    git -C "$root" diff --stat "$base" "$branch"
    exit 0
  fi
  echo "$problems"
  feedback="An earlier attempt is already in this directory. These problems remain; fix their cause:
$problems
"
done
echo "blind-loop: STOPPED after $rounds rounds. A person should decide whether the work, the checks ($checks) or the spec is wrong. Work so far: $branch"
exit 1
