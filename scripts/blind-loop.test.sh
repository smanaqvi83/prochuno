#!/usr/bin/env bash
# Self-check for blind-loop.sh with fake agents: no model, no network, no cost.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
export TMPDIR=$t SEEN=$t/seen
mkdir -p "$t/repo/scripts" "$SEEN"; cd "$t/repo"
cp "$here/blind-loop.sh" scripts/
echo 'SETUP=true TEST="test -f keep"' >scripts/blind-loop.conf
touch keep; echo 'out.txt must say hello' >"$t/spec"
git init -q; git config user.name t; git config user.email t@t
git add -A; git commit -qm base

cat >"$t/checker" <<'EOF'
#!/usr/bin/env bash
echo "$1" >"$SEEN/checker"; ls -A >"$SEEN/checker-files"
mkdir .blind-checks
cat >.blind-checks/check.sh <<'C'
# SECRET-CHECK-CODE
got=$(cat "$1/out.txt" 2>/dev/null)
[ "$got" = hello ] || { echo "FAIL: out.txt says hello | got: $got"; exit 1; }
C
EOF
cat >"$t/doer" <<'EOF'
#!/usr/bin/env bash
n=$(ls "$SEEN" | grep -c '^doer' || true); echo "$1" >"$SEEN/doer$n"
[ -e .blind-checks ] && touch "$SEEN/leak"
echo DOER-REASONING
if [ "$n" = 0 ]; then echo wrong >out.txt; else echo hello >out.txt; fi
EOF
cat >"$t/lazy" <<'EOF'
#!/usr/bin/env bash
echo wrong >out.txt
EOF
cat >"$t/vacuous" <<'EOF'
#!/usr/bin/env bash
mkdir .blind-checks; echo 'exit 0' >.blind-checks/check.sh
EOF
chmod +x "$t"/{checker,doer,lazy,vacuous}
loop() { CHECKER=$1 DOER=$2 scripts/blind-loop.sh "$3" "$t/spec" >"$t/out" 2>&1; }
no() { echo "not ok: $*"; cat "$t/out"; exit 1; }

loop "$t/checker" "$t/doer" fix || no "should pass in round 2"
grep -q 'PASS in round 2' "$t/out" || no "wrong round"
[ "$(git show blind/fix:out.txt)" = hello ] || no "work is not on the branch"
grep -q 'got: wrong' "$SEEN/doer1" || no "doer did not get the failure"
! grep -rq SECRET-CHECK-CODE "$SEEN"/doer* || no "doer saw the checks"
[ ! -e "$SEEN/leak" ] || no "checks were in the doer's folder"
! grep -q DOER-REASONING "$SEEN/checker" || no "checker saw the doer"
! grep -q out.txt "$SEEN/checker-files" || no "checker saw the work"
[ -z "$(git status --porcelain)" ] || no "main folder was touched"
[ "$(git worktree list | wc -l)" -eq 1 ] || no "worktrees left behind"

code=0; loop "$t/checker" "$t/lazy" lazy || code=$?
[ $code -eq 1 ] && grep -q 'STOPPED after 3' "$t/out" || no "should stop after 3 rounds"
code=0; loop "$t/vacuous" "$t/doer" vac || code=$?
[ $code -eq 2 ] && grep -q 'prove nothing' "$t/out" || no "should reject checks that always pass"
echo "ok: blind-loop"
