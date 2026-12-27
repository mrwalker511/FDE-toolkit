---
name: fde-debug-integration
description: Find why an API, webhook, login (OAuth, SSO) or data sync between two systems is failing. Use for 401, 403, 404, 429 or 5xx errors, timeouts, certificate errors, missing webhooks or mismatched data.
---

# Debug an integration

Goal: prove which side is failing, and where, before changing any code.

1. **Write down the failure.** The exact error, when it started, whether it happens every time, and what changed just before. Ask for one failing example with a time and a request ID.
2. **Find the layer that breaks.** Run `~/.fde-toolkit/bin/fde-http-probe URL`. Check in this order and stop at the first failure: name lookup, connection, certificate, login, permission, request format, server error.
3. **Compare with one that works.** Another environment, an older version, a different account, or the example in the vendor's docs. List every difference.
4. **Test one idea at a time.** Say what you expect to see before each test.
5. **Fix the cause, then show it works** by repeating the failing example. Add a test when the fix is in code.

## Common causes

- **401**: expired token, wrong environment's key, a clock that is off, or an extra space or line break in the secret
- **403**: missing scope or role, or an IP allow list
- **404**: wrong base URL, API version, region or tenant ID
- **Works locally, fails on the server**: proxy, firewall, missing CA file, or a missing setting
- **Webhook never arrives**: check the sender's delivery log first, then whether your address can be reached from outside
- **Webhook signature fails**: the body was parsed before checking. The signature covers the raw bytes.
- **Duplicate or missing records**: retries without a unique key, paging, time zones, or rate limits

## Rules

- Use read-only requests. Ask before you send anything that creates, changes or deletes data in a real system.
- Pass secrets through environment variables and never print them. Run logs through `~/.fde-toolkit/bin/fde-redact --pii` before they are shared.

## Report

What fails, which side owns it, the evidence, the fix, and how you confirmed it. If the vendor or customer must fix it, write a message they can act on with the request ID, time, request and reply, all with secrets removed. If you have not proved the cause, say so and give the next test.
