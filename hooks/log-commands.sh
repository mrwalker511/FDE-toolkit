#!/usr/bin/env bash
# Runs after a shell command. Saves what was run, when and where, so you can
# answer "what did you change?" at a customer. Command output is never saved.
# Common secret formats are replaced with [hidden], but check a log before sharing it.
# Logs: ~/.fde-toolkit/logs/YYYY-MM-DD.jsonl (one JSON record per line, UTC)
umask 077   # only you can read the logs
dir="${FDE_LOG_DIR:-$HOME/.fde-toolkit/logs}"
mkdir -p "$dir" || exit 0
jq -c --arg assistant "${1:-unknown}" '
  def hide:
    gsub("(?<k>://[^/\\s:@]*:)[^@\\s]+@"; "\(.k)[hidden]@")
    | gsub("(?<k>(bearer|basic) +)[a-z0-9._~+/=-]{8,}"; "\(.k)[hidden]"; "i")
    | gsub("(?<k>[a-z0-9_-]*(password|passwd|secret|token|api[_-]?key|access[_-]?key)[a-z0-9_-]*[\"\u0027]?( *[=:] *| +))(\"[^\"]*\"|\u0027[^\u0027]*\u0027|(?!\\[hidden\\])[^\\s\"\u0027]+)"; "\(.k)[hidden]"; "i")
    | gsub("(AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|xox[a-z]-[A-Za-z0-9-]{10,}"; "[hidden]");
  select(.tool_input.command? | type == "string")
  | {time: (now | todate), assistant: $assistant, folder: .cwd, command: (.tool_input.command | hide)}
' >>"$dir/$(date -u +%F).jsonl"
exit 0
