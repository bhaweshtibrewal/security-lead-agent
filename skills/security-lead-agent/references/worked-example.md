# Worked example: who gets in, then a branch with one bulk check

Invented products, files and ids.

## Ten minutes with two test accounts

One founder runs an invoice app with 40 customers. "Is it safe?" Six doors to read, two test accounts and one person who was
taken out of the team. The app is `scripts/sample_app.py`. Real output of
`python3 scripts/eight_callers.py http://127.0.0.1:8795 scripts/sample-doors.csv --as owner=OWNER --as other=OTHER --as removed=REMOVED`,
shortened:

```text
door                      owner      other      removed    nobody     broken
/api/invoices/inv_1001    200        LEAK       LEAK       no         no
/api/invoices             200        other      other      no         no
/api/team/files           200        no         LEAK       no         no
/api/admin/totals         200        LEAK       LEAK       LEAK       LEAK
/api/me/export            200        other      other      no         crash
/api/prices               200        in, fine   in, fine   in, fine   in, fine

6 of 8 doors tried as 5 callers: 7 LEAK at 3 doors, 1 CRASH.
```

| Door | In plain words | Severity |
|---|---|---|
| `/api/admin/totals` | Anybody on the internet reads a customer's address | Critical, today |
| `/api/invoices/<id>` | A customer changes the number in the address and reads the invoices of others | Critical, today |
| `/api/team/files` | Somebody you removed keeps reading the files | Important |
| `/api/me/export` | A wrong sign-in crashes it. No data gets out | Minor |

Safe to launch? No. Three lines of code away from yes. Then the DELETE door, which the script does not send, gets the test of
`references/probe-recipes.md`.

## A branch that replaces each check with one bulk check

## 1. Needs review?

The branch `bulk-access` changes `src/auth/access.ts`, which is on the trigger list. Yes.

## 2. Scope

Base: `main` at 41ac9e2. `git diff main...bulk-access > review.diff`: 6 files. Security-relevant: `src/auth/access.ts`
(new `canAccessProjects(ids)`), `src/routes/projects.ts` (now calls it), `src/routes/export.ts` (now calls it).

## 3. Probe plan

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
