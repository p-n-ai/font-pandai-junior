#!/usr/bin/env bash
# Rejects AI tools recorded as contributors. See AGENTS.md for the rule.
#
#   check-ai-attribution.sh --message-file <file>   check one commit message
#   check-ai-attribution.sh <git rev-list args>     check commits, e.g. main..HEAD
#
# A commit fails when:
#   - a "*-by:" trailer (Co-authored-by, Signed-off-by, ...) names an AI tool
#   - a "Generated with / Created by / ..." line names an AI tool
#   - its author or committer identity is an AI tool
# Ordinary mentions, such as "Update CLAUDE.md", are allowed.
#
# Note: a person whose name matches a tool name (for example "Claude") is
# flagged too. Narrow AI_NAMES below if that ever affects a real contributor.

set -u

AI_NAMES='claude|anthropic|cursor|codex|openai|chatgpt|gpt-?[0-9]|copilot|gemini|devin[ -]?ai|aider|windsurf|codeium|tabnine|amazon q|codewhisperer|sourcegraph cody|replit|jules|openhands|cline|roo code|sweep ai'

TRAILER_RE="^[[:space:]]*[a-z-]+-by:.*($AI_NAMES)"
FOOTER_RE="(generated|created|written|authored|assisted|co-authored|built|made)[[:space:]]+(with|by|using)[^a-z0-9]+(.*[^a-z0-9])?($AI_NAMES)"
IDENTITY_RE="($AI_NAMES)|\\[bot\\]"

# Prints offending lines of a commit message read from stdin.
scan_message() {
  grep -n -i -E -e "$TRAILER_RE" -e "$FOOTER_RE"
}

fail_help() {
  cat >&2 <<'EOF'

AI tools must not be recorded as contributors in this repository.
Remove the lines above (git commit --amend, or rebase for older commits),
and make sure the author and committer are a human with a GitHub account.
See AGENTS.md.
EOF
}

if [ "${1:-}" = "--message-file" ]; then
  file="${2:?usage: $0 --message-file <file>}"
  # Drop everything below the scissors line (git commit -v) and comment lines.
  hits=$(sed -e '/^# -\{24\} >8 -\{24\}$/,$d' -e '/^#/d' "$file" | scan_message)
  if [ -n "$hits" ]; then
    echo "Commit message contains AI attribution:" >&2
    echo "$hits" >&2
    fail_help
    exit 1
  fi
  exit 0
fi

if [ "$#" -eq 0 ]; then
  echo "usage: $0 --message-file <file> | <git rev-list args>" >&2
  exit 2
fi

commits=$(git rev-list "$@") || exit 2
status=0
for sha in $commits; do
  problems=""
  identity=$(git show -s --format='author:    %an <%ae>%ncommitter: %cn <%ce>' "$sha")
  bad_identity=$(echo "$identity" | grep -i -E "$IDENTITY_RE")
  [ -n "$bad_identity" ] && problems="$bad_identity"
  bad_message=$(git show -s --format='%B' "$sha" | scan_message)
  if [ -n "$bad_message" ]; then
    problems="${problems:+$problems
}$bad_message"
  fi
  if [ -n "$problems" ]; then
    echo "Commit $(git show -s --format='%h %s' "$sha") has AI attribution:" >&2
    echo "$problems" | sed 's/^/  /' >&2
    status=1
  fi
done

[ "$status" -ne 0 ] && fail_help
exit "$status"
