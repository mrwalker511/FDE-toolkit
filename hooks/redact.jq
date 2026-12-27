# Replaces common secret formats with [hidden]. Shared by log-commands.sh and bin/fde-redact.
def secret_name: "[a-z0-9_-]*(password|passwd|secret|token|api[_-]?key|access[_-]?key)[a-z0-9_-]*";
def secret_value: "(\"[^\"]*\"|'[^']*'|(?!\\[hidden\\])[^\\s\"']+)";
def hide:
  # user:password@host
  gsub("(?<k>://[^/\\s:@]*:)[^@\\s]+@"; "\(.k)[hidden]@")
  # Authorization: Bearer abc
  | gsub("(?<k>(bearer|basic) +)[a-z0-9._~+/=-]{8,}"; "\(.k)[hidden]"; "i")
  # password=abc, "token": "abc"
  | gsub("(?<k>" + secret_name + "[\"']?\\s*[=:]\\s*)" + secret_value; "\(.k)[hidden]"; "i")
  # --password abc
  | gsub("(?<k>--?" + secret_name + "\\s+)" + secret_value; "\(.k)[hidden]"; "i")
  # Known key formats: AWS, GitHub, OpenAI and Anthropic, Slack, Google, JWT
  | gsub("(AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|xox[a-z]-[A-Za-z0-9-]{10,}|AIza[A-Za-z0-9_-]{35}|eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+"; "[hidden]");
