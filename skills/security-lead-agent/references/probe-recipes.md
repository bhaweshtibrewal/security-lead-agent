# Eight callers, and the doors the script does not try

`scripts/eight_callers.py` only reads. A door that writes needs a test beside the code, on a test database. The same table of
callers runs both.

## The eight callers

| Caller | How to make one | What must happen | The mistake it finds |
|---|---|---|---|
| owner | Test account 1, with one record | gets in | Without this row a refusal proves nothing |
| other | Test account 2, no shared team | 404 or 403 | `where id = ?` without the owner. The most common hole of all |
| nobody | no sign-in | 401 | A door that was forgotten |
| broken | the owner's sign-in with its end changed | 401, never a 500 | A signature that is read and not checked |
| removed | was in the team, was taken out, signs in again and also uses the old session | 403 at once | Membership kept in the session or a cache |
| guest or pending | invited, read only or not accepted yet | reads what you decided, writes nothing | A role that only the page checks |
| signed-out | copy the header, sign out, use the copy | 401 | Sign-out that only clears the browser |
| key | an API key of account 2 | as other | Keys that take another way past the check |

Two accounts give you four callers in ten minutes. Start with those.

## Writing doors in JavaScript or TypeScript (Vitest or Jest)

```ts
const doors = [
  ["PATCH", (r) => `/api/invoices/${r.id}`, { total: 1 }],
  ["DELETE", (r) => `/api/invoices/${r.id}`],
];
const refused = ["other", "nobody", "broken", "removed", "guest"];

describe.each(doors)("%s %s", (method, path, body) => {
  test.each(refused)("refuses %s and changes nothing", async (who) => {
    const record = await makeInvoice({ owner: "owner" });
    const res = await call(who, method, path(record), body);
    expect([401, 403, 404]).toContain(res.status);
    expect(await readInvoice(record.id)).toEqual(record);   // the refusal must come before the write
  });
  test("lets the owner in", async () => {
    const record = await makeInvoice({ owner: "owner" });
    expect((await call("owner", method, path(record), body)).status).toBeLessThan(300);
  });
});
```

## The same in Python (pytest)

```python
DOORS = [("PATCH", "/api/invoices/{id}", {"total": 1}), ("DELETE", "/api/invoices/{id}", None)]

@pytest.mark.parametrize("who", ["other", "nobody", "broken", "removed", "guest"])
@pytest.mark.parametrize("method,path,body", DOORS)
def test_refused_and_unchanged(call, make_invoice, read_invoice, who, method, path, body):
    record = make_invoice(owner="owner")
    assert call(who, method, path.format(**record), body).status_code in (401, 403, 404)
    assert read_invoice(record["id"]) == record
```

`call`, `makeInvoice` and `readInvoice` are three small helpers of your own. A door with a body needs a third test: the owner
sends the id of **another** account inside the body, and that id is ignored.

## A read that fails

Let the permission lookup throw (a fake client is enough). The door answers 503 or 403. If it answers 200, an outage of your
database opens the app.

## Reading the result

- LEAK: write down what somebody could read or change and for how long. Look in the logs if anybody did. That may be an
  incident with a duty to tell people: a professional checks that.
- "Its own data is fine": open that door by hand once as this caller.
- The owner is refused too: a wrong id or an old sign-in. Repair the table, not the app.
