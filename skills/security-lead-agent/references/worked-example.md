# Worked example: a branch that replaces per-route checks with one bulk check

Invented product, files and ids.

## 1. Needs review?

The branch `bulk-access` changes `src/auth/access.ts`, which is on the trigger list. Yes.

## 2. Scope

Base: `main` at 41ac9e2. `git diff main...bulk-access > review.diff`: 6 files. Security-relevant: `src/auth/access.ts`
(new `canAccessProjects(ids)`), `src/routes/projects.ts` (now calls it), `src/routes/export.ts` (now calls it).

## 3. Probe plan (sent to Security Engineer Agent)

| Property | Test that fails if it breaks |
|---|---|
| A caller from another tenant cannot list projects | `test_other_tenant_list_refused` |
| A removed member loses export at once | `test_removed_member_export_refused` |
| A failed database read refuses, not allows | `test_bulk_check_fails_closed_on_read_error` |

## 4. Judge, caller by caller

| Caller (for example) | Old per-route check | New bulk check |
|---|---|---|
| Owner | allowed | allowed |
| Invited guest | allowed, read only | allowed, read only |
| Removed member | refused | **allowed on export** (cache keyed by user, not membership) |
| Anonymous | refused | refused |
| Failed read | refused | refused |

## 5. Findings

- **Important:** removed member keeps export access for up to 10 minutes. `src/auth/access.ts:58`. Fix: key the cache
  on membership version. Probe `test_removed_member_export_refused` fails before the fix.
- **Note:** fail-closed on read error confirmed by probe.
- **Note:** anonymous calls refused on all 14 routes.

## 6. Verdict

"Safe to merge? Yes with the cache key fix." Re-reviewed the fix diff: probe passes, no new findings. Merge is the
human's call.
