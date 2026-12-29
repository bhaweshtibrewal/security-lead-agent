# Security review template

Copy this into `review-security-<date>.md` in the change's folder.

```markdown
# Security review, <date>: <branches>
Independent review before merge. Code and local tests only: no production access, nothing pushed, merged or deployed.

| Branch | Critical | Important | Minor | Fixed here | Safe to merge? |
|---|---|---|---|---|---|
| `<branch>` | 0 | 1: <one line> | 2, plus notes | `<commit>` | **Yes**, with `<commit>` |

## Review A: `<branch>`
Read: <notes>, `git diff <base>...<branch>` (<n> files). <What else was read whole.>

### Verdict
<One paragraph: the property at stake and how it was shown.>

### Findings
- **[Important] <title>** `<file:line>`. <What, how to reach it, impact.> Fix: <what>; landed `<commit>`;
  probe `<test>` fails before, passes after.

### Notes (checked and fine)
- <check>: <how>, <result>.
```

## Severity definitions

| Level | Meaning | Merge rule |
|---|---|---|
| Critical | Exploitable now, or a secret exposed | Never merged open |
| Important | A security property missing or weakened | Fixed before merge, or a named human accepts it in writing |
| Minor | Hardening, or residue with no exposure | May merge; track it |
| Note | Checked and fine | Recorded so nobody repeats it |

## Done when

The table, the findings with file:line, the probes (failing before, passing after), the notes and the "Safe to merge?"
line are written. Any fix commit is itself reviewed.

## Filled example (invented)

```markdown
# Security review: invite-links, 2026-05-12

Base: main at 9c03b7e. Branch: invite-links at 22e1f4a. Diff read in full (4 files).

| # | Severity | File:line | Finding | Fix |
|---|---|---|---|---|
| 1 | Important | src/invites/link.ts:41 | Invite link does not expire. A leaked link works forever. | Add a 72-hour expiry and single use. Probe test_invite_link_expires. |
| 2 | Note | src/invites/route.ts:12 | Membership checked before reading the body. Fine. | none |
| 3 | Note | src/invites/route.ts:30 | Body capped at 16 KB. Fine. | none |

Fail closed or open: the new link check fails closed (refuses) on a read error.

Safe to merge? Yes with fix 1.
```
