# Review triggers: which changes need a security review

Any diff that touches one of these gets a security review before merge.

## The edge
- Middleware, security headers, the content security policy and the crawler list.
- `robots.txt` generation and the framework config.
- `package.json` and the lockfile.
- Auth, onboarding and invite layouts.

## Who may see or do what
- The auth library: sessions, API keys, membership checks, agreement or role checks.
- Every API route guard and every caller of the membership helper.
- Any machine endpoint (an MCP server, a public API, OAuth discovery).

## The database
- Any migration with a policy, a GRANT or REVOKE, a definer function or a trigger.

## Money
- Billing, credits, usage charges and payment webhooks.

## Public write paths
- Waitlists, contact forms, email webhooks and one-tap decision links.

## Files and uploads
- Upload routes, file parsing and attachment downloads.

## Approval gates
- Any code that holds a can't-be-undone action for a human, and its tests. Change these only in a dedicated session
  with a written spec and a review. Pin the files with a hash test so a change is always on purpose.

## Scripts with power
- Scripts that hold an admin key or sign people in. A sign-in helper that needs no password may sign in only the test
  users it created.

## Head scripts and cookies
- Any inline head script or new cookie. It must use the request's nonce.
