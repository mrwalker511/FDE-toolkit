#!/usr/bin/env bash
# Runs before a shell command. Keeps only the last 100 lines of test output,
# so long test runs do not fill the assistant's context.
# Usage: trim-test-output.sh <claude-code|copilot|codex>   (hook JSON on stdin)
assistant=${1:-claude-code}
input=$(cat)
cmd=$(jq -r '.tool_input.command? // ""' <<<"$input")
# Only plain test commands. Anything with pipes, chains or redirects is left alone.
pattern='^(npm (run )?test|pnpm (run )?test|yarn test|pytest|python3? -m pytest|go test|cargo test)( [^;&|<>`$#\\[:cntrl:]]*)?$'
if [[ "$cmd" =~ $pattern ]]; then
  # Codex ignores a rewritten command unless the hook also says "allow".
  # In Claude Code "allow" would skip your permission prompt, so it is left out there.
  jq --arg c "set -o pipefail; $cmd 2>&1 | tail -n 100" --arg assistant "$assistant" '
    (.tool_input + {command: $c}) as $new
    | if $assistant == "copilot" then {modifiedArgs: $new}
      else {hookSpecificOutput: ({hookEventName: "PreToolUse", updatedInput: $new}
        + if $assistant == "codex" then {permissionDecision: "allow"} else {} end)}
      end' <<<"$input"
else
  echo '{}'
fi
