---
name: fde-write-handoff
description: Write a handoff document or status update from the real work done, using commits, open changes and the command log. Use at the end of an engagement, week or shift, or when passing work to a customer or teammate.
---

# Write a handoff

Goal: the next person can carry on without calling you.

1. Ask who will read it if that is not clear. A customer's engineers, a manager and a teammate need different things.
2. Collect the facts. Run `~/.fde-toolkit/bin/fde-work-summary --days N` in the repo. Read the changes behind the important commits, not only their titles.
3. Check what is true now: do the tests pass, what is deployed, what is still on a branch?
4. Ask the person for what the files cannot show: decisions made in meetings, promises to the customer, who to contact.

## Handoff document

- **Where things stand**: three sentences
- **What was delivered**, with links or paths
- **How to run, deploy and check it**
- **Decisions and why**, including options that were rejected
- **Not finished and known problems**, most important first, each with the next step
- **Access to remove or pass on**: accounts, keys and temporary settings, by name only
- **Contacts**

For a short status update, use only: done, next, blocked and what you need from the reader.

## Rules

- Never call something done, tested or deployed unless you checked. Say "not checked" if you did not.
- The command log can hold private details. Use it to jog your memory and do not paste it in.
- Leave out secrets and internal comments about the customer. Run the finished file through `~/.fde-toolkit/bin/fde-redact` and compare.
- Save it outside the customer's repo unless the person asks for it there.
