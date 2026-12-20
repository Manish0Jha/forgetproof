# Same-host freshness and recovery

Run the D1 authority as the trusted host. The client runs under a distinct unprivileged Linux UID. Use a dedicated UID for actual experiments. The automated test uses the existing nobody account for a short synthetic session and makes no permanent account changes. Other processes under that UID have the same access. This is a separate mode from the original two-file Ledger and the SDK demonstration.

From the repository root, set ROOT to a new absolute directory whose parent is host-owned and traversable by the client. Set CLIENT_UID to the numeric application identity. Run the following commands under the trusted service identity.

```bash
auth() { python3 -B -m applications.forgetproof.authority "$1" "$ROOT" --uid "$CLIENT_UID" "${@:2}"; }
auth provision
auth consent
auth delegate
auth quota --amount 100
auth serve
```

Stop with Ctrl+C. Use another host terminal with the same settings for withdraw, cancel, or rotate. After an abrupt stop, verify no service is listening before removing a stale socket. Never recreate lost state by provisioning the same scope.

Only the client module is needed by the application. Call authority_client.call with the socket path, pinned numeric host UID and a current request containing just op=current. Use the returned cursor and token with op=X, amount and a fresh 32-character lowercase hex id. Persist that exact request before submission. On uncertain delivery retry the identical request. A duplicate includes a historical answer, never a fresh decision. Conflicting reuse fails. An offline or invalid response authorizes nothing. A lost request ID requires manual reconciliation. No external effect is modeled.

Linux SO_PEERCRED authenticates both ends of the Unix socket. The host owns the socket directory. The separate mode-0700 directory holds the SQLite head, signing secret and request receipts. Tokens bind the scope, version, UID, key epoch, predecessor and checkpoint including cursor. BEGIN IMMEDIATE serializes head comparison, execution, deduplication and update. The service keeps one digest and answer per committed request indefinitely. This provides retry safety at a storage cost that grows with requests. A restored application fetches the current head from the service. Old local copies have no voting power. The history-free policy decision does not read the receipts except for request deduplication.

Run `python3 -B -m applications.forgetproof.research.authority_check -v` on the validation workstation. It invokes the second UID with WSL directly, no login shell. Tests cover SQL abort before commit, retry after lost reply, key rotation, malformed tokens, conflicting IDs, concurrent writers, restored client files, denial after withdrawal, wrong UID and unavailable service. They do not simulate power loss or compromise of the workstation administrator. Authority rollback can restore grants and erase deduplication records. The authority, Linux kernel, Windows host, WSL interop permissions, clock and storage remain trusted. No protection is claimed against an administrator or a client with privilege escalation or Windows host access.
