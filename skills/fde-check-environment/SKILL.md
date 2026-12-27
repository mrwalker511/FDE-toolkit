---
name: fde-check-environment
description: Check that a customer machine or network is ready before starting work or a deployment. Covers tools, disk space, proxy, certificates, and which hosts can be reached. Use for setup problems and "it works on my machine".
---

# Check a customer environment

Goal: find blockers before they cost a day, and give the customer's IT team requests they can act on.

1. Work out what the project needs. Read the README, CI workflow, Dockerfile and config for tool versions and for every host it talks to: APIs, databases, package registries, container registries.
2. Run `~/.fde-toolkit/bin/fde-env-check host1 host2:port ...` with those hosts. It is read-only.
3. Compare the versions it prints with what the project asks for.
4. For each failed web host, run `~/.fde-toolkit/bin/fde-http-probe URL` for detail.
5. Check which accounts are active, such as `aws sts get-caller-identity` or `kubectl config current-context`. Confirm with the person that these are the right ones, and say so clearly if one is production.

Never get past a certificate error by turning checks off (`curl -k`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `verify=False`). Ask for the company's CA file instead. Do not install or upgrade anything without asking.

## Report

Start with **Ready** or **Not ready**. Then a table: need, what was found, status, fix, and who can fix it.

For anything the customer's IT team must do, write a message ready to send with the exact host, port, direction, reason and the error seen.
