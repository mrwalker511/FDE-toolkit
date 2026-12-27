#!/usr/bin/env bash
# Runs before file and shell tools. Stops the assistant from opening files that
# usually hold passwords or keys, so they do not end up in a chat transcript.
# This is a safety net for mistakes, not a security boundary.
# Usage: protect-secrets.sh <claude-code|copilot|codex>   (hook JSON on stdin)
assistant=${1:-claude-code}
source "$(dirname "${BASH_SOURCE[0]}")/deny.sh" || exit 2

if ! input=$(jq -c .) || [[ -z "$input" ]]; then
  deny "$assistant" "Blocked: could not read the tool call (is jq installed?)."
fi
cwd=$(jq -r '.cwd // "."' <<<"$input")

shopt -s nocasematch   # .ENV and .env are the same file on a Mac
set -f                 # never expand * in a command we are only inspecting

check() { # check <path or word>
  local path=$1 name
  name=${path%/}
  name=${name##*/}
  case "$name" in
    .env.example | .env.sample | .env.template | .env.dist | *.pub) return ;;
    .env | .env[.*?]* | .envrc | .netrc | .pgpass | .pypirc | .git-credentials) ;;
    id_rsa* | id_ed25519* | id_ecdsa* | id_dsa*) ;;
    ?*.pem | ?*.p12 | ?*.pfx | ?*.tfstate | ?*.tfstate.backup) ;;
    service-account*.json | service_account*.json) ;;
    ?*.key) # "obj.key" is common in code, so only count files that exist
      path=${path/#\~/$HOME}
      [[ "$path" == /* ]] || path="$cwd/$path"
      [[ -e "$path" ]] || return ;;
    *)
      case "/$path" in
        */.aws/credentials | */.kube/config | */.docker/config.json) ;;
        *) return ;;
      esac ;;
  esac
  deny "$assistant" "Blocked by fde-toolkit: '$1' usually holds secrets. Do not look for a way around this. Ask the person for the variable names you need, not the values."
}

# File tools: Read, Edit, Write, Grep and similar.
while IFS= read -r path; do
  [[ -n "$path" ]] && check "$path"
done < <(jq -r '.tool_input | objects | (.file_path, .path, .notebook_path, .glob) | strings' <<<"$input")

# Shell commands and patches. A patch may arrive as a plain string.
cmd=$(jq -r '.tool_input | if type == "string" then . else (.command? // .patch? // .input? // "") end | strings' <<<"$input")

if [[ "$cmd" == *"*** Begin Patch"* ]]; then
  # Only the file names matter, not the code inside the patch.
  while IFS= read -r path; do check "$path"; done < <(
    sed -nE 's/^\*\*\* (Add File|Update File|Delete File|Move to): (.*)$/\2/p' <<<"$cmd")
  exit 0
fi

# Split into simple commands, then look at each word.
while IFS= read -r part; do
  part=$(sed -E "s/--env-file[= ]+[^ ]+//g; s/[\"',:=]/ /g" <<<"$part")
  read -ra words <<<"$part"
  # These name a file or load it without showing what is inside.
  case "${words[0]:-} ${words[1]:-}" in
    "echo "* | "printf "* | "ls "* | "test "* | "[ "* | "[[ "* | "source "* | ". "*) continue ;;
    "git commit" | "git check-ignore" | "git status" | "git rm") continue ;;
  esac
  for word in ${words[@]+"${words[@]}"}; do check "$word"; done
done < <(tr ';&|()<>`' '\n' <<<"$cmd")
exit 0
