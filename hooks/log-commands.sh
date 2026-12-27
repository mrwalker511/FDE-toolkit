#!/usr/bin/env bash
# Runs after a shell command. Saves what was run, when and where, so you can
# answer "what did you change?" at a customer. Command output is never saved.
# Common secret formats are replaced with [hidden], but check a log before sharing it.
# Logs: ~/.fde-toolkit/logs/YYYY-MM-DD.jsonl (one JSON record per line, UTC)
umask 077   # only you can read the logs
dir="${FDE_LOG_DIR:-$HOME/.fde-toolkit/logs}"
mkdir -p "$dir" || exit 0
jq -c -L "$(dirname "${BASH_SOURCE[0]}")" --arg assistant "${1:-unknown}" '
  include "redact";
  select(.tool_input.command? | type == "string")
  | {time: (now | todate), assistant: $assistant, folder: .cwd, command: (.tool_input.command | hide)}
' >>"$dir/$(date -u +%F).jsonl"
exit 0
