# Instructions for AI coding assistants

<!-- Codex, Copilot and Antigravity read this file. Claude Code reads it through CLAUDE.md.
     Replace every [bracket] and delete what does not apply. Short works best. -->

## Project

[One or two sentences: what this does and who uses it.]

## Commands

- Install: `[npm ci]`
- Test: `[npm test]`
- Lint: `[npm run lint]`
- Run locally: `[npm run dev]`

## Rules

- Run the tests and the linter before you say a change is done.
- Follow the patterns already in the code. Ask before you add a dependency.
- Never read, print or commit secrets. Refer to settings by name only.
- Do not deploy, run migrations or touch production. Write the command down for a person to run.
- Do not edit: `[generated folders, vendored code]`

## Good to know

- [The surprise that cost someone a day, and how to avoid it.]
