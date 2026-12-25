# Contract conventions

These rules apply to every contract in `software/contracts/` and `automation/contracts/`.

## Identifiers and time

- Identifiers are opaque strings. Nothing may be inferred from their contents.
- Timestamps are RFC 3339 with an offset. A timestamp without an offset is refused.
- `event_time` is when something happened at the source. `ingest_time` is when the site received it. They are never merged.
- Each site runs its own time source. If the site cannot trust its clock, anything with an expiry is held, not accepted and not discarded.

## Digests

A digest is SHA-256 over the JSON object without its `digest` field, with sorted keys, no extra whitespace and UTF-8 encoding. NaN and infinity are refused. A digest shows that content did not change. It does not show who sent it; the authenticated connection does that. Digests in the examples are placeholders.

## Versions

`schema` carries a name, a major and a minor number, for example `cp.sync.message/1.0`.

| Change | Version | Reader behaviour |
|---|---|---|
| New optional field on an observation or sync message | Minor | Publish the new schema to every reader before any writer uses the field |
| New enum value, new required field, changed meaning or unit | Major | Refuse with `SCHEMA_INVALID` |
| Any change to a proposal, approval or placement request | Major | Refuse with `SCHEMA_INVALID` |

Contracts are closed: an unknown field is refused. An unknown field in a request for authority could be a restriction the reader does not understand, so ignoring it would be unsafe. The cost is that readers must be upgraded before writers.

A site may run one release behind the fleet. The fleet must therefore accept both the current and previous major version until every site has moved.

## Errors and retries

```json
{
  "schema": "cp.error/1.0",
  "code": "STALE_EPOCH",
  "message": "batch epoch 1 is older than the current epoch 2",
  "retry": "AFTER_REFRESH",
  "correlation_id": "c-7f3a"
}
```

| `retry` | Meaning | Typical HTTP status |
|---|---|---|
| `SAME_REQUEST` | Send the identical body again, with backoff | 429, 503 |
| `AFTER_REFRESH` | Read current state, then build a new request | 409, 412 |
| `NEVER` | The request is wrong. A person must look. | 400, 403, 422 |

Retries wait 1 second, then double to a ceiling of 5 minutes, with full jitter. A client that receives no answer sends the same body with the same request identifier. The receiver returns the original result. Reusing an identifier with a different body is an error.

## Identity and scope

- Every caller has its own identity. Shared accounts are not allowed.
- The caller identity comes from the authenticated connection. An identity written in the body is compared with it, never trusted.
- A site identity can act only for its own site.
- Tenant identities can call placement and nothing else in Z3.
- Agent identities hold only `read:` and `draft:` scopes ([G1](../automation/G1.md)).

## Audit

Each state change records the time, the authenticated actor, the event, the object and its revision, the reason code, and the digest of the previous entry. The chain makes an edit visible. It does not stop someone who can rewrite the whole chain, so the latest digest is also copied to a second store at least daily.

## Health metrics

Every service reports request rate, error rate by code, latency, queue depth, age of the oldest unprocessed item, time since last success, disk headroom and clock state. "No data" is shown as unknown, never as healthy.

## Deployment boundary and rollback

Unless a package says otherwise, services run at the site in Z3, are released as signed bundles, and keep the previous version installed. Database changes add first and remove at least one release later. See [B6](B6.md).
