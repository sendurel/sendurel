#!/bin/bash
# tools/lint/hook.sh [--remove]
# Writes the hook that has git run the quick checks,
# with the sign-off, before each push from this
# checkout. A hook that is there and is not this one
# is left. `git push --no-verify` passes it once.
# Run from the root.
set -euo pipefail
H=$(git rev-parse --git-path hooks)/pre-push
MARK="# written by tools/lint/hook.sh"
if [ -e "$H" ] && ! grep -qF "$MARK" "$H"; then
  echo "hook: $H is another hook, and stays" >&2
  exit 1
fi
if [ "${1:-}" = --remove ]; then
  rm -f "$H"
  echo "hook: removed"
  exit 0
fi
mkdir -p "$(dirname "$H")"
cat > "$H" <<X
#!/bin/sh
$MARK
cd "\$(git rev-parse --show-toplevel)" || exit 1
exec bash tools/lint/check.sh --signoff < /dev/null
X
chmod +x "$H"
echo "hook: the quick checks run before each push"
