
---
title: "Deploy from a Coding Agent | InstaVM Documentation"

Skip to main content

On this page

If you already build inside Claude Code, Codex, GitHub Copilot, Gemini CLI, AMP, or another coding agent, you can keep deployment in the same conversation by installing the InstaVM skill.

## Install the skill ​

```bash
npx skills add  --skill use-instavm
```

Skill page: skills.sh/instavm/skills/use-instavm

Background and demo: Deploy from your coding agent with the InstaVM Skill

## What the skill can do ​

With the skill installed, your coding agent can:

- create a VM or choose the right runtime for the app
- deploy the project it just edited
- decide whether the resulting share should be public or private
- tighten or open network egress for the workload
- snapshot a working environment for reuse
- return the URL, VM ID, or SSH target in the same session

## When to use the skill instead of the CLI ​

| Workflow | Best when |
| --- | --- |
| `instavm deploy` | You are already in a terminal and want the shortest direct path from repo to share URL |
| InstaVM skill | You are already working inside a coding agent and want the agent to make infra decisions in the same conversation |

## Example prompts ​

- `Deploy this repo on InstaVM and return the share URL.`
- `Ship this app on InstaVM, keep the share private, and tell me how to SSH in.`
- `Deploy this project, restrict egress after install, and save a snapshot when the health check passes.`

## Why this is different from an app using InstaVM as a tool ​

This workflow is about a coding agent deploying the app it is editing. If you want to build your own app or agent that calls InstaVM as a tool for code execution, start with Build an AI Agent Code Execution Tool instead.

## Next steps ​

- Quickstart \-\- direct CLI deployment path
- Deploy a Web App \-\- deploy flags and VM lifecycle follow-ups
- CLI \-\- installed CLI basics

- Install the skill
- What the skill can do
- When to use the skill instead of the CLI
- Example prompts
- Why this is different from an app using InstaVM as a tool
- Next steps
