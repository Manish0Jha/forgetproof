# Wire grammar for synthetic evaluation

Tokens below are ASCII strings. Each space is one byte 32. LF is byte 10. There is no CR, BOM, sign, empty field, leading zero on a multi-digit number or ignored trailer. Each nonterminal named u is 0 or a decimal starting in 1 through 9 with value at most 18446744073709551615. A bit is 0 or 1. A positive is a nonzero u.

```text
f = "F1 " u " " u " " u " " bit LF
d = "D1 " u " " u " " u " " bit " " bit LF
purchase = ("NEW" LF | f) (("G " | "R ") u LF | "L " u " " u LF | "B " u " " positive LF)*
disclosure = d (("C " | "D ") u " " bit LF | "L " u " " u LF | "X " u " " positive LF)*
witness = "W1" LF f f
answer = ("ALLOW " | "DENY ") u LF
```

In each header the first three integers are cursor, cap and cumulative approved usage. F1 has one spending permission. D1 has consent then delegation. A zero cursor requires zero fields throughout. NEW implies the empty F1 header. Each event's first integer is the previous cursor plus one without wrap. A reduced cap can be below usage. All requests increment the cursor, including denials. F1 units are cents and D1 units are record counts. The host authenticates provenance separately.

On success, purchase emits answer* then f, disclosure emits answer* then d. Each request has one answer in input order. W1 requires equal cursors and no additional input. It emits NONE and LF or one through three F1 event lines ending in a purchase. See [the trace specification](PROOF_MAP.md) for errors, observation horizon and proof exclusions. Never accept an output prefix on failure.

## G2 shared USD budget

Header `G2 cursor cap spent tick untilA untilB` with LF. Six canonical unsigned 64-bit numbers, separated by single ASCII spaces. Cursor zero requires all zeros. Each event is `tag next value` with LF and the exact successor, without wraparound. Only X and Y emit decisions. EOF returns the new header. Errors follow F1. W1 remains F1-only.

| Tag | Meaning |
|---|---|
| L | Replace the shared cap in cents. Existing charges stay even below a reduced cap. |
| T | Set logical time from the trusted host. Equal ticks are legal. Regression rejects the batch. |
| A, B | Replace the respective exclusive membership deadline. Zero withdraws immediately. |
| X, Y | A or B requests positive cents. Allow exactly when tick is below that account's deadline and cumulative spend plus this amount fits the cap. Charge once on success. |

The host must advance time before processing requests at a new tick. A stopped clock cannot enforce wall-clock expiry. A withdrawal wins from its position in the serialized order until an explicit regrant. No retrospective cancellation. A concurrent stale edit must be resubmitted against the latest head. Policy fields persist through restart.

Use one Authority directory per tenant/group and policy scope. The subject names the group. Supply two distinct Linux client UIDs in fixed order via application_uid and second_uid. Both clients submit X. The socket handler maps the peer identity to X or Y. Time and edits are private host operations. The Python API, direct simulator and visual editor are trusted test harnesses. Do not expose raw event submission to an agent. The D1 CLI and MCP do not enroll G2 clients. Unix identities must remain controlled and stable, including across restarts.

For migration, stop F1 writers, resolve pending effects, freeze and authenticate the final F1 head, and provision once with frozen_f1. Preserve cursor, limit and spending, reset time and disable both memberships. Advance time and enroll separately. Never run both heads or reuse old tokens. This offline administrative cutover assumes exclusive control and a unique target directory. It does not provide an atomic cross-database migration. D1 counts have no automatic monetary conversion.
