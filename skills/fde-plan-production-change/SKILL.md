---
name: fde-plan-production-change
description: Write a step-by-step runbook with checks and a rollback for a risky change to a live customer system. Use before a production deploy, database migration, config or infrastructure change.
---

# Plan a production change

Goal: a runbook another engineer could follow under pressure. You write the plan. A person runs the steps that change production.

1. Say exactly what changes, on which system, and why now.
2. Look at the live state with read-only commands. Confirm the active account and environment first. Do not rely on what the code says is deployed.
3. List what depends on it and what users would notice if it fails.
4. Choose the safest way: behind a flag, a few users first, or in steps that work with both the old and new version. For databases, add the new thing first and remove the old one in a later release.
5. Write the rollback **before** the steps. If something cannot be undone, such as deleted data, say so at the top and require a tested backup.
6. Rehearse in a test environment when there is one. Say so if it was not rehearsed.

## Runbook

- **Summary**: change, system, owner, time window, risk (low, medium, high) with the reason
- **Before you start**: approvals, backup, who to tell, checks that must pass
- **Steps**: numbered. Each has the exact command, the expected result, and what to do if it differs
- **Stop and roll back if**: clear limits, such as an error rate above a number
- **Rollback**: exact commands, how long it takes, and how to confirm it worked
- **After**: what to watch and for how long

Mark steps that change something with **CHANGES PRODUCTION**. Replace secrets with variable names. Do not run those steps yourself unless the person clearly tells you to run that exact step.
