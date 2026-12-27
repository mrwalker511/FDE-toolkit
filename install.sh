#!/usr/bin/env bash
# Installs the hooks for your user account. Nothing is written to a customer's repo.
# Safe to run again: it replaces its own entries and leaves your other hooks alone.
set -euo pipefail

usage() {
  echo "Usage: ./install.sh [--uninstall] <claude-code|copilot|codex|all>" >&2
  exit 1
}

uninstall=false
if [[ "${1:-}" == --uninstall ]]; then uninstall=true; shift; fi
[[ $# -eq 1 ]] || usage
case "$1" in
  all) assistants=(claude-code copilot codex) ;;
  claude-code | copilot | codex) assistants=("$1") ;;
  *) usage ;;
esac
command -v jq >/dev/null || { echo "Please install jq first (brew install jq, or apt install jq)." >&2; exit 1; }

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
hooks_dir="$HOME/.fde-toolkit/hooks"

if ! $uninstall; then
  mkdir -p "$hooks_dir"
  cp "$repo"/hooks/*.sh "$hooks_dir/"
  chmod +x "$hooks_dir"/*.sh
fi

for assistant in "${assistants[@]}"; do
  case "$assistant" in
    claude-code) config="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" ;;
    codex) config="${CODEX_HOME:-$HOME/.codex}/hooks.json" ;;
    copilot) config="${COPILOT_HOME:-$HOME/.copilot}/hooks/fde-toolkit.json" ;;
  esac

  if $uninstall && [[ ! -e "$config" ]]; then
    echo "$assistant: nothing to remove"
    continue
  fi
  mkdir -p "$(dirname "$config")"
  old='{}'
  if [[ -s "$config" ]]; then
    old=$(jq . "$config") || { echo "$config is not valid JSON. Fix it, then run this again." >&2; exit 1; }
    cp "$config" "$config.fde-backup"
  fi

  # Drop our earlier entries, then add the current ones.
  new=$(jq --arg dir "$hooks_dir" --argjson uninstall "$uninstall" --slurpfile ours "$repo/$assistant/hooks.json" '
    def is_ours: (.command? // "") | contains($dir + "/");
    (.hooks // {} | map_values(
        map(if .hooks then .hooks |= map(select(is_ours | not)) else . end)
        | map(select(.hooks != []))) | with_entries(select(.value != []))) as $kept
    # Claude Code also needs one permission rule (see claude-code/README.md).
    | ($ours[0].permissions.allow // []) as $rules
    | if $rules == [] then . else .permissions.allow = ((.permissions.allow // []) - $rules) end
    | if $uninstall then .hooks = $kept
      else ($ours[0] | (.. | .command? | strings) |= sub("__HOOKS__"; $dir)) as $add
        | . + ($add | del(.hooks, .permissions))
        | if $rules == [] then . else .permissions.allow += $rules end
        | .hooks = reduce ($add.hooks | to_entries[]) as $e ($kept; .[$e.key] += $e.value)
      end
    | if .hooks == {} then del(.hooks) else . end
    | if .permissions.allow? == [] then del(.permissions.allow) else . end
    | if .permissions == {} then del(.permissions) else . end' <<<"$old")

  if $uninstall && [[ "$assistant" == copilot ]]; then
    rm "$config" # this file only ever holds our hooks
  else
    # Write through the existing file so a symlinked config stays a symlink.
    printf '%s\n' "$new" >"$config"
  fi
  if $uninstall; then echo "$assistant: removed from $config"; else echo "$assistant: installed in $config"; fi
done

$uninstall || echo "Restart the assistant to load the hooks."
if ! $uninstall && [[ " ${assistants[*]} " == *" codex "* ]]; then
  echo "Codex: run /hooks once and approve them. Codex skips new hooks until you do."
fi
