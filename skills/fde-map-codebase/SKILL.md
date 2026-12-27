---
name: fde-map-codebase
description: Learn an unfamiliar customer codebase quickly and explain how it works. Use when starting on a new repo, or when asked for an overview, onboarding notes, or where a feature lives.
---

# Map a codebase

Goal: a short, correct explanation someone can act on today, not a full description of every file.

1. Run `~/.fde-toolkit/bin/fde-repo-map` in the repo. If it is missing, use `git ls-files` and `git log`.
2. Read the README, the main config file, the CI workflow and the deploy files it lists. CI shows how the project is really built and tested, even when the README is out of date.
3. Find the entry points (web server, job, command line). Pick one important user action and follow it through the code from the request to the database or outside service and back.
4. List every outside dependency: databases, queues, APIs, login providers. Note where each is configured. Name the settings, never print their values.
5. Look at the files that change most. They show where the risk and the active work are.

Do not change code or install packages while mapping. Ask before you run the project.

## Report

- **What it does**, in two sentences
- **How it fits together**: the main parts, plus the one flow you followed, with file paths and line numbers
- **How to run, test and deploy it**: say which commands you ran and which you only read about
- **Outside services** and where they are configured
- **Risks and surprises**, most important first
- **Questions for the customer**: only what the code cannot answer

Mark each guess as a guess. If the docs and the code disagree, say so and trust the code.
