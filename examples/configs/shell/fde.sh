# shellcheck shell=bash
# Shell helpers for customer work. For bash and zsh.

export PATH="$HOME/.fde-toolkit/bin:$PATH"
export AWS_PAGER=""     # print AWS output directly instead of opening a pager

# Show which accounts your next command would use.
where-am-i() {
  echo "AWS profile:        ${AWS_PROFILE:-none set}"
  echo "Kubernetes context: $(kubectl config current-context 2>/dev/null || echo none)"
  echo "Google project:     ${CLOUDSDK_CORE_PROJECT:-none set}"
  echo "Git email:          $(git config user.email 2>/dev/null || echo none)"
}

# Trust a customer's certificate file in the common tools, for this terminal only.
# Usage: use-ca /path/to/company-ca-bundle.pem
# Use a bundle that also holds the public certificates, or public sites will fail.
use-ca() {
  if [ ! -r "$1" ]; then echo "Cannot read: $1" >&2; return 1; fi
  export SSL_CERT_FILE="$1" CURL_CA_BUNDLE="$1" REQUESTS_CA_BUNDLE="$1"
  export NODE_EXTRA_CA_CERTS="$1" AWS_CA_BUNDLE="$1" GIT_SSL_CAINFO="$1"
  echo "Using $1 in this terminal."
}

# Send traffic through a customer's proxy, for this terminal only.
# Usage: use-proxy http://proxy.example:3128     or: use-proxy off
use-proxy() {
  if [ "${1:-}" = off ]; then
    unset HTTPS_PROXY HTTP_PROXY NO_PROXY https_proxy http_proxy no_proxy
    echo "Proxy off."
  elif [ -n "${1:-}" ]; then
    export HTTPS_PROXY="$1" HTTP_PROXY="$1" https_proxy="$1" http_proxy="$1"
    export NO_PROXY="localhost,127.0.0.1" no_proxy="localhost,127.0.0.1"
    echo "Proxy on."
  else
    echo "Usage: use-proxy URL | off" >&2
    return 1
  fi
}
