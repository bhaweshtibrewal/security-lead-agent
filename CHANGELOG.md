# Changelog

All notable changes to Security lead are listed here. Versions follow semantic versioning.

## v0.5.0

- New: `scripts/eight_callers.py` tries every reading door of your own app as owner, other customer, removed member, stranger and broken sign-in and shows who got in. It uses the network for the one address you name, sends GET only and never prints a sign-in or an answer. Tests and a sample app included.
- New: `references/probe-recipes.md` with the eight callers and tests for doors that write, in JavaScript and Python.
- New: `references/standing-rules.md` holds the rules that made `SKILL.md` long.
- Changed: a founder alone is the default. The agent tries the app itself, no longer only plans for others.

## v0.4.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `security-lead-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
