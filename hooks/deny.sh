# shellcheck shell=bash
# Loaded by the blocking hooks. deny <assistant> <reason> blocks the tool call and
# tells the assistant why.
deny() {
  # Copilot hides the message of a hook that exits with 2, so it gets JSON instead.
  if [[ "$1" == copilot ]] &&
    jq -n --arg r "$2" '{permissionDecision: "deny", permissionDecisionReason: $r}'; then
    exit 0
  fi
  echo "$2" >&2
  exit 2
}
