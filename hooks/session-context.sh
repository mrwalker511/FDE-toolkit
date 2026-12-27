#!/usr/bin/env bash
# Runs when a session starts. Tells the assistant which branch, stack and cloud
# accounts are active, and warns when one of them looks like production.
# It reads local settings only and never calls a cloud service.
input=$(cat)
cwd=$(jq -r '.cwd // empty' <<<"$input")
if [[ -n "$cwd" ]]; then cd "$cwd" 2>/dev/null || exit 0; fi

notes="Environment at session start (from fde-toolkit):"
add() { notes+=$'\n'"- $1"; }

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  branch=$(git symbolic-ref --quiet --short HEAD || echo "none (detached)")
  add "Git branch: $branch, files with uncommitted changes: $(git status --porcelain | wc -l | tr -d ' ')"
fi

stack=""
for f in package.json pnpm-lock.yaml yarn.lock pyproject.toml requirements.txt go.mod Cargo.toml pom.xml \
  build.gradle Gemfile Makefile Dockerfile docker-compose.yml compose.yaml; do
  [[ -e "$f" ]] && stack+=" $f"
done
[[ -n "$stack" ]] && add "Project files:$stack"

targets=""
target() { # target <label> <value>
  [[ -n "$2" ]] || return 0
  add "$1: $2"
  targets+=" $2 "
}
target "AWS profile" "${AWS_PROFILE:-}"
target "Google Cloud project" "${CLOUDSDK_CORE_PROJECT:-${GOOGLE_CLOUD_PROJECT:-}}"
target "Azure subscription" "${ARM_SUBSCRIPTION_ID:-}"
if command -v kubectl >/dev/null 2>&1; then
  target "Kubernetes context" "$(kubectl config current-context 2>/dev/null)"
fi
[[ -r .terraform/environment ]] && target "Terraform workspace" "$(<.terraform/environment)"

shopt -s nocasematch
prod='[^a-z](prod|production|prd|live)[^a-z]'
if [[ "$targets" =~ $prod ]]; then
  add "WARNING: at least one target above looks like PRODUCTION. Use read-only commands there unless the person clearly asks for a change."
fi

# Copilot reads the top-level field. Claude Code and Codex read the nested one.
if [[ "${1:-}" == copilot ]]; then
  jq -n --arg n "$notes" '{additionalContext: $n}'
else
  jq -n --arg n "$notes" '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $n}}'
fi
