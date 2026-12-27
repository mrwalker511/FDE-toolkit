#!/usr/bin/env bash
# Runs before a shell command. Blocks commands that are hard to undo in a
# customer's environment and tells the assistant to hand them to you.
# This is a safety net for mistakes, not a security boundary.
# Usage: block-dangerous-commands.sh <claude-code|copilot|codex>   (hook JSON on stdin)
# To switch it off for one session, start the assistant with
# FDE_ALLOW_DANGEROUS=1 in its environment.
[[ "${FDE_ALLOW_DANGEROUS:-}" == 1 ]] && exit 0
assistant=${1:-claude-code}
source "$(dirname "${BASH_SOURCE[0]}")/deny.sh" || exit 2

if ! cmd=$(jq -r '.tool_input.command? // ""'); then
  deny "$assistant" "Blocked: could not read the command (is jq installed?)."
fi
# Join continued lines, turn other line breaks into ";", squeeze spaces.
cmd=${cmd//$'\\\n'/ }
cmd=${cmd//$'\n'/;}
cmd=$(tr -s '[:space:]' ' ' <<<"$cmd")

shopt -s nocasematch

# Where a command can start: the beginning, after ; & | ( ` or inside sh -c "..."
start="(^|[;&|(\`]|sh -[a-z]*c [\"'])[[:space:]]*((sudo|time|nohup|xargs|env|do|then|else)( -[^ ]+)* +|[A-Za-z_][A-Za-z0-9_]*=[^ ]* +)*([^ ;&|]*/)?"
rest='[^;&|]*'               # the rest of the same command
end="([[:space:]\"';&|)]|\$)" # end of a word
git="git( -c [^ ]+| --?[a-z-]+(=[^ ]+)?)*"

block_if() { # block_if <regex after start> <reason>
  local re="$start$1"
  if [[ "$cmd" =~ $re ]]; then
    deny "$assistant" "Blocked by fde-toolkit: $2 Do not look for a way around this. Show the person the exact command and let them run it."
  fi
}

rm_flag="rm( $rest)? (-[a-z]*r[a-z]*|--recursive)( $rest)?"
block_if "$rm_flag [\"']?(/|/\\*|~/?|~/\\*|\\\$\\{?HOME\\}?/?|\\\$\\{?HOME\\}?/\\*|\\.\\.?/?|\\*|\\./\\*)$end" \
  "this deletes a whole folder tree (root, home, or the current folder)."
block_if "$git push( $rest)? (--force|-[a-z]*f[a-z]*|\\+[^ ]+)$end" \
  "a force push can erase other people's commits. --force-with-lease is allowed."
block_if "$git reset( $rest)? --hard$end" "this throws away uncommitted work."
block_if "$git clean( $rest)? (-[a-z]*f[a-z]*|--force)$end" "this deletes untracked files for good."
block_if "(terraform|tofu|terragrunt|pulumi)( $rest)? destroy$end" "this tears down infrastructure."
block_if "(terraform|tofu|terragrunt)( $rest)? apply( $rest)? --?auto-approve" \
  "this changes infrastructure with no review step."
block_if "(kubectl|oc)( $rest)? delete$end" "this deletes live cluster resources."
block_if "helm( $rest)? (uninstall|delete)$end" "this removes a deployed release."
block_if "aws( $rest)? (delete|terminate)-[a-z-]+" "this deletes cloud resources."
block_if "aws( $rest)? s3 (rb$end|rm( $rest)? --recursive)" "this deletes stored data."
block_if "(gcloud|az)( $rest)? delete$end" "this deletes cloud resources."
block_if "docker( $rest)? (system prune|volume (rm|prune))$end" "this can delete container data."
block_if "(mkfs[^ ]*|dd( $rest)? of=/dev/(sd|hd|nvme|disk|rdisk|vd|xvd))" "this overwrites a disk."
block_if "(psql|mysql|mariadb|sqlite3|sqlcmd|snowsql|bq|clickhouse-client)( .*)?(drop (table|database|schema)|truncate )" \
  "this deletes database data."

# Also catch: echo "drop table x" | psql
piped_sql='(drop (table|database|schema)|truncate table).*\| *(psql|mysql|mariadb|sqlite3)'
pipe_to_shell='(curl|wget) [^;&|]*\| *(sudo +)?(ba|z|da)?sh([ ;&|)]|$)'
if [[ "$cmd" =~ $piped_sql ]]; then
  deny "$assistant" "Blocked by fde-toolkit: this deletes database data. Show the person the exact command and let them run it."
elif [[ "$cmd" =~ $pipe_to_shell ]]; then
  deny "$assistant" "Blocked by fde-toolkit: this runs a downloaded script unread. Download it to a file, read it, then ask the person."
fi
exit 0
