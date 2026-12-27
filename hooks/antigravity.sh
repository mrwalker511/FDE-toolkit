#!/usr/bin/env bash
# Lets Antigravity CLI (agy) use the shared hooks. It sends and expects different
# JSON from the other three assistants, so this script translates both ways.
# Usage: antigravity.sh <SessionStart|PreToolUse|PostToolUse>   (hook JSON on stdin)
# Antigravity ignores a hook that fails, so every error here has to print a "deny".
hooks="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
event=${1:-}
input=$(cat)

# Same shape as the other assistants: tool_name, tool_input and cwd.
shared=$(jq -c '
  {run_command: "Bash", read_file: "Read", write_file: "Write", edit_file: "Edit"} as $names
  | (.toolCall // {}) as $call
  | {cwd: (.cwd // .workspacePaths[0]?), tool_name: ($names[$call.name // ""] // $call.name),
     tool_input: ({command: $call.args.CommandLine?, file_path: $call.args.Path?}
       | with_entries(select(.value != null)))}' <<<"$input" 2>/dev/null)

case "$event" in
  PreToolUse)
    if [[ -z "$shared" ]]; then
      echo '{"decision":"deny","reason":"Blocked by fde-toolkit: could not read the tool call (is jq installed?)."}'
      exit 0
    fi
    for guard in block-dangerous-commands protect-secrets; do
      if ! reason=$("$hooks/$guard.sh" antigravity <<<"$shared" 2>&1); then
        jq -n --arg r "${reason:-Blocked by fde-toolkit: $guard failed.}" '{decision: "deny", reason: $r}' ||
          echo '{"decision":"deny","reason":"Blocked by fde-toolkit."}'
        exit 0
      fi
    done
    echo '{}' ;;
  PostToolUse)
    "$hooks/log-commands.sh" antigravity <<<"$shared"
    # Trim the result here instead of changing the command, so your
    # permission rules for test commands keep working.
    if [[ "$("$hooks/trim-test-output.sh" copilot <<<"$shared")" == *modifiedArgs* ]]; then
      jq -c '(.result // "" | tostring | split("\n")) as $lines
        | if ($lines | length) > 100 then {overwriteResult: ($lines[-100:] | join("\n"))} else {} end' <<<"$input"
    else
      echo '{}'
    fi ;;
  SessionStart)
    "$hooks/session-context.sh" copilot <<<"$shared" |
      jq -c '{injectSteps: [{systemMessage: {systemMessage: .additionalContext}}]}' ;;
  *) echo '{}' ;;
esac
