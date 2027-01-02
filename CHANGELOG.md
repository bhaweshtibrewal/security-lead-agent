# Changelog

All notable changes to Security lead are listed here. Versions follow semantic versioning.

## v0.5.4

- Fixed: `eight_callers.py` ended with exit 0 when every caller besides the owner got no answer, for example "429, too many requests" each time. Such a door is listed under NOT TESTED now. With no other door the exit code is 2.
- Fixed: of an answer over 3 MB only the start was compared, without a word about it. The table says so now.
- Fixed: two callers with one name (`--as other=A --as other=B`) or a caller named `nobody` were reduced to one without a word. That is refused now.
- Fixed: the text under `only_owner` was not looked for in a redirect, a refusal or a crash page. Some apps send the whole page with the redirect.
- Fixed: with a proxy set in the environment, a test on this machine sent the sign-in to that proxy. It goes straight to the app now.
- Fixed: an answer that broke off half way stopped the script with an error and exit code 1, the code for a leak.
- Fixed: a table with old Mac line ends or a cell of huge size stopped it the same way.
- Fixed: a column named `only-owner` was ignored without a word.

## v0.5.3

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.2

- The page has a new title: "Security Lead: decide if your app is safe enough to launch". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.1

- Fixed: `eight_callers.py` could print the owner's sign-in. A line break inside the variable made the web library quote it in its error. Such a value is refused now, without showing it. If you saw a line with your cookie or token in the output of v0.5.0, sign that account out.
- Fixed: a record with a short number as its id, given to a caller without any sign-in, was called "holds no id" and the run ended with exit code 0. The owner's exact answer in other hands is a LEAK now when it holds an id or a personal field of any length. When none is seen in it, for example on a web page, it is a LOOK and the exit code is 1. Write `all` under `allowed` for doors that are public on purpose. Run your list again if v0.5.0 said 0 LEAK and showed such a LOOK line.
- Fixed: a text under `only_owner` that is not in the owner's own answer could never catch anybody and nothing was said. It is named now. The text is also found when the page writes it the JSON or HTML way.
- Fixed: a list with thousands of records took minutes for each caller. It takes a second or two now.
- Fixed: the caller `broken` changed only the last cookie of a line with several. A false LEAK was possible. Every cookie is changed now.
- Fixed: paths from `doors.csv` and field names from answers could carry codes that change your terminal. They are left out now.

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
