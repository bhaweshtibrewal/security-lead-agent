# Dependency alert triage

1. **List, read-only.** Open alerts from your code host and the package manager's audit on the main branch.
2. **Find every dependent.** `npm ls <package>` (or your manager's equivalent) shows who pulls it in and which range
   each asks for.
3. **Prefer an in-range upgrade** of the direct dependency.
4. **For a transitive package, add an override floor.** Scope it to the one dependent that needs it if another
   dependent needs an older major. A global override can break unrelated features.
5. **Never run a forced audit fix.** It can "fix" by downgrading major frameworks.
6. **Check the release itself.** Same publisher, licence unchanged, no new install script and a lockfile diff limited
   to the package. Install with scripts off.
7. **Test where it reaches.** Run the tests of every place the package is used, then the full suite and the build.
8. **A stale alert** (the tree is already patched) is dismissed only with a human's OK and written evidence: the
   alert, the installed version and the fixed version.
9. **A bump that changes a word on a legal page** (for example a library named in a privacy policy) needs legal's OK
   before merge.

## Targets

- Every alert triaged within 2 days.
- No critical or high alert open past 7 days.
