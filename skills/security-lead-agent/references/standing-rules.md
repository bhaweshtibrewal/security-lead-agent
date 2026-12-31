# Rules to read a diff against

Each comes from a class of real bugs. Postgres rows only count if you use row level security.

- Every door checks membership itself. A write with an admin or service key still asks who the caller is.
- Row level security stays on, also when the code checks.
- Two policies never read each other's table: that loops. A definer function reads across.
- Taking a right from one column does nothing while the whole table is granted. Revoke the table, grant the other columns.
- With no row level security, one data layer takes the caller and filters by account. A test proves that a query without a
  caller fails.
- A failed permission check refuses. A failed privacy setting publishes nothing. The code says which.
- A rule is never read from data the attacker controls.
- A link that acts without sign-in is a key: narrow, signed, expiring, used once, sent as POST and checked again.
- A state two people can race for changes only from its old value.
- Who may act is checked before the body is read. The body has a size limit.
- A public form that sends mail has a limit for each address and each sender.
- A bulk check in place of single ones is compared caller by caller: owner, guest, pending, removed, nobody, key, archived
  record and failed read.
- A new package: same publisher, no new install script (`references/dependency-triage.md`).
