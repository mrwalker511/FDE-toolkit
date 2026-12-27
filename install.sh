#!/usr/bin/env bash
# Installs the hooks, skills and scripts for your user account. Nothing is written to a customer's repo.
# Safe to run again: it replaces its own files and entries and leaves yours alone.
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
home="$HOME/.fde-toolkit"
hooks_dir="$home/hooks"

config_file() { # config_file <assistant>
  case "$1" in
    claude-code) echo "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" ;;
    codex) echo "${CODEX_HOME:-$HOME/.codex}/hooks.json" ;;
    copilot) echo "${COPILOT_HOME:-$HOME/.copilot}/hooks/fde-toolkit.json" ;;
  esac
}
skills_folder() { # skills_folder <assistant>
  case "$1" in
    claude-code) echo "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" ;;
    *) echo "$HOME/.agents/skills" ;; # Copilot CLI and Codex both read this one
  esac
}
is_installed() { grep -qsF ".fde-toolkit/hooks/" "$(config_file "$1")"; }

if ! $uninstall; then
  mkdir -p "$hooks_dir" "$home/bin"
  cp "$repo"/hooks/*.sh "$repo"/hooks/*.jq "$hooks_dir/"
  cp "$repo"/bin/* "$home/bin/"
  chmod +x "$hooks_dir"/*.sh "$home"/bin/*
fi

for assistant in "${assistants[@]}"; do
  config=$(config_file "$assistant")
  skills=$(skills_folder "$assistant")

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

  # Copilot and Codex share a skills folder, so keep it while the other one needs it.
  keep_skills=false
  if $uninstall; then
    for other in claude-code copilot codex; do
      if [[ "$(skills_folder "$other")" == "$skills" ]] && is_installed "$other"; then keep_skills=true; fi
    done
  fi
  if ! $keep_skills; then
    for skill in "$repo"/skills/*/; do
      name=$(basename "$skill")
      rm -rf "${skills:?}/$name"
      $uninstall && continue
      mkdir -p "$skills"
      cp -R "${skill%/}" "$skills/$name"
    done
  fi

  if $uninstall; then
    echo "$assistant: removed from $config"
  else
    echo "$assistant: hooks installed in $config, skills in $skills"
  fi
done

# Remove the shared scripts once no assistant uses them. Logs are kept.
if $uninstall && ! is_installed claude-code && ! is_installed copilot && ! is_installed codex; then
  rm -rf "$HOME/.fde-toolkit/hooks" "$HOME/.fde-toolkit/bin"
fi

$uninstall || echo "Restart the assistant to load everything."
if ! $uninstall && [[ " ${assistants[*]} " == *" codex "* ]]; then
  echo "Codex: run /hooks once and approve them. Codex skips new hooks until you do."
fi
