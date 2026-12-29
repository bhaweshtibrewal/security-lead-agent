# Public exposure audit (read-only)

Audit only the surfaces you own. Change nothing.

## Code host
- List your repos and their visibility.
- For each public repo, scan the whole history for secret-shaped strings in a scratch clone. Delete the clone after.
- Confirm secret scanning and push protection are on.

## Websites
For each host (main site, app, apex domain and any platform alias):
- Ask for a fixed list of internal paths: `/.env`, `/.git/config`, `/package.json`, deploy config files and any
  agent instruction or notes files kept at the repo root.
- Compare each answer with a made-up control path, so a catch-all 200 page is not mistaken for a leak.
- Send one HEAD per path. Send a GET only on a 200, and read only the first 2 KB. Follow no redirects. Pause between
  requests.
- Check challenged pages in a headless browser on a fresh throwaway profile.

## Other surfaces
- **Source maps:** none served in production.
- **Preview deployments:** every preview and branch link must ask for a login. Ask a human to check share links in the
  host's dashboard if the CLI cannot list them.
- **Data APIs without a session:** must answer 401.
- **Machine endpoints:** may describe their tools by design. Record them as intended, not as findings.

## Write-up
A dated folder with `README.md`, `report.md` and `evidence/`. Evidence holds commands, status codes and file names.
Never contents, never secrets.

## Audit format

- Keep one simple list per type: working, not working, opportunities and threats. Never mix types in one list.
- Each row is a short line, with the full depth inside its record: what was checked, how, when and the result.
- Every claim carries evidence from a live re-check, saved in the evidence folder.
